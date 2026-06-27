from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import MEDIA_DIR
from .database import Base, SessionLocal, engine
from .migrations import ensure_asset_image_table, ensure_character_age_column, ensure_story_cover_column, ensure_story_frame_rate_column
from .routers import agents, assets, settings, storyboards, stories, tasks
from .seed import seed_data
from .services import recover_stalled_tasks, task_worker


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_story_cover_column(engine)
    ensure_story_frame_rate_column(engine)
    ensure_asset_image_table(engine)
    ensure_character_age_column(engine)
    with SessionLocal() as db:
        seed_data(db)
        recover_stalled_tasks(db)
        db.commit()
    task_worker.start()
    yield


app = FastAPI(title="AI 短剧自动化生成系统", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")
app.include_router(agents.router)
app.include_router(settings.router)
app.include_router(stories.router)
app.include_router(assets.router)
app.include_router(storyboards.router)
app.include_router(tasks.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
