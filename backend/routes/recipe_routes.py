from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, field_validator
from sqlmodel import Session, or_, select, func
from loguru import logger

from auth.auth_utils import get_current_user, get_optional_user, verify_password
from core.adjustments import validate_adjustments
from core.rate_limit import ai_variant_limiter
from db.connection import get_session
from db.models.recipe_model import Recipe, RecipeCreate, RecipeOut, RecipeUpdate, RecipeAuthor
from db.models.user_model import PasswordConfirmation, User
from services.variant_cache_service import get_or_create_variant
from services.quantity_service import ensure_quantity_map, compute_content_hash
from routes.like_routes import variant_to_dict, _recipe_like_count, _user_liked_recipe


class VariantRequest(BaseModel):
    adjustments: List[str]

    @field_validator("adjustments")
    @classmethod
    def validate_adjustments_field(cls, v: List[str]) -> List[str]:
        return validate_adjustments(v)


class RecipeListOut(BaseModel):
    items: List[RecipeOut]
    total: int
    limit: int
    offset: int


router = APIRouter(prefix="/recipes", tags=["recipes"])


def _to_recipe_out(recipe: Recipe, db: Session, user: Optional[User] = None) -> RecipeOut:
    user_id = user.id if user else None
    author = None
    if recipe.author:
        author = RecipeAuthor(user_name=recipe.author.user_name)
    elif recipe.author_id:
        author_user = db.get(User, recipe.author_id)
        if author_user:
            author = RecipeAuthor(user_name=author_user.user_name)

    return RecipeOut(
        id=recipe.id,
        author_id=recipe.author_id,
        title=recipe.title,
        description=recipe.description,
        thumbnail_image_url=recipe.thumbnail_image_url,
        recipe=recipe.recipe,
        quantity_map=recipe.quantity_map,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
        author=author,
        likes_count=_recipe_like_count(db, recipe.id),
        liked_by_me=_user_liked_recipe(db, user_id, recipe.id),
    )


@router.get("/", response_model=RecipeListOut)
def get_recipes(
    q: str = "",
    limit: int = Query(default=24, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    """
    Get recipes with optional search and pagination.
    """
    if not q or not q.strip():
        base = select(Recipe)
        count_query = select(func.count(Recipe.id))
    else:
        search_term = f"%{q.lower()}%"
        filters = or_(
            Recipe.title.ilike(search_term),
            Recipe.description.ilike(search_term),
            User.user_name.ilike(search_term),
        )
        base = (
            select(Recipe)
            .join(User, Recipe.author_id == User.id)
            .where(filters)
        )
        count_query = (
            select(func.count(Recipe.id))
            .join(User, Recipe.author_id == User.id)
            .where(filters)
        )

    total = int(db.exec(count_query).one() or 0)
    recipes = db.exec(base.order_by(Recipe.created_at.desc()).offset(offset).limit(limit)).all()

    for recipe in recipes:
        db.refresh(recipe, ["author"])

    return RecipeListOut(
        items=[_to_recipe_out(r, db, current_user) for r in recipes],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/", response_model=RecipeOut, status_code=status.HTTP_201_CREATED)
async def create_new_recipe(
    recipe: RecipeCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    new_recipe = Recipe(**recipe.model_dump(), author_id=current_user.id)
    new_recipe.content_hash = compute_content_hash(new_recipe)
    db.add(new_recipe)
    db.commit()
    db.refresh(new_recipe)

    try:
        await ensure_quantity_map(db, new_recipe)
    except Exception as e:
        logger.warning(f"Quantity map extraction failed on create: {e}")

    db.refresh(new_recipe, ["author"])
    return _to_recipe_out(new_recipe, db, current_user)


@router.get("/{recipe_id}", response_model=RecipeOut)
async def get_recipe_by_id(
    recipe_id: int,
    db: Session = Depends(get_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        logger.debug(f"Recipe {recipe_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")

    if not recipe.quantity_map:
        try:
            recipe.content_hash = None
            await ensure_quantity_map(db, recipe)
        except Exception as e:
            logger.warning(f"Lazy quantity processing failed for recipe {recipe_id}: {e}")

    db.refresh(recipe, ["author"])
    return _to_recipe_out(recipe, db, current_user)


@router.get("/by-user/{user_id}", response_model=List[RecipeOut])
def get_recipes_by_user(
    user_id: int,
    db: Session = Depends(get_session),
    current_user: Optional[User] = Depends(get_optional_user),
):
    user = db.get(User, user_id)
    if not user:
        logger.debug(f"User {user_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    query = select(Recipe).where(Recipe.author_id == user_id)
    recipes = db.exec(query).all()
    for recipe in recipes:
        db.refresh(recipe, ["author"])
    return [_to_recipe_out(r, db, current_user) for r in recipes]


@router.put("/{recipe_id}", response_model=RecipeOut)
async def update_recipe(
    recipe_id: int,
    recipe_update: RecipeUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        logger.debug(f"Recipe {recipe_id} not found for update")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")

    if recipe.author_id != current_user.id:
        logger.warning(
            f"User {current_user.id} attempted to edit recipe {recipe_id} owned by {recipe.author_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own recipes",
        )

    update_data = recipe_update.model_dump(exclude_unset=True)
    content_changed = any(k in update_data for k in ("title", "description", "recipe"))
    for field, value in update_data.items():
        setattr(recipe, field, value)

    db.add(recipe)
    db.commit()
    db.refresh(recipe)

    if content_changed:
        try:
            # Force re-extract by clearing hash match
            recipe.content_hash = None
            await ensure_quantity_map(db, recipe)
        except Exception as e:
            logger.warning(f"Quantity map extraction failed on update: {e}")

    db.refresh(recipe, ["author"])
    return _to_recipe_out(recipe, db, current_user)


@router.delete("/{recipe_id}")
def delete_recipe(
    recipe_id: int,
    password_data: PasswordConfirmation,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        logger.debug(f"Recipe {recipe_id} not found for deletion")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipe not found")

    if recipe.author_id != current_user.id:
        logger.warning(
            f"User {current_user.id} attempted to delete recipe {recipe_id} owned by {recipe.author_id}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own recipes",
        )

    if not verify_password(password_data.password, current_user.hashed_password):
        logger.warning(f"User {current_user.id} provided incorrect password for recipe deletion")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password",
        )

    db.delete(recipe)
    db.commit()
    return {"detail": "Recipe deleted"}


@router.post("/{recipe_id}/variants")
async def generate_variant(
    recipe_id: int,
    variant_request: VariantRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_session),
):
    """
    Generate or retrieve a cached AI-powered recipe variant.
    Requires authentication to limit AI cost abuse.
    """
    ai_variant_limiter.check(f"user:{current_user.id}")

    recipe = db.get(Recipe, recipe_id)
    if not recipe:
        logger.debug(f"Recipe {recipe_id} not found for variant generation")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recipe not found",
        )

    try:
        variant = await get_or_create_variant(
            db=db,
            recipe=recipe,
            adjustments=variant_request.adjustments,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))
    except Exception as e:
        logger.exception(f"Variant generation failed for recipe {recipe_id}")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI generation failed: {str(e)}",
        )

    logger.info(
        f"Variant generated for recipe {recipe_id}",
        adjustments=variant_request.adjustments,
        user_id=current_user.id,
    )

    return variant_to_dict(variant, db, current_user)
