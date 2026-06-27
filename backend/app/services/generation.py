"""内容生成：脚本 / 分镜 / 角色 / 场景 / 道具 / 素材图的 AI 生成 + fallback"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Agent, AssetImage, Character, Prop, Scene, Story, Storyboard
from .llm import call_llm, extract_json_payload
from .media import media_url, write_svg_placeholder
from .task_worker import create_task_record


# ── 工具函数 ─────────────────────────────────────────────

def clean_text(value, default: str = "") -> str:
    if value is None:
        return default
    return str(value).strip()


def object_items(value) -> list[dict]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def llm_extract_json(db: Session, story: Story, instruction: str):
    """调用 LLM 并尝试提取 JSON，失败返回 None"""
    agent = db.get(Agent, story.agent_id) if story.agent_id else None
    prompt = (
        f"{instruction}\n\n"
        "只返回可解析 JSON，不要 Markdown，不要解释文字。\n\n"
        f"故事名称：{story.name}\n"
        f"故事简介：{story.description}\n"
        f"故事脚本：\n{story.story_script or '暂无脚本'}"
    )
    return extract_json_payload(call_llm(db, story, prompt, agent))


# ── 脚本生成 ──────────────────────────────────────────────

def generate_story_script(db: Session, story: Story) -> str:
    agent = db.get(Agent, story.agent_id) if story.agent_id else None
    genre = agent.genre if agent else "都市悬疑"
    style = agent.writing_style if agent else "节奏紧凑"
    script = (
        f"# {story.name}\n\n"
        f"## 故事简介\n{story.description or '围绕误会、反转和人物关系展开。'}\n\n"
        f"## 第一幕\n在一个{genre}氛围中，主角被卷入一场突发事件，整体风格为{style}。\n\n"
        f"## 第二幕\n人物关系升级，冲突进入正面碰撞，埋下关键线索。\n\n"
        f"## 第三幕\n真相揭晓，情绪反转，形成适合短剧传播的高潮结尾。\n"
    )
    story.story_script = script
    story.status = "scripting"
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="story_script", target_name=story.name)
    return script


def generate_story_cover(story: Story) -> str:
    filename = f"story_cover_{story.id}.svg"
    file_path = write_svg_placeholder(
        filename,
        f"故事封面：{story.name}",
        f"{story.resolution}<br/>{story.description or '短剧故事'}",
        "#f1dccf",
    )
    story.cover_image_path = media_url(file_path)
    return story.cover_image_path


# ── 分镜生成 ──────────────────────────────────────────────

def generate_storyboards(db: Session, story: Story) -> list[Storyboard]:
    # 清除旧分镜
    if story.storyboards:
        for item in list(story.storyboards):
            db.delete(item)
        db.flush()

    extracted = llm_extract_json(
        db, story,
        "请基于故事脚本拆分适合漫剧视频生产的连续分镜。\n"
        "返回 JSON 数组，每项字段：\n"
        "- title: 分镜名称\n"
        "- description: 画面内容和剧情动作\n"
        "- duration: 预计时长，数字，单位秒\n"
        "- camera_type: 镜头类型，例如远景/中景/近景/特写/俯拍/推镜\n"
        "- atmosphere_tags: 氛围标签，逗号分隔\n"
        "分镜数量按剧情需要控制在 6 到 16 个。",
    )
    board_data = object_items(extracted) if extracted else []

    if not board_data:
        board_data = [
            {"title": "雨夜初遇", "description": "女主在雨夜街头第一次遇见男主，双方短暂对视后擦肩而过。",
             "duration": 8.0, "camera_type": "中景", "atmosphere_tags": "悬疑,雨夜"},
            {"title": "屋檐对峙", "description": "男主追上女主，在屋檐下交锋并抛出关键问题。",
             "duration": 6.0, "camera_type": "近景", "atmosphere_tags": "压迫,对峙"},
            {"title": "真相揭晓", "description": "女主回到家中拆开信件，知道这一切另有隐情。",
             "duration": 10.0, "camera_type": "特写", "atmosphere_tags": "反转,克制"},
        ]

    created: list[Storyboard] = []
    for index, item in enumerate(board_data, start=1):
        try:
            duration = float(item.get("duration") or 6)
        except (TypeError, ValueError):
            duration = 6.0
        board = Storyboard(
            story_id=story.id, sequence_number=index,
            title=clean_text(item.get("title"), f"分镜 {index}")[:200],
            description=clean_text(item.get("description")),
            duration=duration,
            camera_type=clean_text(item.get("camera_type")),
            atmosphere_tags=clean_text(item.get("atmosphere_tags") or item.get("tags")),
            frame_rate=story.frame_rate, size=story.resolution, status="ready",
        )
        db.add(board)
        created.append(board)
    story.status = "ready"
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="storyboard", target_name=story.name)
    return created


# ── 角色生成 ──────────────────────────────────────────────

def generate_characters(db: Session, story: Story) -> list[Character]:
    if story.characters:
        for item in list(story.characters):
            db.delete(item)
        db.flush()

    extracted = llm_extract_json(
        db, story,
        "请从故事脚本中提取所有明确或重要的人物角色。\n"
        "返回 JSON 数组，每项字段：\n"
        "- name: 角色姓名或称谓\n"
        "- gender: 性别，不确定则填未知\n"
        "- age: 年龄或年龄段\n"
        "- personality: 性格描述\n"
        "- appearance: 外貌、身份、气质等备注\n"
        "- clothing: 服装或造型\n"
        "- style_keywords: 角色图生成视觉关键词，逗号分隔\n"
        "- storyboard_refs: 出场分镜序号或剧情段落，逗号分隔",
    )
    character_data = object_items(extracted) if extracted else []

    if not character_data:
        character_data = [
            {"name": "女主", "gender": "女", "age": "未知", "personality": "冷静、敏锐",
             "appearance": "短发、风衣、略显疲惫", "clothing": "深色风衣与皮靴",
             "style_keywords": "都市、写实、冷色调", "storyboard_refs": "1,2,3"},
            {"name": "男主", "gender": "男", "age": "未知", "personality": "克制、坚定",
             "appearance": "黑发、西装外套、目光锋利", "clothing": "黑色大衣与衬衫",
             "style_keywords": "都市、写实、强对比", "storyboard_refs": "1,2"},
        ]

    characters: list[Character] = []
    for item in character_data:
        character = Character(
            story_id=story.id,
            name=clean_text(item.get("name"), "未命名角色")[:200],
            gender=clean_text(item.get("gender"), "未知")[:50],
            age=clean_text(item.get("age"), "未知")[:50],
            personality=clean_text(item.get("personality"))[:300],
            appearance=clean_text(item.get("appearance") or item.get("description")),
            clothing=clean_text(item.get("clothing")),
            style_keywords=clean_text(item.get("style_keywords") or item.get("keywords"))[:300],
            storyboard_refs=clean_text(item.get("storyboard_refs") or item.get("storyboards"))[:300],
        )
        db.add(character)
        characters.append(character)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="character_extract", target_name=story.name)
    return characters


# ── 场景 & 道具生成 ────────────────────────────────────────

def generate_assets(db: Session, story: Story) -> tuple[list[Scene], list[Prop]]:
    if story.scenes:
        for item in list(story.scenes):
            db.delete(item)
    if story.props:
        for item in list(story.props):
            db.delete(item)
    db.flush()

    extracted = llm_extract_json(
        db, story,
        "请从故事脚本中提取需要用于画面生成和分镜关联的场景与道具。\n"
        "返回 JSON 对象，字段：\n"
        '{\n  "scenes": [\n'
        '    {"name": "场景名称", "description": "空间、时间、氛围、关键视觉元素", "style_keywords": "视觉关键词，逗号分隔"}\n'
        '  ],\n  "props": [\n'
        '    {"name": "道具名称", "description": "外观、用途、剧情意义", "style_keywords": "视觉关键词，逗号分隔"}\n'
        '  ]\n}\n'
        "只提取对画面或剧情有用的场景/道具。",
    )

    if isinstance(extracted, dict):
        scene_data = object_items(extracted.get("scenes"))
        prop_data = object_items(extracted.get("props"))
    else:
        scene_data, prop_data = [], []

    if not scene_data and not prop_data:
        scene_data = [
            {"name": "雨夜街道", "description": "潮湿地面、霓虹反光、远景车流", "style_keywords": "都市雨夜,冷色,霓虹"},
            {"name": "旧公寓客厅", "description": "狭小、台灯暖光、桌面有旧信件", "style_keywords": "室内,悬疑,暖冷对比"},
        ]
        prop_data = [
            {"name": "黑色雨伞", "description": "长柄、略旧、表面有水珠", "style_keywords": "写实,雨夜"},
            {"name": "密封信件", "description": "发黄纸张、封蜡残缺", "style_keywords": "悬疑,复古"},
        ]

    scenes = [
        Scene(story_id=story.id, name=clean_text(item.get("name"), "未命名场景")[:200],
              description=clean_text(item.get("description")),
              style_keywords=clean_text(item.get("style_keywords") or item.get("keywords"))[:300])
        for item in scene_data
    ]
    props = [
        Prop(story_id=story.id, name=clean_text(item.get("name"), "未命名道具")[:200],
             description=clean_text(item.get("description")),
             style_keywords=clean_text(item.get("style_keywords") or item.get("keywords"))[:300])
        for item in prop_data
    ]
    for scene in scenes:
        db.add(scene)
    for prop in props:
        db.add(prop)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="scene_extract", target_name=story.name)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="prop_extract", target_name=story.name)
    return scenes, props


# ── 素材图生成 ────────────────────────────────────────────

def generate_character_image(db: Session, character: Character) -> Character:
    version_count = len(
        db.scalars(select(AssetImage).where(AssetImage.asset_type == "character", AssetImage.asset_id == character.id)).all()
    )
    filename = f"character_{character.id}_{version_count + 1}.svg"
    file_path = write_svg_placeholder(
        filename, f"角色图：{character.name}",
        f"{character.personality}<br/>{character.appearance}<br/>{character.clothing}",
        "#d9e9ff",
    )
    image_url = media_url(file_path)
    db.add(AssetImage(asset_type="character", asset_id=character.id, image_path=image_url, is_selected=not character.image_path))
    if not character.image_path:
        character.image_path = image_url
    create_task_record(db, story_id=character.story_id, storyboard_id=None, task_type="character_image", target_name=character.name)
    return character


def generate_scene_image(db: Session, storyboard: Storyboard) -> Storyboard:
    filename = f"storyboard_scene_{storyboard.id}.svg"
    file_path = write_svg_placeholder(
        filename, f"分镜 {storyboard.sequence_number}: {storyboard.title}",
        storyboard.description, "#dff7e2",
    )
    storyboard.scene_image_path = media_url(file_path)
    storyboard.status = "ready"
    create_task_record(db, story_id=storyboard.story_id, storyboard_id=storyboard.id, task_type="scene_image", target_name=storyboard.title)
    return storyboard


def generate_scene_asset(db: Session, scene: Scene) -> Scene:
    version_count = len(db.scalars(select(AssetImage).where(AssetImage.asset_type == "scene", AssetImage.asset_id == scene.id)).all())
    filename = f"scene_{scene.id}_{version_count + 1}.svg"
    file_path = write_svg_placeholder(filename, f"场景图：{scene.name}", scene.description, "#f4ead8")
    image_url = media_url(file_path)
    db.add(AssetImage(asset_type="scene", asset_id=scene.id, image_path=image_url, is_selected=not scene.image_path))
    if not scene.image_path:
        scene.image_path = image_url
    create_task_record(db, story_id=scene.story_id, storyboard_id=None, task_type="scene_image", target_name=scene.name)
    return scene


def generate_prop_asset(db: Session, prop: Prop) -> Prop:
    version_count = len(db.scalars(select(AssetImage).where(AssetImage.asset_type == "prop", AssetImage.asset_id == prop.id)).all())
    filename = f"prop_{prop.id}_{version_count + 1}.svg"
    file_path = write_svg_placeholder(filename, f"道具图：{prop.name}", prop.description, "#f9e1e1")
    image_url = media_url(file_path)
    db.add(AssetImage(asset_type="prop", asset_id=prop.id, image_path=image_url, is_selected=not prop.image_path))
    if not prop.image_path:
        prop.image_path = image_url
    create_task_record(db, story_id=prop.story_id, storyboard_id=None, task_type="prop_image", target_name=prop.name)
    return prop
