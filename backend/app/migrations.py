from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine


def ensure_story_cover_column(engine: Engine) -> None:
    inspector = inspect(engine)
    if "story" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("story")}
    if "cover_image_path" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE story ADD COLUMN cover_image_path VARCHAR(500) NOT NULL DEFAULT ''"))


def ensure_story_frame_rate_column(engine: Engine) -> None:
    inspector = inspect(engine)
    if "story" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("story")}
    if "frame_rate" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE story ADD COLUMN frame_rate INTEGER NOT NULL DEFAULT 24"))


def ensure_asset_image_table(engine: Engine) -> None:
    inspector = inspect(engine)
    if "asset_image" in inspector.get_table_names():
        return

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE asset_image (
                    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                    asset_type VARCHAR(30) NOT NULL,
                    asset_id INTEGER NOT NULL,
                    image_path VARCHAR(500) NOT NULL DEFAULT '',
                    is_selected BOOLEAN NOT NULL DEFAULT 0,
                    created_at DATETIME
                )
                """
            )
        )


def ensure_character_age_column(engine: Engine) -> None:
    inspector = inspect(engine)
    if "character" not in inspector.get_table_names():
        return

    columns = {column["name"] for column in inspector.get_columns("character")}
    if "age" in columns:
        return

    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE character ADD COLUMN age VARCHAR(50) NOT NULL DEFAULT ''"))
