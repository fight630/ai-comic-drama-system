"""任务队列：全局串行 Worker + Stalled 任务恢复"""
import asyncio
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import SessionLocal
from ..models import SubStoryboard, TaskQueue, VideoVersion


def create_task_record(
    db: Session,
    *,
    story_id: int,
    storyboard_id: int | None,
    task_type: str,
    target_name: str,
    workflow_type: str = "",
    status: str = "completed",
) -> TaskQueue:
    """创建任务记录（默认状态为 completed，视频任务用 queued）"""
    task = TaskQueue(
        story_id=story_id,
        storyboard_id=storyboard_id,
        task_type=task_type,
        target_name=target_name,
        workflow_type=workflow_type,
        status=status,
        started_at=datetime.utcnow() if status != "queued" else None,
        completed_at=datetime.utcnow() if status == "completed" else None,
    )
    db.add(task)
    db.flush()
    return task


def recover_stalled_tasks(db: Session) -> None:
    """启动时恢复：将 running 任务重置为 queued"""
    running_tasks = db.scalars(select(TaskQueue).where(TaskQueue.status == "running")).all()
    for task in running_tasks:
        task.status = "queued"
        task.started_at = None
        if task.storyboard:
            task.storyboard.video_status = "queued"
            queued_video = db.scalar(
                select(VideoVersion)
                .join(SubStoryboard, VideoVersion.sub_storyboard_id == SubStoryboard.id)
                .where(SubStoryboard.storyboard_id == task.storyboard.id, VideoVersion.status == "running")
                .order_by(VideoVersion.created_at.desc())
            )
            if queued_video:
                queued_video.status = "queued"


class TaskWorker:
    """全局串行任务执行器 — 同一时间只执行一个视频任务"""

    def __init__(self) -> None:
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._loop())

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(1)
            queued_id: int | None = None

            with SessionLocal() as db:
                # 串行保证：有 running 任务时跳过
                running = db.scalar(select(TaskQueue).where(TaskQueue.status == "running"))
                if running:
                    continue

                queued = db.scalar(
                    select(TaskQueue).where(TaskQueue.status == "queued").order_by(TaskQueue.created_at.asc())
                )
                if queued is None:
                    continue

                queued.status = "running"
                queued.started_at = datetime.utcnow()
                if queued.storyboard:
                    queued.storyboard.video_status = "running"
                queued_id = queued.id
                db.commit()

            # 模拟执行
            await asyncio.sleep(3)

            if queued_id is None:
                continue

            with SessionLocal() as db:
                task = db.get(TaskQueue, queued_id)
                if task is None:
                    continue
                task.status = "completed"
                task.completed_at = datetime.utcnow()
                if task.storyboard:
                    task.storyboard.video_status = "completed"
                    task.storyboard.status = "completed"
                    task.storyboard.video_result_text = (
                        f"视频任务已完成，输出尺寸 {task.storyboard.size or task.storyboard.story.resolution}，可继续重生成。"
                    )
                    # 更新关联的 VideoVersion
                    queued_video = db.scalar(
                        select(VideoVersion)
                        .join(SubStoryboard, VideoVersion.sub_storyboard_id == SubStoryboard.id)
                        .where(
                            SubStoryboard.storyboard_id == task.storyboard.id,
                            VideoVersion.status.in_(["queued", "running"]),
                        )
                        .order_by(VideoVersion.created_at.asc())
                    )
                    if queued_video:
                        for sibling in queued_video.sub_storyboard.video_versions:
                            sibling.is_current = sibling.id == queued_video.id
                        queued_video.status = "completed"
                db.commit()


task_worker = TaskWorker()
