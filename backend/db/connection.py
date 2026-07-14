from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine
from core.config import settings
from loguru import logger

from db.models import (
    User,
    Recipe,
    Comment,
    Note,
    Favorite,
    RecipeVariant,
    RecipeLike,
    VariantLike,
    VariantDislike,
)

engine = create_engine(settings.DATABASE_URL, echo=settings.DEBUG)


def _run_column_migrations():
    """
    Lightweight migrations for existing databases.
    create_all only creates missing tables, not new columns.
    """
    statements = [
        "ALTER TABLE recipe ADD COLUMN IF NOT EXISTS quantity_map JSONB",
        "ALTER TABLE recipe ADD COLUMN IF NOT EXISTS content_hash VARCHAR(64)",
        "ALTER TABLE recipe_variant ADD COLUMN IF NOT EXISTS quantity_map JSONB",
    ]
    with engine.begin() as conn:
        for stmt in statements:
            try:
                conn.execute(text(stmt))
            except Exception as e:
                logger.warning(f"Migration skipped/failed: {stmt} ({e})")


def create_db_and_tables():
    """Create all database tables and apply lightweight column migrations."""
    SQLModel.metadata.create_all(engine)
    _run_column_migrations()
    logger.info("Database schema ready")


def get_session():
    with Session(engine) as session:
        yield session
