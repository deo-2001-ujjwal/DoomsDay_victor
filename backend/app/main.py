from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database.session import engine, SessionLocal, Base
from app.models import all_models  # noqa: F401
from app.services.seed_service import seed_database_and_models

from app.api.auth import router as auth_router
from app.api.dashboard import router as dashboard_router
from app.api.machines import router as machines_router
from app.api.datasets import router as datasets_router
from app.api.ml_routes import router as ml_router
from app.api.operations import router as ops_router
from app.api.knowledge import router as knowledge_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_and_models(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="TITAN AI — Predictive Maintenance Intelligence System",
    description="Predict the Unseen. Prevent the Unexpected.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(machines_router)
app.include_router(datasets_router)
app.include_router(ml_router)
app.include_router(ops_router)
app.include_router(knowledge_router)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
    }
