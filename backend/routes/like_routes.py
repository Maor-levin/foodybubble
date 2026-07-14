from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlmodel import Session, select, func

from auth.auth_utils import get_current_user, get_optional_user
from db.connection import get_session
from db.models.user_model import User
from db.models.recipe_model import Recipe
from db.models.recipe_variant_model import RecipeVariant
from db.models.like_model import RecipeLike, VariantLike, VariantDislike
from services.variant_cache_service import regenerate_variant, should_regenerate
from loguru import logger

router = APIRouter(tags=["likes"])


class DislikeRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class LikeStatusOut(BaseModel):
    likes_count: int
    liked_by_me: bool = False
    dislikes_count: int = 0
    disliked_by_me: bool = False
    regenerated: bool = False
    variant: Optional[dict] = None


def _recipe_like_count(db: Session, recipe_id: int) -> int:
    result = db.exec(
        select(func.count(RecipeLike.id)).where(RecipeLike.recipe_id == recipe_id)
    ).one()
    return int(result or 0)


def _variant_like_count(db: Session, variant_id: int) -> int:
    result = db.exec(
        select(func.count(VariantLike.id)).where(VariantLike.variant_id == variant_id)
    ).one()
    return int(result or 0)


def _variant_dislike_count(db: Session, variant_id: int) -> int:
    result = db.exec(
        select(func.count(VariantDislike.id)).where(VariantDislike.variant_id == variant_id)
    ).one()
    return int(result or 0)


def _user_liked_recipe(db: Session, user_id: Optional[int], recipe_id: int) -> bool:
    if not user_id:
        return False
    return (
        db.exec(
            select(RecipeLike).where(
                RecipeLike.user_id == user_id,
                RecipeLike.recipe_id == recipe_id,
            )
        ).first()
        is not None
    )


def _user_liked_variant(db: Session, user_id: Optional[int], variant_id: int) -> bool:
    if not user_id:
        return False
    return (
        db.exec(
            select(VariantLike).where(
                VariantLike.user_id == user_id,
                VariantLike.variant_id == variant_id,
            )
        ).first()
        is not None
    )


def _user_disliked_variant(db: Session, user_id: Optional[int], variant_id: int) -> bool:
    if not user_id:
        return False
    return (
        db.exec(
            select(VariantDislike).where(
                VariantDislike.user_id == user_id,
                VariantDislike.variant_id == variant_id,
            )
        ).first()
        is not None
    )


def variant_to_dict(variant: RecipeVariant, db: Session, user: Optional[User] = None) -> dict:
    user_id = user.id if user else None
    return {
        "id": variant.id,
        "original_recipe_id": variant.original_recipe_id,
        "adjustments": variant.adjustments_normalized,
        "adjustments_normalized": variant.adjustments_normalized,
        "modified_title": variant.modified_title,
        "modified_description": variant.modified_description,
        "modified_blocks": variant.modified_blocks,
        "changes_made": variant.changes_made,
        "quantity_map": variant.quantity_map,
        "likes_count": _variant_like_count(db, variant.id),
        "dislikes_count": _variant_dislike_count(db, variant.id),
        "liked_by_me": _user_liked_variant(db, user_id, variant.id),
        "disliked_by_me": _user_disliked_variant(db, user_id, variant.id),
    }


@router.get("/recipes/{recipe_id}/likes", response_model=LikeStatusOut)
def get_recipe_likes(
    recipe_id: int,
    db: Session = Depends(get_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    user_id = current_user.id if current_user else None
    return LikeStatusOut(
        likes_count=_recipe_like_count(db, recipe_id),
        liked_by_me=_user_liked_recipe(db, user_id, recipe_id),
    )


@router.post("/recipes/{recipe_id}/likes", response_model=LikeStatusOut, status_code=status.HTTP_201_CREATED)
def like_recipe(
    recipe_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    existing = db.exec(
        select(RecipeLike).where(
            RecipeLike.user_id == current_user.id,
            RecipeLike.recipe_id == recipe_id,
        )
    ).first()
    if not existing:
        db.add(RecipeLike(user_id=current_user.id, recipe_id=recipe_id))
        db.commit()

    return LikeStatusOut(
        likes_count=_recipe_like_count(db, recipe_id),
        liked_by_me=True,
    )


@router.delete("/recipes/{recipe_id}/likes", response_model=LikeStatusOut)
def unlike_recipe(
    recipe_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    existing = db.exec(
        select(RecipeLike).where(
            RecipeLike.user_id == current_user.id,
            RecipeLike.recipe_id == recipe_id,
        )
    ).first()
    if existing:
        db.delete(existing)
        db.commit()

    return LikeStatusOut(
        likes_count=_recipe_like_count(db, recipe_id),
        liked_by_me=False,
    )


@router.get("/variants/{variant_id}/likes", response_model=LikeStatusOut)
def get_variant_likes(
    variant_id: int,
    db: Session = Depends(get_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    variant = db.get(RecipeVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")
    user_id = current_user.id if current_user else None
    return LikeStatusOut(
        likes_count=_variant_like_count(db, variant_id),
        liked_by_me=_user_liked_variant(db, user_id, variant_id),
        dislikes_count=_variant_dislike_count(db, variant_id),
        disliked_by_me=_user_disliked_variant(db, user_id, variant_id),
    )


@router.post("/variants/{variant_id}/likes", response_model=LikeStatusOut, status_code=status.HTTP_201_CREATED)
def like_variant(
    variant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    variant = db.get(RecipeVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    # Mutual exclusion: remove dislike if present
    dislike = db.exec(
        select(VariantDislike).where(
            VariantDislike.user_id == current_user.id,
            VariantDislike.variant_id == variant_id,
        )
    ).first()
    if dislike:
        db.delete(dislike)

    existing = db.exec(
        select(VariantLike).where(
            VariantLike.user_id == current_user.id,
            VariantLike.variant_id == variant_id,
        )
    ).first()
    if not existing:
        db.add(VariantLike(user_id=current_user.id, variant_id=variant_id))

    db.commit()

    return LikeStatusOut(
        likes_count=_variant_like_count(db, variant_id),
        liked_by_me=True,
        dislikes_count=_variant_dislike_count(db, variant_id),
        disliked_by_me=False,
    )


@router.delete("/variants/{variant_id}/likes", response_model=LikeStatusOut)
def unlike_variant(
    variant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    existing = db.exec(
        select(VariantLike).where(
            VariantLike.user_id == current_user.id,
            VariantLike.variant_id == variant_id,
        )
    ).first()
    if existing:
        db.delete(existing)
        db.commit()

    return LikeStatusOut(
        likes_count=_variant_like_count(db, variant_id),
        liked_by_me=False,
        dislikes_count=_variant_dislike_count(db, variant_id),
        disliked_by_me=_user_disliked_variant(db, current_user.id, variant_id),
    )


@router.post("/variants/{variant_id}/dislikes", response_model=LikeStatusOut, status_code=status.HTTP_201_CREATED)
async def dislike_variant(
    variant_id: int,
    body: DislikeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    variant = db.get(RecipeVariant, variant_id)
    if not variant:
        raise HTTPException(status_code=404, detail="Variant not found")

    # Mutual exclusion: remove like if present
    like = db.exec(
        select(VariantLike).where(
            VariantLike.user_id == current_user.id,
            VariantLike.variant_id == variant_id,
        )
    ).first()
    if like:
        db.delete(like)

    existing = db.exec(
        select(VariantDislike).where(
            VariantDislike.user_id == current_user.id,
            VariantDislike.variant_id == variant_id,
        )
    ).first()
    if existing:
        existing.reason = body.reason.strip()
        db.add(existing)
    else:
        db.add(
            VariantDislike(
                user_id=current_user.id,
                variant_id=variant_id,
                reason=body.reason.strip(),
            )
        )
    db.commit()

    likes_count = _variant_like_count(db, variant_id)
    dislikes_count = _variant_dislike_count(db, variant_id)
    regenerated = False
    variant_payload = None

    if should_regenerate(likes_count, dislikes_count):
        recipe = db.get(Recipe, variant.original_recipe_id)
        if recipe:
            reasons = [
                d.reason
                for d in db.exec(
                    select(VariantDislike).where(VariantDislike.variant_id == variant_id)
                ).all()
                if d.reason
            ]
            logger.info(
                f"Auto-regenerating variant {variant_id} due to dislike ratio",
                likes=likes_count,
                dislikes=dislikes_count,
            )
            variant = await regenerate_variant(db, variant, recipe, feedback_reasons=reasons)
            regenerated = True
            variant_payload = variant_to_dict(variant, db, current_user)
            likes_count = 0
            dislikes_count = 0

    return LikeStatusOut(
        likes_count=likes_count,
        liked_by_me=False,
        dislikes_count=dislikes_count,
        disliked_by_me=not regenerated,
        regenerated=regenerated,
        variant=variant_payload,
    )


@router.delete("/variants/{variant_id}/dislikes", response_model=LikeStatusOut)
def undislike_variant(
    variant_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    existing = db.exec(
        select(VariantDislike).where(
            VariantDislike.user_id == current_user.id,
            VariantDislike.variant_id == variant_id,
        )
    ).first()
    if existing:
        db.delete(existing)
        db.commit()

    return LikeStatusOut(
        likes_count=_variant_like_count(db, variant_id),
        liked_by_me=_user_liked_variant(db, current_user.id, variant_id),
        dislikes_count=_variant_dislike_count(db, variant_id),
        disliked_by_me=False,
    )
