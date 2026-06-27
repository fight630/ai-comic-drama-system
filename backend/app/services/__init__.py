# 向后兼容：所有符号仍可从 app.services 导入
from .media import media_url, write_svg_placeholder
from .llm import extract_json_payload, call_llm, stream_assistant_reply, llm_settings
from .generation import (
    generate_story_script,
    generate_story_cover,
    generate_storyboards,
    generate_characters,
    generate_assets,
    generate_character_image,
    generate_scene_image,
    generate_scene_asset,
    generate_prop_asset,
)
from .chat import add_chat_message, make_assistant_reply
from .task_worker import task_worker, recover_stalled_tasks, create_task_record

__all__ = [
    "media_url",
    "write_svg_placeholder",
    "extract_json_payload",
    "call_llm",
    "stream_assistant_reply",
    "llm_settings",
    "generate_story_script",
    "generate_story_cover",
    "generate_storyboards",
    "generate_characters",
    "generate_assets",
    "generate_character_image",
    "generate_scene_image",
    "generate_scene_asset",
    "generate_prop_asset",
    "add_chat_message",
    "make_assistant_reply",
    "task_worker",
    "recover_stalled_tasks",
    "create_task_record",
]
