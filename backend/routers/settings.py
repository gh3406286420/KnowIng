from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import UserSettings
from schemas import SettingsUpdate, SettingsOut

router = APIRouter(prefix="/api/settings", tags=["settings"])

DEFAULTS = {
    "api_key": "",
    "model_name": "gpt-3.5-turbo",
    "api_url": "https://api.openai.com/v1",
    "web_search_enabled": "false",
}


@router.get("", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    result = {}
    for key, default in DEFAULTS.items():
        s = db.query(UserSettings).filter(UserSettings.key == key).first()
        result[key] = s.value if s else default
    return SettingsOut(
        api_key=result["api_key"],
        model_name=result["model_name"],
        api_url=result["api_url"],
        web_search_enabled=result["web_search_enabled"] == "true",
    )


@router.put("", response_model=SettingsOut)
def update_settings(data: SettingsUpdate, db: Session = Depends(get_db)):
    updates = {}
    if data.api_key is not None:
        updates["api_key"] = data.api_key
    if data.model_name is not None:
        updates["model_name"] = data.model_name
    if data.api_url is not None:
        updates["api_url"] = data.api_url
    if data.web_search_enabled is not None:
        updates["web_search_enabled"] = "true" if data.web_search_enabled else "false"

    for key, value in updates.items():
        s = db.query(UserSettings).filter(UserSettings.key == key).first()
        if s:
            s.value = value
        else:
            db.add(UserSettings(key=key, value=value))
    db.commit()

    result = {}
    for key, default in DEFAULTS.items():
        s = db.query(UserSettings).filter(UserSettings.key == key).first()
        result[key] = s.value if s else default
    return SettingsOut(
        api_key=result["api_key"],
        model_name=result["model_name"],
        api_url=result["api_url"],
        web_search_enabled=result["web_search_enabled"] == "true",
    )