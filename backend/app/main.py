"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    from app.models import init_db
    await init_db()

    # Register platform adapters
    from app.adapters.router import router as adapter_router
    from app.adapters.mock_adapter import MockAdapter
    adapter_router.register(MockAdapter())

    try:
        from app.adapters.taobao import TaobaoAdapter, HAS_PLAYWRIGHT
        if HAS_PLAYWRIGHT:
            adapter_router.register(TaobaoAdapter())
    except Exception:
        pass

    yield
    # Shutdown


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "version": settings.APP_VERSION}


# Register API routers
from app.api import analyze, user, product  # noqa: E402

app.include_router(analyze.router, prefix="/api/v1", tags=["Analysis"])
app.include_router(user.router, prefix="/api/v1", tags=["User"])
app.include_router(product.router, prefix="/api/v1", tags=["Products"])
