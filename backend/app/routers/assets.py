from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..models import AssetImage, Character, Prop, Scene, Story
from ..schemas import AssetLibrary, CharacterCreate, PropCreate, SceneCreate
from ..services import generate_character_image, generate_prop_asset, generate_scene_asset


router = APIRouter(prefix="/api/assets", tags=["assets"])

PUBLIC_STORY_NAME = "公共素材"


def get_or_create_public_story(db: Session) -> Story:
    story = db.scalar(select(Story).where(Story.name == PUBLIC_STORY_NAME))
    if story is not None:
        return story
    story = Story(name=PUBLIC_STORY_NAME, description="公共类别素材", status="asset_library")
    db.add(story)
    db.flush()
    return story


def resolve_story_id(db: Session, story_id: int | None) -> int:
    if not story_id:
        return get_or_create_public_story(db).id
    story = db.get(Story, story_id)
    if story is None:
        raise HTTPException(status_code=404, detail="Story not found")
    return story.id


def image_list(db: Session, asset_type: str, asset_id: int) -> list[dict]:
    return [
        {
            "id": item.id,
            "asset_type": item.asset_type,
            "asset_id": item.asset_id,
            "image_path": item.image_path,
            "is_selected": item.is_selected,
            "created_at": item.created_at,
        }
        for item in db.scalars(
            select(AssetImage)
            .where(AssetImage.asset_type == asset_type, AssetImage.asset_id == asset_id)
            .order_by(AssetImage.created_at.desc(), AssetImage.id.desc())
        ).all()
    ]


def character_read(db: Session, item: Character) -> dict:
    return {
        "id": item.id,
        "story_id": item.story_id,
        "story_name": item.story.name if item.story else "",
        "name": item.name,
        "gender": item.gender,
        "age": item.age,
        "personality": item.personality,
        "appearance": item.appearance,
        "clothing": item.clothing,
        "style_keywords": item.style_keywords,
        "storyboard_refs": item.storyboard_refs,
        "image_path": item.image_path,
        "created_at": item.created_at,
        "images": image_list(db, "character", item.id),
    }


def scene_read(db: Session, item: Scene) -> dict:
    return {
        "id": item.id,
        "story_id": item.story_id,
        "story_name": item.story.name if item.story else "",
        "name": item.name,
        "description": item.description,
        "style_keywords": item.style_keywords,
        "image_path": item.image_path,
        "created_at": item.created_at,
        "images": image_list(db, "scene", item.id),
    }


def prop_read(db: Session, item: Prop) -> dict:
    return {
        "id": item.id,
        "story_id": item.story_id,
        "story_name": item.story.name if item.story else "",
        "name": item.name,
        "description": item.description,
        "style_keywords": item.style_keywords,
        "image_path": item.image_path,
        "created_at": item.created_at,
        "images": image_list(db, "prop", item.id),
    }


@router.get("", response_model=AssetLibrary)
def list_assets(db: Session = Depends(get_db)):
    characters = db.scalars(select(Character).options(selectinload(Character.story)).order_by(Character.created_at.desc())).all()
    scenes = db.scalars(select(Scene).options(selectinload(Scene.story)).order_by(Scene.created_at.desc())).all()
    props = db.scalars(select(Prop).options(selectinload(Prop.story)).order_by(Prop.created_at.desc())).all()
    return {
        "characters": [character_read(db, item) for item in characters],
        "scenes": [scene_read(db, item) for item in scenes],
        "props": [prop_read(db, item) for item in props],
    }


@router.get("/{asset_type}/{asset_id}")
def get_asset(asset_type: str, asset_id: int, db: Session = Depends(get_db)):
    if asset_type == "character":
        item = db.get(Character, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Character not found")
        return character_read(db, item)
    if asset_type == "scene":
        item = db.get(Scene, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Scene not found")
        return scene_read(db, item)
    if asset_type == "prop":
        item = db.get(Prop, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Prop not found")
        return prop_read(db, item)
    raise HTTPException(status_code=400, detail="Unsupported asset type")


def resolve_asset(db: Session, asset_type: str, asset_id: int):
    if asset_type == "character":
        item = db.get(Character, asset_id)
    elif asset_type == "scene":
        item = db.get(Scene, asset_id)
    elif asset_type == "prop":
        item = db.get(Prop, asset_id)
    else:
        raise HTTPException(status_code=400, detail="Unsupported asset type")
    if item is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return item


@router.post("/characters")
def create_character(payload: CharacterCreate, db: Session = Depends(get_db)):
    story_id = resolve_story_id(db, payload.story_id)
    data = payload.model_dump(exclude={"story_id"})
    character = Character(story_id=story_id, **data)
    db.add(character)
    db.get(Story, story_id).updated_at = datetime.utcnow()
    db.commit()
    db.refresh(character)
    return character_read(db, character)


@router.post("/scenes")
def create_scene(payload: SceneCreate, db: Session = Depends(get_db)):
    story_id = resolve_story_id(db, payload.story_id)
    scene = Scene(story_id=story_id, **payload.model_dump(exclude={"story_id"}))
    db.add(scene)
    db.get(Story, story_id).updated_at = datetime.utcnow()
    db.commit()
    db.refresh(scene)
    return scene_read(db, scene)


@router.post("/props")
def create_prop(payload: PropCreate, db: Session = Depends(get_db)):
    story_id = resolve_story_id(db, payload.story_id)
    prop = Prop(story_id=story_id, **payload.model_dump(exclude={"story_id"}))
    db.add(prop)
    db.get(Story, story_id).updated_at = datetime.utcnow()
    db.commit()
    db.refresh(prop)
    return prop_read(db, prop)


@router.put("/{asset_type}/{asset_id}")
def update_asset(asset_type: str, asset_id: int, payload: dict, db: Session = Depends(get_db)):
    item = resolve_asset(db, asset_type, asset_id)
    allowed_fields = {
        "character": {"story_id", "name", "gender", "age", "personality", "appearance", "clothing", "style_keywords", "storyboard_refs"},
        "scene": {"story_id", "name", "description", "style_keywords"},
        "prop": {"story_id", "name", "description", "style_keywords"},
    }[asset_type]
    data = {key: value for key, value in payload.items() if key in allowed_fields}
    if "story_id" in data:
        item.story_id = resolve_story_id(db, data.pop("story_id"))
    for key, value in data.items():
        setattr(item, key, value or "")
    if item.story:
        item.story.updated_at = datetime.utcnow()
    db.commit()
    return get_asset(asset_type, asset_id, db)


@router.post("/{asset_type}/{asset_id}/generate-image")
def generate_asset_image(asset_type: str, asset_id: int, db: Session = Depends(get_db)):
    if asset_type == "character":
        item = db.get(Character, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Character not found")
        generate_character_image(db, item)
    elif asset_type == "scene":
        item = db.get(Scene, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Scene not found")
        generate_scene_asset(db, item)
    elif asset_type == "prop":
        item = db.get(Prop, asset_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Prop not found")
        generate_prop_asset(db, item)
    else:
        raise HTTPException(status_code=400, detail="Unsupported asset type")
    db.commit()
    return get_asset(asset_type, asset_id, db)


@router.post("/{asset_type}/{asset_id}/images/{image_id}/select")
def select_asset_image(asset_type: str, asset_id: int, image_id: int, db: Session = Depends(get_db)):
    image = db.get(AssetImage, image_id)
    if image is None or image.asset_type != asset_type or image.asset_id != asset_id:
        raise HTTPException(status_code=404, detail="Image not found")

    if asset_type == "character":
        item = db.get(Character, asset_id)
    elif asset_type == "scene":
        item = db.get(Scene, asset_id)
    elif asset_type == "prop":
        item = db.get(Prop, asset_id)
    else:
        raise HTTPException(status_code=400, detail="Unsupported asset type")
    if item is None:
        raise HTTPException(status_code=404, detail="Asset not found")

    for sibling in db.scalars(select(AssetImage).where(AssetImage.asset_type == asset_type, AssetImage.asset_id == asset_id)).all():
        sibling.is_selected = sibling.id == image_id
    item.image_path = image.image_path
    if item.story:
        item.story.updated_at = datetime.utcnow()
    db.commit()
    return get_asset(asset_type, asset_id, db)


@router.delete("/{asset_type}/{asset_id}/images/{image_id}")
def delete_asset_image(asset_type: str, asset_id: int, image_id: int, db: Session = Depends(get_db)):
    item = resolve_asset(db, asset_type, asset_id)
    image = db.get(AssetImage, image_id)
    if image is None or image.asset_type != asset_type or image.asset_id != asset_id:
        raise HTTPException(status_code=404, detail="Image not found")

    was_current = item.image_path == image.image_path or image.is_selected
    db.delete(image)
    db.flush()

    remaining = db.scalars(
        select(AssetImage)
        .where(AssetImage.asset_type == asset_type, AssetImage.asset_id == asset_id)
        .order_by(AssetImage.created_at.desc(), AssetImage.id.desc())
    ).all()
    if was_current:
        item.image_path = remaining[0].image_path if remaining else ""
        for index, sibling in enumerate(remaining):
            sibling.is_selected = index == 0
    if item.story:
        item.story.updated_at = datetime.utcnow()
    db.commit()
    return get_asset(asset_type, asset_id, db)
