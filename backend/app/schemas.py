from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AgentBase(BaseModel):
    name: str
    model: str = ""
    system_prompt: str = ""
    writing_style: str = ""
    genre: str = ""
    split_prompt: str = ""


class AgentRead(AgentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class StoryBase(BaseModel):
    name: str
    description: str = ""
    resolution: str = "1080x1920"
    frame_rate: int = 24
    notes: str = ""
    output_path: str = ""
    style_tags: str = ""
    agent_id: int | None = None


class StoryCreate(StoryBase):
    pass


class StoryUpdate(StoryBase):
    status: str = "draft"
    story_script: str = ""


class StorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    cover_image_path: str = ""
    resolution: str
    frame_rate: int
    status: str
    output_path: str
    created_at: datetime
    updated_at: datetime


class CharacterRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    gender: str
    age: str = ""
    personality: str
    appearance: str
    clothing: str
    style_keywords: str
    storyboard_refs: str
    image_path: str
    story_id: int
    story_name: str = ""
    created_at: datetime
    images: list["AssetImageRead"] = Field(default_factory=list)


class CharacterCreate(BaseModel):
    name: str
    gender: str = ""
    age: str = ""
    personality: str = ""
    appearance: str = ""
    clothing: str = ""
    style_keywords: str = ""
    storyboard_refs: str = ""
    story_id: int | None = None


class SceneRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    style_keywords: str
    image_path: str
    story_id: int
    story_name: str = ""
    created_at: datetime
    images: list["AssetImageRead"] = Field(default_factory=list)


class SceneCreate(BaseModel):
    name: str
    description: str = ""
    style_keywords: str = ""
    story_id: int | None = None


class PropRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    style_keywords: str
    image_path: str
    story_id: int
    story_name: str = ""
    created_at: datetime
    images: list["AssetImageRead"] = Field(default_factory=list)


class PropCreate(BaseModel):
    name: str
    description: str = ""
    style_keywords: str = ""
    story_id: int | None = None


class AssetImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    asset_type: str
    asset_id: int
    image_path: str
    is_selected: bool
    created_at: datetime


class AssetLibrary(BaseModel):
    characters: list[CharacterRead]
    scenes: list[SceneRead]
    props: list[PropRead]


class StoryboardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    story_id: int
    sequence_number: int
    title: str
    description: str
    duration: float
    camera_type: str
    atmosphere_tags: str
    scene_image_path: str
    frame_rate: int
    size: str
    status: str
    video_status: str
    video_result_text: str
    characters: list[CharacterRead] = Field(default_factory=list)
    scenes: list[SceneRead] = Field(default_factory=list)
    props: list[PropRead] = Field(default_factory=list)
    sub_storyboards: list["SubStoryboardRead"] = Field(default_factory=list)


class StoryboardCreate(BaseModel):
    title: str
    description: str = ""
    duration: float = 5.0
    camera_type: str = ""
    atmosphere_tags: str = ""
    frame_rate: int = 24
    size: str = ""


class VideoVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    sub_storyboard_id: int
    version_number: int
    file_path: str
    cover_image_path: str
    duration: float
    is_current: bool
    status: str
    generation_params: str
    created_at: datetime


class SubStoryboardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    storyboard_id: int
    sequence_number: int
    description: str
    duration: float
    inherit_last_frame: bool
    status: str
    created_at: datetime
    video_versions: list[VideoVersionRead] = Field(default_factory=list)


class StoryboardUpdate(BaseModel):
    title: str
    description: str
    duration: float
    camera_type: str = ""
    atmosphere_tags: str = ""
    frame_rate: int = 24
    size: str = ""
    character_ids: list[int] = []
    scene_ids: list[int] = []
    prop_ids: list[int] = []


class StoryChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    role: str
    content: str
    message_type: str
    created_at: datetime


class StoryChatSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    agent_id: int | None
    is_default: bool
    created_at: datetime
    updated_at: datetime


class StoryChatSessionCreate(BaseModel):
    title: str
    agent_id: int | None = None


class StoryChatMessageCreate(BaseModel):
    content: str
    role: str = "user"
    agent_id: int | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    story_id: int
    storyboard_id: int | None
    task_type: str
    target_name: str
    workflow_type: str
    status: str
    error_message: str
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class SettingItem(BaseModel):
    key: str
    value: str


class StoryDetail(StorySummary):
    notes: str
    style_tags: str
    story_script: str
    agent_id: int | None
    characters: list[CharacterRead]
    scenes: list[SceneRead]
    props: list[PropRead]
    storyboards: list[StoryboardRead]
    chat_sessions: list[StoryChatSessionRead]
    tasks: list[TaskRead]


class GenerationResponse(BaseModel):
    message: str


StoryboardRead.model_rebuild()
SubStoryboardRead.model_rebuild()
VideoVersionRead.model_rebuild()
StoryboardCreate.model_rebuild()
CharacterRead.model_rebuild()
SceneRead.model_rebuild()
PropRead.model_rebuild()
StoryDetail.model_rebuild()
