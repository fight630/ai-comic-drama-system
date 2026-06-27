from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


storyboard_character = Table(
    "storyboard_character",
    Base.metadata,
    Column("storyboard_id", ForeignKey("storyboard.id"), primary_key=True),
    Column("character_id", ForeignKey("character.id"), primary_key=True),
)

storyboard_scene = Table(
    "storyboard_scene",
    Base.metadata,
    Column("storyboard_id", ForeignKey("storyboard.id"), primary_key=True),
    Column("scene_id", ForeignKey("scene.id"), primary_key=True),
)

storyboard_prop = Table(
    "storyboard_prop",
    Base.metadata,
    Column("storyboard_id", ForeignKey("storyboard.id"), primary_key=True),
    Column("prop_id", ForeignKey("prop.id"), primary_key=True),
)


class Story(Base):
    __tablename__ = "story"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    cover_image_path: Mapped[str] = mapped_column(String(500), default="")
    resolution: Mapped[str] = mapped_column(String(50), default="1080x1920")
    frame_rate: Mapped[int] = mapped_column(Integer, default=24)
    notes: Mapped[str] = mapped_column(Text, default="")
    output_path: Mapped[str] = mapped_column(String(500), default="")
    style_tags: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(50), default="draft")
    story_script: Mapped[str] = mapped_column(Text, default="")
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    agent = relationship("Agent")
    characters = relationship("Character", back_populates="story", cascade="all, delete-orphan")
    scenes = relationship("Scene", back_populates="story", cascade="all, delete-orphan")
    props = relationship("Prop", back_populates="story", cascade="all, delete-orphan")
    storyboards = relationship("Storyboard", back_populates="story", cascade="all, delete-orphan")
    chat_sessions = relationship("StoryChatSession", back_populates="story", cascade="all, delete-orphan")
    tasks = relationship("TaskQueue", back_populates="story", cascade="all, delete-orphan")


class Agent(Base):
    __tablename__ = "agent"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200))
    model: Mapped[str] = mapped_column(String(100), default="")
    system_prompt: Mapped[str] = mapped_column(Text, default="")
    writing_style: Mapped[str] = mapped_column(String(200), default="")
    genre: Mapped[str] = mapped_column(String(200), default="")
    split_prompt: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Character(Base):
    __tablename__ = "character"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    name: Mapped[str] = mapped_column(String(200))
    gender: Mapped[str] = mapped_column(String(50), default="")
    age: Mapped[str] = mapped_column(String(50), default="")
    personality: Mapped[str] = mapped_column(String(300), default="")
    appearance: Mapped[str] = mapped_column(Text, default="")
    clothing: Mapped[str] = mapped_column(Text, default="")
    style_keywords: Mapped[str] = mapped_column(String(300), default="")
    storyboard_refs: Mapped[str] = mapped_column(String(300), default="")
    image_path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    story = relationship("Story", back_populates="characters")
    storyboards = relationship("Storyboard", secondary=storyboard_character, back_populates="characters")


class Scene(Base):
    __tablename__ = "scene"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    style_keywords: Mapped[str] = mapped_column(String(300), default="")
    image_path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    story = relationship("Story", back_populates="scenes")
    storyboards = relationship("Storyboard", secondary=storyboard_scene, back_populates="scenes")


class Prop(Base):
    __tablename__ = "prop"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    style_keywords: Mapped[str] = mapped_column(String(300), default="")
    image_path: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    story = relationship("Story", back_populates="props")
    storyboards = relationship("Storyboard", secondary=storyboard_prop, back_populates="props")


class AssetImage(Base):
    __tablename__ = "asset_image"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    asset_type: Mapped[str] = mapped_column(String(30))
    asset_id: Mapped[int] = mapped_column(Integer)
    image_path: Mapped[str] = mapped_column(String(500), default="")
    is_selected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Storyboard(Base):
    __tablename__ = "storyboard"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    sequence_number: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(String(200), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    duration: Mapped[float] = mapped_column(Float, default=5.0)
    camera_type: Mapped[str] = mapped_column(String(100), default="")
    atmosphere_tags: Mapped[str] = mapped_column(String(300), default="")
    scene_image_path: Mapped[str] = mapped_column(String(500), default="")
    frame_rate: Mapped[int] = mapped_column(Integer, default=24)
    size: Mapped[str] = mapped_column(String(50), default="")
    status: Mapped[str] = mapped_column(String(50), default="pending")
    video_status: Mapped[str] = mapped_column(String(50), default="idle")
    video_result_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    story = relationship("Story", back_populates="storyboards")
    characters = relationship("Character", secondary=storyboard_character, back_populates="storyboards")
    scenes = relationship("Scene", secondary=storyboard_scene, back_populates="storyboards")
    props = relationship("Prop", secondary=storyboard_prop, back_populates="storyboards")
    sub_storyboards = relationship("SubStoryboard", back_populates="storyboard", cascade="all, delete-orphan")
    tasks = relationship("TaskQueue", back_populates="storyboard")


class SubStoryboard(Base):
    __tablename__ = "sub_storyboard"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    storyboard_id: Mapped[int] = mapped_column(ForeignKey("storyboard.id"))
    sequence_number: Mapped[int] = mapped_column(Integer)
    description: Mapped[str] = mapped_column(Text, default="")
    duration: Mapped[float] = mapped_column(Float, default=5.0)
    inherit_last_frame: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    storyboard = relationship("Storyboard", back_populates="sub_storyboards")
    video_versions = relationship("VideoVersion", back_populates="sub_storyboard", cascade="all, delete-orphan")


class VideoVersion(Base):
    __tablename__ = "video_version"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sub_storyboard_id: Mapped[int] = mapped_column(ForeignKey("sub_storyboard.id"))
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    file_path: Mapped[str] = mapped_column(String(500), default="")
    cover_image_path: Mapped[str] = mapped_column(String(500), default="")
    duration: Mapped[float] = mapped_column(Float, default=0)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(50), default="queued")
    generation_params: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    sub_storyboard = relationship("SubStoryboard", back_populates="video_versions")


class StoryChatSession(Base):
    __tablename__ = "story_chat_session"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    title: Mapped[str] = mapped_column(String(200))
    agent_id: Mapped[int | None] = mapped_column(ForeignKey("agent.id"), nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    story = relationship("Story", back_populates="chat_sessions")
    agent = relationship("Agent")
    messages = relationship("StoryChatMessage", back_populates="session", cascade="all, delete-orphan")


class StoryChatMessage(Base):
    __tablename__ = "story_chat_message"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("story_chat_session.id"))
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    message_type: Mapped[str] = mapped_column(String(50), default="text")
    related_storyboard_id: Mapped[int | None] = mapped_column(ForeignKey("storyboard.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    session = relationship("StoryChatSession", back_populates="messages")


class TaskQueue(Base):
    __tablename__ = "task_queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[int] = mapped_column(ForeignKey("story.id"))
    storyboard_id: Mapped[int | None] = mapped_column(ForeignKey("storyboard.id"), nullable=True)
    task_type: Mapped[str] = mapped_column(String(100))
    target_name: Mapped[str] = mapped_column(String(200), default="")
    workflow_type: Mapped[str] = mapped_column(String(100), default="")
    status: Mapped[str] = mapped_column(String(50), default="queued")
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    story = relationship("Story", back_populates="tasks")
    storyboard = relationship("Storyboard", back_populates="tasks")


class SystemConfig(Base):
    __tablename__ = "system_config"

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
