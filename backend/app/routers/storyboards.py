from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import Character, Prop, Scene, Storyboard, SubStoryboard, TaskQueue, VideoVersion
from ..schemas import GenerationResponse, StoryboardRead, StoryboardUpdate, SubStoryboardRead, VideoVersionRead
from ..services import create_task_record, generate_scene_image, media_url, write_svg_placeholder


router = APIRouter(prefix="/api/storyboards", tags=["storyboards"])


def video_filename(storyboard_seq: int, sub_seq: int, version_number: int) -> str:
    if version_number <= 1:
        return f"{storyboard_seq}-{sub_seq}.mp4"
    return f"{storyboard_seq}-{sub_seq}-{version_number - 1}.mp4"


def make_cover_path(storyboard: Storyboard, sub_storyboard: SubStoryboard, version_number: int) -> str:
    title = f"视频 {storyboard.sequence_number}-{sub_storyboard.sequence_number}"
    if version_number > 1:
        title = f"{title} 版本{version_number}"
    file_name = f"video_cover_{storyboard.id}_{sub_storyboard.id}_{version_number}.svg"
    path = write_svg_placeholder(
        file_name,
        title,
        sub_storyboard.description or storyboard.description,
        "#dfe8ff",
    )
    return media_url(path)


def get_storyboard_or_404(db: Session, storyboard_id: int) -> Storyboard:
    storyboard = db.scalar(
        select(Storyboard)
        .options(
            selectinload(Storyboard.characters),
            selectinload(Storyboard.scenes),
            selectinload(Storyboard.props),
            selectinload(Storyboard.sub_storyboards).selectinload(SubStoryboard.video_versions),
        )
        .where(Storyboard.id == storyboard_id)
    )
    if storyboard is None:
        raise HTTPException(status_code=404, detail="Storyboard not found")
    return storyboard


@router.get("/{storyboard_id}", response_model=StoryboardRead)
def get_storyboard(storyboard_id: int, db: Session = Depends(get_db)):
    return get_storyboard_or_404(db, storyboard_id)


@router.put("/{storyboard_id}", response_model=StoryboardRead)
def update_storyboard(storyboard_id: int, payload: StoryboardUpdate, db: Session = Depends(get_db)):
    storyboard = db.get(Storyboard, storyboard_id)
    if storyboard is None:
        raise HTTPException(status_code=404, detail="Storyboard not found")

    storyboard.title = payload.title
    storyboard.description = payload.description
    storyboard.duration = payload.duration
    storyboard.camera_type = payload.camera_type
    storyboard.atmosphere_tags = payload.atmosphere_tags
    storyboard.frame_rate = payload.frame_rate
    storyboard.size = payload.size or storyboard.story.resolution

    storyboard.characters = [db.get(Character, item_id) for item_id in payload.character_ids if db.get(Character, item_id)]
    storyboard.scenes = [db.get(Scene, item_id) for item_id in payload.scene_ids if db.get(Scene, item_id)]
    storyboard.props = [db.get(Prop, item_id) for item_id in payload.prop_ids if db.get(Prop, item_id)]

    db.commit()
    return get_storyboard_or_404(db, storyboard_id)


@router.post("/{storyboard_id}/generate-scene-image", response_model=GenerationResponse)
def create_scene_image(storyboard_id: int, db: Session = Depends(get_db)):
    storyboard = db.get(Storyboard, storyboard_id)
    if storyboard is None:
        raise HTTPException(status_code=404, detail="Storyboard not found")
    generate_scene_image(db, storyboard)
    db.commit()
    return GenerationResponse(message="场景图已生成")


def ensure_default_sub_storyboards(db: Session, storyboard: Storyboard) -> list[SubStoryboard]:
    if storyboard.sub_storyboards:
        return storyboard.sub_storyboards

    rows = [
        SubStoryboard(
            storyboard_id=storyboard.id,
            sequence_number=1,
            description=storyboard.description,
            duration=storyboard.duration,
            inherit_last_frame=False,
            status="pending",
        )
    ]
    for row in rows:
        db.add(row)
    db.flush()
    return rows


@router.post("/{storyboard_id}/generate-video", response_model=GenerationResponse)
def enqueue_video_task(
    storyboard_id: int,
    sub_storyboard_id: int | None = Query(default=None),
    inherit_last_frame: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    storyboard = db.get(Storyboard, storyboard_id)
    if storyboard is None:
        raise HTTPException(status_code=404, detail="Storyboard not found")

    sub_storyboards = ensure_default_sub_storyboards(db, storyboard)
    target = db.get(SubStoryboard, sub_storyboard_id) if sub_storyboard_id else sub_storyboards[0]
    if target is None or target.storyboard_id != storyboard_id:
        raise HTTPException(status_code=404, detail="Sub storyboard not found")

    existing_count = db.scalar(
        select(func.count(VideoVersion.id)).where(VideoVersion.sub_storyboard_id == target.id)
    ) or 0
    version_number = existing_count + 1
    file_name = video_filename(storyboard.sequence_number, target.sequence_number, version_number)
    cover_image_path = make_cover_path(storyboard, target, version_number)
    file_path = file_name

    video_version = VideoVersion(
        sub_storyboard_id=target.id,
        version_number=version_number,
        file_path=file_path,
        cover_image_path=cover_image_path,
        duration=target.duration,
        is_current=version_number == 1,
        status="queued",
        generation_params=f"inherit_last_frame={str(inherit_last_frame).lower()}",
    )
    db.add(video_version)
    target.status = "queued"
    storyboard.video_status = "queued"
    task = create_task_record(
        db,
        story_id=storyboard.story_id,
        storyboard_id=storyboard.id,
        task_type="video",
        target_name=file_name,
        workflow_type=storyboard.camera_type or "storyboard_video",
        status="queued",
    )
    db.commit()
    return GenerationResponse(message=f"已加入视频生产队列，任务编号 {task.id}")


@router.post("/video-versions/{video_version_id}/set-current", response_model=GenerationResponse)
def set_current_video_version(video_version_id: int, db: Session = Depends(get_db)):
    video_version = db.get(VideoVersion, video_version_id)
    if video_version is None:
        raise HTTPException(status_code=404, detail="Video version not found")

    sub_storyboard = video_version.sub_storyboard
    for item in sub_storyboard.video_versions:
        item.is_current = item.id == video_version.id
    db.commit()
    return GenerationResponse(message="已设为当前视频版本")


@router.delete("/sub-storyboards/{sub_storyboard_id}", response_model=GenerationResponse)
def delete_sub_storyboard(sub_storyboard_id: int, db: Session = Depends(get_db)):
    sub_storyboard = db.get(SubStoryboard, sub_storyboard_id)
    if sub_storyboard is None:
        raise HTTPException(status_code=404, detail="Sub storyboard not found")
    db.delete(sub_storyboard)
    db.commit()
    return GenerationResponse(message="已删除分镜图")
