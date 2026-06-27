"""聊天服务：会话消息管理 & 助手回复（LLM + fallback）"""
from datetime import datetime

from sqlalchemy.orm import Session

from ..models import Agent, Story, StoryChatMessage, StoryChatSession
from .llm import call_llm, llm_settings


def add_chat_message(db: Session, session: StoryChatSession, role: str, content: str) -> StoryChatMessage:
    """向会话添加一条消息"""
    message = StoryChatMessage(session_id=session.id, role=role, content=content)
    db.add(message)
    db.flush()
    session.updated_at = datetime.utcnow()
    return message


def make_assistant_reply(db: Session, story: Story, prompt: str, agent: Agent | None = None) -> str:
    """生成助手回复：优先调用 LLM，失败则使用规则 fallback"""
    llm_reply = call_llm(db, story, prompt, agent)
    if llm_reply:
        return llm_reply

    # 检查是否是 LLM 配置好了但调用失败（而非未配置）
    settings = llm_settings(db)
    if (settings.get("llm_base_url") or "").strip() and (settings.get("llm_model") or "").strip():
        return '大模型已配置，但本次调用失败。请在系统设置中使用“测试大模型”检查地址、模型名和密钥是否可用。'

    # 规则 fallback — 保证演示流程不中断
    agent_name = agent.name if agent else "默认漫剧导演智能体"
    context = f"【{agent_name}】"
    if "分镜" in prompt:
        return f"{context}已结合《{story.name}》当前脚本，建议将冲突集中在第二幕，并把镜头切换控制在 6-8 秒内。"
    if "角色" in prompt:
        return f"{context}建议补足角色的行为动机、服装细节和出场分镜，这样更利于后续角色图生成。"
    return f"{context}基于《{story.name}》当前设定，建议强化开场悬念、第二幕冲突升级和结尾反转，以提升短剧节奏。"
