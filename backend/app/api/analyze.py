"""Analysis API endpoints."""

import asyncio
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.models import get_db
from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse, TaskStatusResponse, AnalysisResultResponse
from app.services.analysis_service import analysis_service
from app.adapters.router import router as adapter_router

router = APIRouter()

# WebSocket connections pool (task_id → set of WebSocket connections)
_ws_connections: dict[str, set[WebSocket]] = {}


async def broadcast_progress(task_id: str, status: str, progress: float, step: str):
    """Broadcast progress to all WebSocket listeners for a task."""
    connections = _ws_connections.get(str(task_id), set())
    dead = set()
    for ws in connections:
        try:
            await ws.send_json({
                "task_id": str(task_id),
                "status": status,
                "progress": progress,
                "current_step": step,
            })
        except Exception:
            dead.add(ws)
    _ws_connections[str(task_id)] = connections - dead


@router.post("/analyze", response_model=AnalyzeResponse)
async def start_analysis(
    request: AnalyzeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Submit a product URL for analysis. Runs in background."""
    # Validate URL
    try:
        adapter_router.resolve(request.product_url)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Debug: log received request
    logger.info(f"Analyze request: url={request.product_url}, has_extracted={request.extracted_data is not None}")

    # Extract user profile if provided inline
    profile_override = None
    if request.user_profile:
        profile_override = request.user_profile.model_dump()

    # Create task
    import uuid
    from app.models.task import AnalysisTask
    task = AnalysisTask(
        id=str(uuid.uuid4()),
        user_id=request.user_id or str(uuid.uuid4()),
        product_url=request.product_url,
        status="QUEUED",
    )
    db.add(task)
    await db.commit()

    task_id = task.id

    # Run pipeline in background
    async def run():
        try:
            async for session in get_db():
                async with session as bg_db:
                    def cb(tid, status, progress, step):
                        asyncio.ensure_future(broadcast_progress(tid, status, progress, step))

                    await analysis_service.run_pipeline(
                        db=bg_db,
                        product_url=request.product_url,
                        user_id=request.user_id,
                        user_profile_override=profile_override,
                        progress_callback=cb,
                        task_id=task_id,
                        extracted_data=request.extracted_data,
                    )
                    break
        except Exception:
            pass  # Error is stored in task

    background_tasks.add_task(run)

    return AnalyzeResponse(
        task_id=task_id,
        status="QUEUED",
        message="分析任务已提交，正在处理中...",
    )


@router.get("/analyze/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get analysis task status."""
    status = await analysis_service.get_task_status(db, task_id)
    if not status:
        raise HTTPException(status_code=404, detail="任务不存在")
    return status


@router.get("/analyze/{task_id}/result")
async def get_task_result(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get full analysis result (only available when task is DONE)."""
    result = await analysis_service.get_task_result(db, task_id)
    if not result:
        raise HTTPException(status_code=404, detail="任务不存在")
    if result.get("status") not in ("DONE",):
        raise HTTPException(status_code=400, detail="分析尚未完成")
    return result


@router.websocket("/ws/analyze/{task_id}")
async def ws_analyze_progress(websocket: WebSocket, task_id: str):
    """WebSocket endpoint for real-time analysis progress updates."""
    await websocket.accept()

    if task_id not in _ws_connections:
        _ws_connections[task_id] = set()
    _ws_connections[task_id].add(websocket)

    try:
        await websocket.send_json({
            "task_id": task_id,
            "status": "CONNECTED",
            "progress": 0,
            "current_step": "已连接，等待分析开始...",
        })

        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        conns = _ws_connections.get(task_id, set())
        conns.discard(websocket)
        if not conns:
            _ws_connections.pop(task_id, None)
