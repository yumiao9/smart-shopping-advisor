"""Celery tasks for async analysis processing."""

from celery import Celery
from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "analysis_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,  # 10 minutes max per task
)


@celery_app.task(bind=True, name="run_analysis_pipeline")
def run_analysis_pipeline(self, product_url: str, user_id: str = None, profile_override: dict = None):
    """Celery task wrapper for the full analysis pipeline.

    This is the async entry point. The actual pipeline logic is in
    app.services.analysis_service.AnalysisService.run_pipeline()
    which is called from the API endpoint directly (background_tasks).

    For production with many concurrent users, you'd route through Celery:
    1. API creates task → returns task_id
    2. Celery worker picks up task → runs pipeline
    3. Frontend polls /analyze/{task_id} for status

    The current MVP uses FastAPI BackgroundTasks which is simpler.
    This Celery task is here for future scaling.
    """
    import asyncio
    from app.services.analysis_service import analysis_service
    from app.models import async_session

    async def _run():
        async with async_session() as db:
            return await analysis_service.run_pipeline(
                db=db,
                product_url=product_url,
                user_id=user_id,
                user_profile_override=profile_override,
                progress_callback=None,  # Would use Redis pub/sub for Celery
            )

    return asyncio.run(_run())
