from datetime import datetime
from urllib import error, request
from urllib.parse import urljoin

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import SystemConfig
from ..schemas import SettingItem


router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("", response_model=list[SettingItem])
def list_settings(db: Session = Depends(get_db)):
    return db.scalars(select(SystemConfig).order_by(SystemConfig.key.asc())).all()


@router.put("", response_model=list[SettingItem])
def update_settings(payload: list[SettingItem], db: Session = Depends(get_db)):
    for item in payload:
        config = db.get(SystemConfig, item.key)
        if config is None:
            config = SystemConfig(key=item.key, value=item.value)
            db.add(config)
        else:
            config.value = item.value
            config.updated_at = datetime.utcnow()
    db.commit()
    return db.scalars(select(SystemConfig).order_by(SystemConfig.key.asc())).all()


@router.post("/test-llm")
def test_llm_connection(payload: list[SettingItem]):
    settings = {item.key: item.value for item in payload}
    base_url = (settings.get("llm_base_url") or "").strip()
    api_key = (settings.get("llm_api_key") or "").strip()
    timeout_value = settings.get("llm_timeout") or "10"

    if not base_url:
        return {"ok": False, "message": "请先填写大模型服务地址"}

    try:
        timeout = max(1, min(int(timeout_value), 60))
    except ValueError:
        timeout = 10

    models_url = urljoin(f"{base_url.rstrip('/')}/", "models")
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    req = request.Request(models_url, headers=headers, method="GET")
    try:
        with request.urlopen(req, timeout=timeout) as response:
            if 200 <= response.status < 300:
                return {"ok": True, "message": "大模型服务连接成功"}
            return {"ok": False, "message": f"连接失败，状态码 {response.status}"}
    except error.HTTPError as exc:
        return {"ok": False, "message": f"连接失败，状态码 {exc.code}"}
    except Exception as exc:
        return {"ok": False, "message": f"连接失败：{exc}"}
