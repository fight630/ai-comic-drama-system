"""LLM 调用层：OpenAI 兼容接口的非流式/流式请求 + JSON 提取"""
import json
from urllib import error, request
from urllib.parse import urljoin

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Agent, Story, SystemConfig


def llm_settings(db: Session) -> dict[str, str]:
    """从 system_config 表读取所有 LLM 相关配置"""
    return {item.key: item.value for item in db.scalars(select(SystemConfig)).all()}


def _build_llm_payload(story: Story, prompt: str, agent: Agent | None, stream: bool = False) -> dict:
    """构造 OpenAI 兼容的请求体"""
    system_prompt = (
        agent.system_prompt
        if agent
        else "你是专业漫剧编剧、导演和分镜顾问，请基于用户问题给出可执行建议。"
    )
    if agent and agent.split_prompt:
        system_prompt = f"{system_prompt}\n\n执行要求：{agent.split_prompt}"

    user_content = (
        f"故事名称：{story.name}\n"
        f"故事简介：{story.description}\n"
        f"故事脚本：\n{story.story_script or '暂无脚本'}\n\n"
        f"用户问题：\n{prompt}"
    )
    return {
        "model": "",  # 由调用方填充
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.7,
        **({"stream": True} if stream else {}),
    }


def _get_llm_config(db: Session) -> tuple[str, str, str, int]:
    """读取 LLM 配置：base_url, model, api_key, timeout"""
    settings = llm_settings(db)
    base_url = (settings.get("llm_base_url") or "").strip()
    model = (settings.get("llm_model") or "").strip()
    api_key = (settings.get("llm_api_key") or "").strip()
    timeout_value = settings.get("llm_timeout") or "30"
    try:
        timeout = max(1, min(int(timeout_value), 120))
    except ValueError:
        timeout = 30
    return base_url, model, api_key, timeout


def call_llm(db: Session, story: Story, prompt: str, agent: Agent | None = None) -> str | None:
    """非流式 LLM 调用，失败返回 None"""
    base_url, model, api_key, timeout = _get_llm_config(db)
    if not base_url or not model:
        return None

    payload = _build_llm_payload(story, prompt, agent)
    payload["model"] = model

    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = urljoin(f"{base_url.rstrip('/')}/", "chat/completions")
    req = request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with request.urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"].strip()
    except (error.HTTPError, error.URLError, KeyError, IndexError, json.JSONDecodeError, TimeoutError):
        return None


def stream_assistant_reply(db: Session, story: Story, prompt: str, agent: Agent | None = None):
    """流式 LLM 调用，逐 token yield；网络异常时静默终止"""
    base_url, model, api_key, timeout = _get_llm_config(db)
    if not base_url or not model:
        return

    payload = _build_llm_payload(story, prompt, agent, stream=True)
    payload["model"] = model

    headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = urljoin(f"{base_url.rstrip('/')}/", "chat/completions")
    req = request.Request(url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST")
    try:
        with request.urlopen(req, timeout=timeout) as response:
            for raw_line in response:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line or not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue
                content = chunk.get("choices", [{}])[0].get("delta", {}).get("content") or ""
                if content:
                    yield content
    except (error.HTTPError, error.URLError, TimeoutError):
        return


def extract_json_payload(text: str | None):
    """从 LLM 输出中提取 JSON，三层防御：直接解析 → 去 Markdown 包裹 → 找子串"""
    if not text:
        return None
    value = text.strip()

    # 第 1 层：直接解析
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        pass

    # 第 2 层：去掉 Markdown 代码块
    if value.startswith("```"):
        value = value.strip("`").strip()
        if value.lower().startswith("json"):
            value = value[4:].strip()
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        pass

    # 第 3 层：查找 JSON 起止符截取子串
    start = min([index for index in [value.find("["), value.find("{")] if index >= 0], default=-1)
    end = max(value.rfind("]"), value.rfind("}"))
    if start >= 0 and end > start:
        try:
            return json.loads(value[start : end + 1])
        except json.JSONDecodeError:
            return None
    return None
