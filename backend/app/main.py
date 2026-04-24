from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path

from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.users import files_router, router as users_router
from app.api.rooms import router as rooms_router
from app.api.games import router as games_router
from app.api.ai import router as ai_router
from app.api.stats import router as stats_router
from app.db.session import async_session
from app.services.ai_catalog import MATERIAL_DIR, sync_material_ai_catalog
from app.services.room import start_room_idle_sweeper, stop_room_idle_sweeper
from app.ws import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with async_session() as db:
        await sync_material_ai_catalog(db)
    start_room_idle_sweeper()
    yield
    await stop_room_idle_sweeper()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(auth_router, prefix=settings.API_V1_PREFIX)
app.include_router(users_router, prefix=settings.API_V1_PREFIX)
app.include_router(files_router, prefix=settings.API_V1_PREFIX)
app.include_router(rooms_router, prefix=settings.API_V1_PREFIX)
app.include_router(games_router, prefix=settings.API_V1_PREFIX)
app.include_router(ai_router, prefix=settings.API_V1_PREFIX)
app.include_router(stats_router, prefix=settings.API_V1_PREFIX)

# Register WebSocket router (no prefix - uses /ws/ path)
app.include_router(ws_router)

if MATERIAL_DIR.exists():
    app.mount("/material-assets", StaticFiles(directory=str(MATERIAL_DIR)), name="material-assets")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.VERSION}


@app.get("/")
async def root():
    return {"message": "Genshin Poker API", "version": settings.VERSION}
