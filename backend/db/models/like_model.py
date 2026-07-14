from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, DateTime, ForeignKey, UniqueConstraint, func, Text
from sqlmodel import Field, Relationship, SQLModel

if TYPE_CHECKING:
    from .user_model import User
    from .recipe_model import Recipe
    from .recipe_variant_model import RecipeVariant


class RecipeLike(SQLModel, table=True):
    """Public like on an original recipe."""

    __tablename__ = "recipe_like"
    __table_args__ = (
        UniqueConstraint("user_id", "recipe_id", name="uq_recipe_like_user_recipe"),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    )
    recipe_id: int = Field(
        sa_column=Column(ForeignKey("recipe.id", ondelete="CASCADE"), nullable=False)
    )
    created_at: datetime = Field(
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        )
    )


class VariantLike(SQLModel, table=True):
    """Public like on an AI recipe variant."""

    __tablename__ = "variant_like"
    __table_args__ = (
        UniqueConstraint("user_id", "variant_id", name="uq_variant_like_user_variant"),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    )
    variant_id: int = Field(
        sa_column=Column(ForeignKey("recipe_variant.id", ondelete="CASCADE"), nullable=False)
    )
    created_at: datetime = Field(
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        )
    )


class VariantDislike(SQLModel, table=True):
    """Dislike on an AI variant with optional written reason."""

    __tablename__ = "variant_dislike"
    __table_args__ = (
        UniqueConstraint("user_id", "variant_id", name="uq_variant_dislike_user_variant"),
    )

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(
        sa_column=Column(ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    )
    variant_id: int = Field(
        sa_column=Column(ForeignKey("recipe_variant.id", ondelete="CASCADE"), nullable=False)
    )
    reason: Optional[str] = Field(
        default=None,
        sa_column=Column(Text, nullable=True),
    )
    created_at: datetime = Field(
        sa_column=Column(
            DateTime(timezone=True),
            nullable=False,
            server_default=func.now(),
        )
    )
