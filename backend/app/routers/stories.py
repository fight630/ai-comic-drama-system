from pathlib import Path
from datetime import datetime

import json

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..config import MEDIA_DIR
from ..database import SessionLocal, get_db
from ..models import Agent, Character, Prop, Scene, Story, StoryChatSession, Storyboard
from ..schemas import (
    CharacterCreate,
    CharacterRead,
    GenerationResponse,
    PropCreate,
    PropRead,
    SceneCreate,
    SceneRead,
    StoryChatMessageCreate,
    StoryChatMessageRead,
    StoryChatSessionCreate,
    StoryChatSessionRead,
    StoryCreate,
    StoryDetail,
    StoryboardCreate,
    StoryboardRead,
    StorySummary,
    StoryUpdate,
)
from ..services import (
    add_chat_message,
    generate_assets,
    generate_character_image,
    generate_characters,
    generate_prop_asset,
    generate_scene_asset,
    generate_story_script,
    generate_storyboards,
    make_assistant_reply,
    stream_assistant_reply,
)


router = APIRouter(prefix="/api/stories", tags=["stories"])


def get_story_or_404(db: Session, story_id: int) -> Story:
    story = db.scalar(
        select(Story)
        .options(
            selectinload(Story.characters),
            selectinload(Story.scenes),
            selectinload(Story.props),
            selectinload(Story.storyboards).selectinload(Storyboard.characters),
            selectinload(Story.storyboards).selectinload(Storyboard.scenes),
            selectinload(Story.storyboards).selectinload(Storyboard.props),
            selectinload(Story.chat_sessions).selectinload(StoryChatSession.messages),
            selectinload(Story.tasks),
        )
        .where(Story.id == story_id)
    )
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story


@router.get("", response_model=list[StorySummary])
def list_stories(db: Session = Depends(get_db)):
    return db.scalars(select(Story).where(Story.status != "asset_library").order_by(Story.updated_at.desc())).all()


@router.post("", response_model=StorySummary)
def create_story(payload: StoryCreate, db: Session = Depends(get_db)):
    story = Story(**payload.model_dump())
    db.add(story)
    db.flush()

    session = StoryChatSession(story_id=story.id, title="默认会话", agent_id=story.agent_id, is_default=True)
    db.add(session)
    db.commit()
    db.refresh(story)
    return story


@router.get("/{story_id}", response_model=StoryDetail)
def get_story(story_id: int, db: Session = Depends(get_db)):
    return get_story_or_404(db, story_id)


@router.put("/{story_id}", response_model=StorySummary)
def update_story(story_id: int, payload: StoryUpdate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")

    previous_resolution = story.resolution
    previous_frame_rate = story.frame_rate
    for key, value in payload.model_dump().items():
        setattr(story, key, value)

    for storyboard in story.storyboards:
        if not storyboard.size or storyboard.size == previous_resolution:
            storyboard.size = story.resolution
        if storyboard.frame_rate == previous_frame_rate:
            storyboard.frame_rate = story.frame_rate

    db.commit()
    db.refresh(story)
    return story


@router.post("/{story_id}/cover", response_model=StorySummary)
async def upload_story_cover(
    story_id: int,
    cover: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    if cover.content_type and not cover.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Cover must be an image")

    suffix = Path(cover.filename or "").suffix.lower() or ".png"
    file_name = f"story_cover_{story.id}_{int(datetime.utcnow().timestamp() * 1000)}{suffix}"
    file_path = MEDIA_DIR / file_name
    file_path.write_bytes(await cover.read())
    story.cover_image_path = f"/media/{file_name}"
    db.commit()
    db.refresh(story)
    return story


@router.post("/{story_id}/generate-script", response_model=GenerationResponse)
def generate_script(story_id: int, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    generate_story_script(db, story)
    db.commit()
    return GenerationResponse(message="故事脚本已生成")


@router.post("/{story_id}/generate-storyboards", response_model=GenerationResponse)
def generate_storyboard_list(story_id: int, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    generate_storyboards(db, story)
    db.commit()
    return GenerationResponse(message="分镜列表已生成")


@router.post("/{story_id}/extract-characters", response_model=GenerationResponse)
def extract_characters(story_id: int, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    generate_characters(db, story)
    db.commit()
    return GenerationResponse(message="角色信息已生成")


@router.post("/{story_id}/extract-assets", response_model=GenerationResponse)
def extract_assets(story_id: int, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    generate_assets(db, story)
    db.commit()
    return GenerationResponse(message="场景和道具信息已生成")


@router.post("/{story_id}/characters", response_model=CharacterRead)
def create_character(story_id: int, payload: CharacterCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    character = Character(story_id=story_id, **payload.model_dump(exclude={"story_id"}))
    db.add(character)
    story.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(character)
    return character


@router.post("/{story_id}/scenes", response_model=SceneRead)
def create_scene(story_id: int, payload: SceneCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    scene = Scene(story_id=story_id, **payload.model_dump(exclude={"story_id"}))
    db.add(scene)
    story.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(scene)
    return scene


@router.post("/{story_id}/props", response_model=PropRead)
def create_prop(story_id: int, payload: PropCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    prop = Prop(story_id=story_id, **payload.model_dump(exclude={"story_id"}))
    db.add(prop)
    story.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(prop)
    return prop


@router.post("/{story_id}/storyboards", response_model=StoryboardRead)
def create_storyboard(story_id: int, payload: StoryboardCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")

    next_sequence = (max((item.sequence_number for item in story.storyboards), default=0) or 0) + 1
    storyboard = Storyboard(
        story_id=story_id,
        sequence_number=next_sequence,
        title=payload.title,
        description=payload.description,
        duration=payload.duration,
        camera_type=payload.camera_type,
        atmosphere_tags=payload.atmosphere_tags,
        frame_rate=payload.frame_rate or story.frame_rate,
        size=payload.size or story.resolution,
        status="ready",
        video_status="idle",
    )
    db.add(storyboard)
    story.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(storyboard)
    return get_storyboard_or_404(db, storyboard.id)


@router.post("/{story_id}/characters/{character_id}/generate-image", response_model=GenerationResponse)
def make_character_image(story_id: int, character_id: int, db: Session = Depends(get_db)):
    character = db.get(Character, character_id)
    if character is None or character.story_id != story_id:
        raise HTTPException(status_code=404, detail="Character not found")
    generate_character_image(db, character)
    db.commit()
    return GenerationResponse(message="角色图已生成")


@router.post("/{story_id}/scenes/{scene_id}/generate-image", response_model=GenerationResponse)
def make_scene_image(story_id: int, scene_id: int, db: Session = Depends(get_db)):
    scene = db.get(Scene, scene_id)
    if scene is None or scene.story_id != story_id:
        raise HTTPException(status_code=404, detail="Scene not found")
    generate_scene_asset(db, scene)
    db.commit()
    return GenerationResponse(message="场景图已生成")


@router.post("/{story_id}/props/{prop_id}/generate-image", response_model=GenerationResponse)
def make_prop_image(story_id: int, prop_id: int, db: Session = Depends(get_db)):
    prop = db.get(Prop, prop_id)
    if prop is None or prop.story_id != story_id:
        raise HTTPException(status_code=404, detail="Prop not found")
    generate_prop_asset(db, prop)
    db.commit()
    return GenerationResponse(message="道具图已生成")


@router.get("/{story_id}/sessions", response_model=list[StoryChatSessionRead])
def list_sessions(story_id: int, db: Session = Depends(get_db)):
    story = get_story_or_404(db, story_id)
    return story.chat_sessions


@router.post("/{story_id}/sessions", response_model=StoryChatSessionRead)
def create_session(story_id: int, payload: StoryChatSessionCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    session = StoryChatSession(story_id=story_id, **payload.model_dump())
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("/{story_id}/sessions/{session_id}/messages", response_model=list[StoryChatMessageRead])
def list_messages(story_id: int, session_id: int, db: Session = Depends(get_db)):
    story = get_story_or_404(db, story_id)
    session = next((item for item in story.chat_sessions if item.id == session_id), None)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.messages


@router.post("/{story_id}/sessions/{session_id}/messages", response_model=list[StoryChatMessageRead])
def send_message(story_id: int, session_id: int, payload: StoryChatMessageCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    session = db.get(StoryChatSession, session_id)
    if session is None or session.story_id != story_id:
        raise HTTPException(status_code=404, detail="Session not found")

    agent = db.get(Agent, payload.agent_id) if payload.agent_id else None
    if agent is not None:
        session.agent_id = agent.id
    else:
        agent = db.get(Agent, session.agent_id) if session.agent_id else None

    add_chat_message(db, session, payload.role, payload.content)
    reply = make_assistant_reply(db, story, payload.content, agent)
    add_chat_message(db, session, "assistant", reply)
    db.commit()
    db.refresh(session)
    return session.messages


@router.post("/{story_id}/sessions/{session_id}/messages/stream")
def send_message_stream(story_id: int, session_id: int, payload: StoryChatMessageCreate, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    session = db.get(StoryChatSession, session_id)
    if session is None or session.story_id != story_id:
        raise HTTPException(status_code=404, detail="Session not found")

    agent = db.get(Agent, payload.agent_id) if payload.agent_id else None
    if agent is not None:
        session.agent_id = agent.id
    else:
        agent = db.get(Agent, session.agent_id) if session.agent_id else None

    user_message = add_chat_message(db, session, payload.role, payload.content)
    db.commit()
    db.refresh(user_message)
    user_message_id = user_message.id
    prompt = payload.content
    selected_agent_id = agent.id if agent is not None else None

    def event(data: dict) -> str:
        return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"

    def generate():
        yield event({"type": "user", "id": user_message_id})
        chunks: list[str] = []
        streamed = False

        with SessionLocal() as stream_db:
            stream_story = stream_db.get(Story, story_id)
            stream_session = stream_db.get(StoryChatSession, session_id)
            stream_agent = stream_db.get(Agent, selected_agent_id) if selected_agent_id else None
            if stream_story is None or stream_session is None or stream_session.story_id != story_id:
                yield event({"type": "delta", "content": "会话或故事不存在，请刷新后重试。"})
                yield event({"type": "done", "id": None})
                return

            for chunk in stream_assistant_reply(stream_db, stream_story, prompt, stream_agent) or []:
                streamed = True
                chunks.append(chunk)
                yield event({"type": "delta", "content": chunk})

            if not streamed:
                fallback = make_assistant_reply(stream_db, stream_story, prompt, stream_agent)
                step = 16
                for index in range(0, len(fallback), step):
                    chunk = fallback[index : index + step]
                    chunks.append(chunk)
                    yield event({"type": "delta", "content": chunk})

            reply = "".join(chunks)
            assistant_message = add_chat_message(stream_db, stream_session, "assistant", reply)
            stream_db.commit()
            stream_db.refresh(assistant_message)
            yield event({"type": "done", "id": assistant_message.id})

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.post("/{story_id}/append-message-to-script/{message_id}", response_model=GenerationResponse)
def append_message_to_script(story_id: int, message_id: int, db: Session = Depends(get_db)):
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    for session in story.chat_sessions:
        for message in session.messages:
            if message.id == message_id:
                story.story_script = f"{story.story_script.rstrip()}\n\n{message.content}\n"
                db.commit()
                return GenerationResponse(message="回复内容已加入故事脚本")
    raise HTTPException(status_code=404, detail="Message not found")
