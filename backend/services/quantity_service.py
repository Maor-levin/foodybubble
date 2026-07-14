import hashlib
import json
from typing import Any, Dict, Optional

from loguru import logger
from sqlmodel import Session, select

from db.models.recipe_model import Recipe
from services.ai_service import process_recipe_quantities


def compute_content_hash(recipe: Recipe) -> str:
    payload = {
        "title": recipe.title,
        "description": recipe.description,
        "recipe": recipe.recipe,
    }
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def ensure_quantity_map(db: Session, recipe: Recipe) -> Optional[Dict[str, Any]]:
    """
    Process recipe via OpenRouter: add metric measurements to blocks and build quantity_map.
    Updates recipe.recipe in place when AI returns updated blocks.
    """
    content_hash = compute_content_hash(recipe)
    if recipe.quantity_map and recipe.content_hash == content_hash:
        return recipe.quantity_map

    recipe_data = {
        "title": recipe.title,
        "description": recipe.description,
        "recipe": recipe.recipe,
    }

    try:
        result = await process_recipe_quantities(recipe_data)
        updated_blocks = result.get("updated_blocks")
        quantity_map = result.get("quantity_map")

        if updated_blocks:
            recipe.recipe = updated_blocks
            content_hash = compute_content_hash(recipe)

        recipe.quantity_map = quantity_map
        recipe.content_hash = content_hash
        db.add(recipe)
        db.commit()
        db.refresh(recipe)
        return quantity_map
    except Exception as e:
        logger.warning(f"Quantity processing error for recipe {recipe.id}: {e}")
        return None


async def backfill_all_recipes(db: Session, force: bool = True) -> Dict[str, int]:
    """Process all recipes — add metric measurements and quantity_map via OpenRouter."""
    recipes = db.exec(select(Recipe)).all()
    stats = {"total": len(recipes), "processed": 0, "skipped": 0, "failed": 0}

    for recipe in recipes:
        if (
            not force
            and recipe.quantity_map
            and recipe.content_hash == compute_content_hash(recipe)
        ):
            stats["skipped"] += 1
            continue

        try:
            recipe.content_hash = None
            await ensure_quantity_map(db, recipe)
            stats["processed"] += 1
            logger.info(f"Backfilled quantities for recipe {recipe.id}: {recipe.title}")
        except Exception as e:
            stats["failed"] += 1
            logger.error(f"Backfill failed for recipe {recipe.id}: {e}")

    return stats
