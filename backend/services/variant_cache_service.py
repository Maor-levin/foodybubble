from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from loguru import logger

from db.models.recipe_model import Recipe
from db.models.recipe_variant_model import RecipeVariant
from db.models.like_model import VariantLike, VariantDislike
from services.ai_service import generate_recipe_variant


def normalize_adjustments(adjustments: List[str]) -> List[str]:
    """
    Normalize adjustments for consistent caching.

    - Lowercase
    - Strip whitespace
    - Sort alphabetically
    """
    cleaned = [a.strip().lower() for a in adjustments if a and a.strip()]
    return sorted(set(cleaned))


def _find_variant(db: Session, recipe_id: int, normalized: List[str]) -> Optional[RecipeVariant]:
    query = (
        select(RecipeVariant)
        .where(RecipeVariant.original_recipe_id == recipe_id)
        .where(RecipeVariant.adjustments_normalized == normalized)
    )
    return db.exec(query).first()


async def get_or_create_variant(
    db: Session,
    recipe: Recipe,
    adjustments: List[str],
) -> RecipeVariant:
    """
    Get a cached variant for a recipe + adjustments, or generate and cache it.
    """
    normalized = normalize_adjustments(adjustments)
    if not normalized:
        raise ValueError("At least one valid adjustment is required")

    variant = _find_variant(db, recipe.id, normalized)
    if variant:
        return variant

    recipe_data = {
        "title": recipe.title,
        "description": recipe.description,
        "recipe": recipe.recipe,
    }

    result = await generate_recipe_variant(
        recipe_data=recipe_data,
        adjustments=normalized,
    )

    variant = RecipeVariant(
        original_recipe_id=recipe.id,
        adjustments_normalized=normalized,
        modified_title=result["modified_title"],
        modified_description=result["modified_description"],
        modified_blocks=result["modified_blocks"],
        changes_made=result.get("changes_made", []),
        quantity_map=result.get("quantity_map"),
    )

    try:
        db.add(variant)
        db.commit()
        db.refresh(variant)
        return variant
    except IntegrityError:
        # Concurrent request already created this variant
        db.rollback()
        logger.info(
            f"Race on variant create for recipe {recipe.id}; re-fetching cache",
            adjustments=normalized,
        )
        existing = _find_variant(db, recipe.id, normalized)
        if existing:
            return existing
        raise


async def regenerate_variant(
    db: Session,
    variant: RecipeVariant,
    recipe: Recipe,
    feedback_reasons: Optional[List[str]] = None,
) -> RecipeVariant:
    """
    Replace a variant's content in place using AI feedback, reset likes/dislikes.
    """
    recipe_data = {
        "title": recipe.title,
        "description": recipe.description,
        "recipe": recipe.recipe,
    }

    result = await generate_recipe_variant(
        recipe_data=recipe_data,
        adjustments=variant.adjustments_normalized,
        feedback_reasons=feedback_reasons or [],
    )

    # Clear engagement on the old version
    for like in db.exec(select(VariantLike).where(VariantLike.variant_id == variant.id)).all():
        db.delete(like)
    for dislike in db.exec(select(VariantDislike).where(VariantDislike.variant_id == variant.id)).all():
        db.delete(dislike)

    variant.modified_title = result["modified_title"]
    variant.modified_description = result["modified_description"]
    variant.modified_blocks = result["modified_blocks"]
    variant.changes_made = result.get("changes_made", [])
    variant.quantity_map = result.get("quantity_map")

    db.add(variant)
    db.commit()
    db.refresh(variant)
    return variant


def should_regenerate(likes_count: int, dislikes_count: int) -> bool:
    """Auto-replace when enough dislikes and a poor ratio."""
    total = likes_count + dislikes_count
    if dislikes_count < 3 or total == 0:
        return False
    return (dislikes_count / total) >= 0.4
