from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import MEDIA_DIR
from .models import Agent, Character, Prop, Scene, Story, StoryChatSession, StoryChatMessage, Storyboard, SubStoryboard, SystemConfig, TaskQueue, VideoVersion
from .services import (
    add_chat_message,
    create_task_record,
    generate_character_image,
    generate_prop_asset,
    generate_story_cover,
    generate_scene_asset,
    generate_scene_image,
    media_url,
    write_svg_placeholder,
)


AGENTS = [
    {
        "name": "漫剧故事脚本生成智能体",
        "model": "gpt-4.1",
        "system_prompt": "你是专业漫剧编剧和故事架构师。用户给出一句话、题材或人物关系后，你需要扩展为可拍摄的漫剧故事脚本，包含故事简介、三幕结构、主要冲突、反转点和每幕关键情绪。",
        "writing_style": "强钩子、强冲突、短句高节奏",
        "genre": "漫剧故事生成",
        "split_prompt": "先提炼核心卖点，再扩展三幕剧情，最后输出适合后续分镜的脚本文本。",
    },
    {
        "name": "漫剧故事续写智能体",
        "model": "gpt-4.1-mini",
        "system_prompt": "你是连续剧式漫剧编剧，擅长在不破坏已有设定的前提下续写剧情。你需要承接用户给出的故事脚本，延续人物动机、悬念和情绪，并给出下一段可直接使用的剧本文字。",
        "writing_style": "承接自然、悬念递进、结尾留钩子",
        "genre": "故事续写",
        "split_prompt": "先复述承接点，再续写剧情，最后给出下一段悬念或选择。",
    },
    {
        "name": "漫剧角色提取智能体",
        "model": "gpt-4.1-mini",
        "system_prompt": "你是漫剧角色统筹。你需要从故事脚本中提取全部角色，整理姓名、性别、身份、性格、外貌、服装、关系、出场分镜和可用于角色图生成的视觉关键词。",
        "writing_style": "细节丰富",
        "genre": "角色提取",
        "split_prompt": "按角色重要程度输出结构化角色设定，并标明首次出场位置。",
    },
    {
        "name": "漫剧场景道具提取智能体",
        "model": "gpt-4.1-mini",
        "system_prompt": "你是漫剧美术指导。你需要从脚本中提取场景和关键道具，补充空间氛围、时代质感、材质、光线、颜色和可用于生成图片的关键词。",
        "writing_style": "画面化、材质明确、氛围清晰",
        "genre": "场景道具提取",
        "split_prompt": "分别输出场景清单和道具清单，每项包含描述与视觉关键词。",
    },
    {
        "name": "漫剧分镜导演智能体",
        "model": "gpt-4.1",
        "system_prompt": "你是专业漫剧导演和分镜师。你需要基于故事脚本拆分分镜，设计每个分镜的画面内容、镜头类型、人物调度、氛围标签、时长、画面比例和生成视频时应关注的动作。",
        "writing_style": "镜头感强、动作明确、节奏可拍",
        "genre": "脚本转分镜",
        "split_prompt": "按剧情推进拆成连续分镜，每个分镜包含标题、内容、镜头、时长、氛围、角色和素材需求。",
    },
    {
        "name": "漫剧总导演审稿智能体",
        "model": "gpt-4.1-mini",
        "system_prompt": "你是漫剧总导演和内容审稿人。你需要检查故事脚本、角色、场景、分镜之间是否一致，指出节奏问题、画面缺口、角色动机不清和可增强的反转点。",
        "writing_style": "专业审稿、问题明确、给出可执行修改",
        "genre": "导演审稿",
        "split_prompt": "先列问题，再给优化方案，最后输出可直接替换的改写建议。",
    },
]

SETTINGS = {
    "llm_provider_name": "OpenAI",
    "llm_base_url": "http://127.0.0.1:8001/v1",
    "llm_api_key": "demo-key",
    "llm_model": "gpt-4.1",
    "llm_timeout": "60",
    "comfyui_base_url": "http://127.0.0.1:8188",
    "default_output_dir": "F:\\videos",
    "default_thumb_dir": "F:\\videos\\thumbs",
    "database_path": "data\\app.db",
}

STORY_TEMPLATES = [
    {
        "story": {
            "name": "雨夜来信",
            "description": "一封匿名来信打破平静生活，女主被迫追查真相。",
            "resolution": "1080x1920",
            "notes": "主打都市悬疑与情感反转。",
            "output_path": "F:\\videos\\story_001",
            "style_tags": "都市,悬疑,反转",
            "status": "ready",
            "agent_name": "漫剧故事脚本生成智能体",
            "story_script": """# 雨夜来信

## 故事简介
一封匿名来信打破平静生活，女主被迫追查真相。

## 第一幕
女主在加班归途收到匿名信件，信中内容直指她已经遗忘的一段往事。

## 第二幕
她在雨夜街头遇见男主，双方围绕信件来源展开对峙，线索逐步汇聚。

## 第三幕
女主回到旧公寓打开最终证据，发现男主并非敌人，而是来提醒她的人。
""",
        },
        "sessions": [
            {
                "title": "默认会话",
                "agent_name": "漫剧故事脚本生成智能体",
                "is_default": True,
                "messages": [
                    ("assistant", "已为该故事准备默认会话。你可以继续补充剧情、角色或分镜。"),
                    ("user", "请加强第二幕的对峙感。"),
                    ("assistant", "建议将第二幕控制在 2 个强冲突镜头内，并加入雨声与停顿强化压迫感。"),
                ],
            },
            {
                "title": "角色深化",
                "agent_name": "漫剧角色提取智能体",
                "is_default": False,
                "messages": [
                    ("user", "帮我补全女主的人物小传。"),
                    ("assistant", "女主表面冷静克制，本质上对过去的背叛事件始终保持警惕，这决定了她对任何线索都带着防备。"),
                ],
            },
        ],
        "characters": [
            {
                "name": "女主",
                "gender": "女",
                "personality": "冷静、敏锐",
                "appearance": "短发、风衣、略显疲惫",
                "clothing": "深色风衣与皮靴",
                "style_keywords": "都市、写实、冷色调",
                "storyboard_refs": "1,2,3",
                "generate_image": True,
            },
            {
                "name": "男主",
                "gender": "男",
                "personality": "克制、坚定",
                "appearance": "黑发、西装外套、目光锋利",
                "clothing": "黑色大衣与衬衫",
                "style_keywords": "都市、写实、强对比",
                "storyboard_refs": "1,2",
                "generate_image": True,
            },
            {
                "name": "匿名寄信人",
                "gender": "未知",
                "personality": "隐秘、操控感强",
                "appearance": "始终不露全脸",
                "clothing": "帽衫与手套",
                "style_keywords": "悬疑、剪影、压迫",
                "storyboard_refs": "3",
                "generate_image": False,
            },
        ],
        "scenes": [
            {
                "name": "雨夜街道",
                "description": "潮湿地面、霓虹反光、远景车流",
                "style_keywords": "都市雨夜,冷色,霓虹",
                "generate_image": True,
            },
            {
                "name": "旧公寓客厅",
                "description": "狭小、台灯暖光、桌面有旧信件",
                "style_keywords": "室内,悬疑,暖冷对比",
                "generate_image": True,
            },
            {
                "name": "地下停车场",
                "description": "光线昏暗、回声空旷、带水迹地面",
                "style_keywords": "低照度,悬疑,工业感",
                "generate_image": False,
            },
        ],
        "props": [
            {
                "name": "黑色雨伞",
                "description": "长柄、略旧、表面有水珠",
                "style_keywords": "写实,雨夜",
                "generate_image": True,
            },
            {
                "name": "密封信件",
                "description": "发黄纸张、封蜡残缺",
                "style_keywords": "悬疑,复古",
                "generate_image": True,
            },
            {
                "name": "旧录音笔",
                "description": "金属外壳，按键磨损明显",
                "style_keywords": "证据,写实,金属",
                "generate_image": False,
            },
        ],
        "storyboards": [
            {
                "sequence_number": 1,
                "title": "雨夜初遇",
                "description": "女主在雨夜街头第一次遇见男主，双方短暂对视后擦肩而过。",
                "duration": 8.0,
                "camera_type": "中景",
                "atmosphere_tags": "悬疑,雨夜",
                "frame_rate": 24,
                "status": "completed",
                "video_status": "completed",
                "video_result_text": "视频任务已完成，输出尺寸 1080x1920，可继续重生成。",
                "generate_scene_image": True,
                "queue_video_task": True,
            },
            {
                "sequence_number": 2,
                "title": "屋檐对峙",
                "description": "男主追上女主，在屋檐下交锋并抛出关键问题。",
                "duration": 6.0,
                "camera_type": "近景",
                "atmosphere_tags": "压迫,对峙",
                "frame_rate": 24,
                "status": "ready",
                "video_status": "queued",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": True,
            },
            {
                "sequence_number": 3,
                "title": "真相揭晓",
                "description": "女主回到家中拆开信件，知道这一切另有隐情。",
                "duration": 10.0,
                "camera_type": "特写",
                "atmosphere_tags": "反转,克制",
                "frame_rate": 24,
                "status": "ready",
                "video_status": "idle",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": False,
            },
        ],
    },
    {
        "story": {
            "name": "旧站台重逢",
            "description": "多年未见的两人在废弃火车站重逢，一段被搁置的约定重新浮现。",
            "resolution": "1920x1080",
            "notes": "偏情感向，节奏慢于悬疑故事。",
            "output_path": "F:\\videos\\story_002",
            "style_tags": "情感,重逢,旧时光",
            "status": "ready",
            "agent_name": "漫剧故事脚本生成智能体",
            "story_script": """# 旧站台重逢

## 故事简介
多年未见的两人在废弃站台再次相见，被搁置的约定重新被提起。

## 第一幕
女主收到一张旧车票，按约来到早已停运的老站台。

## 第二幕
男主现身，两人围绕当年失约的原因展开对话，情绪反复拉扯。

## 第三幕
列车不会再来，但两人决定补上那次没有完成的告别。
""",
        },
        "sessions": [
            {
                "title": "默认会话",
                "agent_name": "漫剧故事脚本生成智能体",
                "is_default": True,
                "messages": [
                    ("assistant", "这个故事适合使用留白较多的镜头语言。"),
                    ("user", "结尾能再克制一点吗？"),
                    ("assistant", "可以把最后的拥抱改为并肩站立，看向远处废弃铁轨，更符合克制的情绪落点。"),
                ],
            },
            {
                "title": "分镜节奏",
                "agent_name": "漫剧分镜导演智能体",
                "is_default": False,
                "messages": [
                    ("user", "每个镜头时长控制在多少更合适？"),
                    ("assistant", "建议主要镜头维持在 5 到 7 秒，情绪停顿镜头可放宽到 8 秒。"),
                ],
            },
        ],
        "characters": [
            {
                "name": "林夏",
                "gender": "女",
                "personality": "内敛、倔强",
                "appearance": "长发、浅色风衣、眼神柔和",
                "clothing": "米色长风衣与针织衫",
                "style_keywords": "文艺、柔光、胶片感",
                "storyboard_refs": "1,2,3",
                "generate_image": True,
            },
            {
                "name": "周叙",
                "gender": "男",
                "personality": "沉稳、克制",
                "appearance": "短发、旧呢子大衣、略显疲惫",
                "clothing": "深灰大衣与围巾",
                "style_keywords": "文艺、写实、秋冬",
                "storyboard_refs": "2,3",
                "generate_image": True,
            },
        ],
        "scenes": [
            {
                "name": "废弃站台",
                "description": "褪色站牌、长椅斑驳、空气中有薄雾",
                "style_keywords": "旧时光,胶片,柔雾",
                "generate_image": True,
            },
            {
                "name": "铁轨尽头",
                "description": "铁轨延伸到远方，天色将暗，光线柔和",
                "style_keywords": "远景,黄昏,情绪",
                "generate_image": False,
            },
        ],
        "props": [
            {
                "name": "旧车票",
                "description": "边缘磨损、印字模糊，带着折痕",
                "style_keywords": "复古,纸张,纪念物",
                "generate_image": True,
            },
            {
                "name": "手写信",
                "description": "纸张偏黄，字迹工整，装在透明信封里",
                "style_keywords": "怀旧,细节,情感",
                "generate_image": False,
            },
        ],
        "storyboards": [
            {
                "sequence_number": 1,
                "title": "站台独等",
                "description": "林夏站在废弃站台上，指尖捏着旧车票，远处风声很轻。",
                "duration": 7.0,
                "camera_type": "远景",
                "atmosphere_tags": "怀旧,空旷",
                "frame_rate": 24,
                "status": "completed",
                "video_status": "completed",
                "video_result_text": "首版视频已完成，适合作为开场镜头。",
                "generate_scene_image": True,
                "queue_video_task": False,
            },
            {
                "sequence_number": 2,
                "title": "多年重逢",
                "description": "周叙缓慢走入画面，两人在站台尽头无声对望。",
                "duration": 6.0,
                "camera_type": "中远景",
                "atmosphere_tags": "克制,重逢",
                "frame_rate": 24,
                "status": "ready",
                "video_status": "idle",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": False,
            },
            {
                "sequence_number": 3,
                "title": "补上的告别",
                "description": "两人并肩看向铁轨尽头，没有说再见，但情绪已落下。",
                "duration": 8.0,
                "camera_type": "背影中景",
                "atmosphere_tags": "留白,治愈",
                "frame_rate": 24,
                "status": "ready",
                "video_status": "queued",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": True,
            },
        ],
    },
    {
        "story": {
            "name": "倒计时直播",
            "description": "一场即将下播的直播间里，主播在最后十分钟接到一通改变命运的电话。",
            "resolution": "1080x1920",
            "notes": "偏短平快，适合竖屏节奏。",
            "output_path": "F:\\videos\\story_003",
            "style_tags": "都市,直播,反转",
            "status": "draft",
            "agent_name": "漫剧分镜导演智能体",
            "story_script": """# 倒计时直播

## 故事简介
主播在直播倒计时的最后阶段接到陌生来电，观众逐渐发现这不是普通连线。

## 第一幕
直播间流量低迷，主播强撑状态维持互动。

## 第二幕
陌生电话打进来，对方知道主播从未公开的秘密。

## 第三幕
她在直播镜头前做出选择，决定公开真相。
""",
        },
        "sessions": [
            {
                "title": "默认会话",
                "agent_name": "漫剧分镜导演智能体",
                "is_default": True,
                "messages": [
                    ("assistant", "这个故事更适合竖屏快切与弹幕信息叠加。"),
                ],
            }
        ],
        "characters": [
            {
                "name": "主播安可",
                "gender": "女",
                "personality": "外放、抗压、隐藏脆弱",
                "appearance": "高马尾、直播妆容、神情紧绷",
                "clothing": "亮片上衣与耳返设备",
                "style_keywords": "直播间,霓虹,都市感",
                "storyboard_refs": "1,2,3",
                "generate_image": False,
            }
        ],
        "scenes": [
            {
                "name": "直播间",
                "description": "屏幕补光、桌面麦克风、弹幕氛围浓",
                "style_keywords": "竖屏,直播,高饱和",
                "generate_image": False,
            }
        ],
        "props": [
            {
                "name": "来电手机",
                "description": "屏幕不断震动，来电显示未知号码",
                "style_keywords": "现代,电子设备,紧张",
                "generate_image": False,
            }
        ],
        "storyboards": [
            {
                "sequence_number": 1,
                "title": "直播倒计时",
                "description": "主播看向右上角的剩余时间，强颜欢笑继续读弹幕。",
                "duration": 5.0,
                "camera_type": "近景",
                "atmosphere_tags": "紧张,都市",
                "frame_rate": 24,
                "status": "pending",
                "video_status": "idle",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": False,
            },
            {
                "sequence_number": 2,
                "title": "未知来电",
                "description": "手机忽然震动，直播间弹幕同时开始刷屏。",
                "duration": 4.0,
                "camera_type": "特写",
                "atmosphere_tags": "悬疑,压迫",
                "frame_rate": 24,
                "status": "pending",
                "video_status": "idle",
                "video_result_text": "",
                "generate_scene_image": False,
                "queue_video_task": False,
            },
        ],
    },
]


def seed_agents(db: Session) -> dict[str, Agent]:
    existing_names = {item.name for item in db.scalars(select(Agent)).all()}
    missing_agents = [Agent(**item) for item in AGENTS if item["name"] not in existing_names]
    if missing_agents:
        db.add_all(missing_agents)
        db.commit()
    return {item.name: item for item in db.scalars(select(Agent)).all()}


def seed_settings(db: Session) -> None:
    for key, value in SETTINGS.items():
        if db.get(SystemConfig, key) is None:
            db.add(SystemConfig(key=key, value=value))
    db.commit()


def create_story_with_related(db: Session, agent_map: dict[str, Agent], payload: dict) -> None:
    story_meta = payload["story"]
    agent = agent_map.get(story_meta["agent_name"])

    story = Story(
        name=story_meta["name"],
        description=story_meta["description"],
        resolution=story_meta["resolution"],
        notes=story_meta["notes"],
        output_path=story_meta["output_path"],
        style_tags=story_meta["style_tags"],
        status=story_meta["status"],
        story_script=story_meta["story_script"],
        agent_id=agent.id if agent else None,
    )
    db.add(story)
    db.flush()
    generate_story_cover(story)

    character_map: dict[str, Character] = {}
    scene_map: dict[str, Scene] = {}
    prop_map: dict[str, Prop] = {}

    for item in payload["characters"]:
        character = Character(
            story_id=story.id,
            name=item["name"],
            gender=item["gender"],
            personality=item["personality"],
            appearance=item["appearance"],
            clothing=item["clothing"],
            style_keywords=item["style_keywords"],
            storyboard_refs=item["storyboard_refs"],
        )
        db.add(character)
        db.flush()
        if item["generate_image"]:
            generate_character_image(db, character)
        character_map[character.name] = character

    for item in payload["scenes"]:
        scene = Scene(
            story_id=story.id,
            name=item["name"],
            description=item["description"],
            style_keywords=item["style_keywords"],
        )
        db.add(scene)
        db.flush()
        if item["generate_image"]:
            generate_scene_asset(db, scene)
        scene_map[scene.name] = scene

    for item in payload["props"]:
        prop = Prop(
            story_id=story.id,
            name=item["name"],
            description=item["description"],
            style_keywords=item["style_keywords"],
        )
        db.add(prop)
        db.flush()
        if item["generate_image"]:
            generate_prop_asset(db, prop)
        prop_map[prop.name] = prop

    storyboard_rows: list[Storyboard] = []
    for item in payload["storyboards"]:
        board = Storyboard(
            story_id=story.id,
            sequence_number=item["sequence_number"],
            title=item["title"],
            description=item["description"],
            duration=item["duration"],
            camera_type=item["camera_type"],
            atmosphere_tags=item["atmosphere_tags"],
            frame_rate=item["frame_rate"],
            size=story.resolution,
            status=item["status"],
            video_status=item["video_status"],
            video_result_text=item["video_result_text"],
        )
        db.add(board)
        db.flush()
        if item["generate_scene_image"]:
            generate_scene_image(db, board)
        if item["queue_video_task"]:
            create_task_record(
                db,
                story_id=story.id,
                storyboard_id=board.id,
                task_type="video",
                target_name=board.title,
                workflow_type=board.camera_type,
                status="queued" if board.video_status == "queued" else "completed",
            )
        storyboard_rows.append(board)

    session_rows: list[StoryChatSession] = []
    for session_data in payload["sessions"]:
        session_agent = agent_map.get(session_data["agent_name"])
        session = StoryChatSession(
            story_id=story.id,
            title=session_data["title"],
            agent_id=session_agent.id if session_agent else None,
            is_default=session_data["is_default"],
        )
        db.add(session)
        db.flush()
        for role, content in session_data["messages"]:
            add_chat_message(db, session, role, content)
        session_rows.append(session)

    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="story_script", target_name=story.name)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="storyboard", target_name=story.name)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="character_extract", target_name=story.name)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="scene_extract", target_name=story.name)
    create_task_record(db, story_id=story.id, storyboard_id=None, task_type="prop_extract", target_name=story.name)


def ensure_video_assets(db: Session) -> None:
    stories = db.scalars(select(Story).order_by(Story.id.asc())).all()
    for story in stories:
        if not story.storyboards:
            continue
        for storyboard in story.storyboards:
            if storyboard.sub_storyboards:
                continue

            sub_count = 2 if storyboard.sequence_number in (1, 2) else 1
            for sub_seq in range(1, sub_count + 1):
                sub = SubStoryboard(
                    storyboard_id=storyboard.id,
                    sequence_number=sub_seq,
                    description=f"{storyboard.title} 子分镜 {sub_seq}",
                    duration=max(1.5, storyboard.duration / sub_count),
                    inherit_last_frame=sub_seq > 1,
                    status="ready" if sub_seq == 1 else "pending",
                )
                db.add(sub)
                db.flush()

                version_count = 2 if storyboard.sequence_number == 1 and sub_seq == 1 else 1
                for version_number in range(1, version_count + 1):
                    cover = write_svg_placeholder(
                        f"seed_video_cover_{storyboard.id}_{sub.id}_{version_number}.svg",
                        f"视频 {storyboard.sequence_number}-{sub.sequence_number}",
                        f"版本 {version_number}",
                        "#dfe8ff",
                    )
                    video = VideoVersion(
                        sub_storyboard_id=sub.id,
                        version_number=version_number,
                        file_path=f"{storyboard.sequence_number}-{sub.sequence_number}{'' if version_number == 1 else f'-{version_number - 1}'}.mp4",
                        cover_image_path=media_url(cover),
                        duration=sub.duration,
                        is_current=version_number == 1,
                        status="completed" if version_number == 1 else "queued",
                        generation_params="seeded",
                    )
                    db.add(video)
                db.flush()


def seed_data(db: Session) -> None:
    agent_map = seed_agents(db)
    seed_settings(db)

    if db.scalar(select(Story.id).limit(1)) is None:
        for payload in STORY_TEMPLATES:
            create_story_with_related(db, agent_map, payload)
        ensure_video_assets(db)
        db.commit()
        return

    ensure_video_assets(db)
    db.commit()
