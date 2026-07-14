"""Canonical AI adjustment catalog (source of truth for allowlist + prompts)."""

from typing import Dict, List

ADJUSTMENT_CATEGORIES: List[Dict] = [
    {
        "id": "diet",
        "label": "Diet & lifestyle",
        "options": [
            {"value": "vegan", "label": "Vegan", "instruction": "Make fully vegan: no animal products including meat, dairy, eggs, honey."},
            {"value": "vegetarian", "label": "Vegetarian", "instruction": "Make vegetarian: no meat or fish; dairy and eggs allowed."},
            {"value": "pescatarian", "label": "Pescatarian", "instruction": "Make pescatarian: fish/seafood ok, no other meat."},
            {"value": "kosher", "label": "Kosher", "instruction": "Adapt for kosher: no pork/shellfish, no mixing meat and dairy, use kosher-friendly ingredients."},
            {"value": "halal", "label": "Halal", "instruction": "Adapt for halal: no pork or alcohol; use halal-friendly ingredients."},
            {"value": "gluten-free", "label": "Gluten-Free", "instruction": "Make gluten-free using specific gluten-free flours/products."},
            {"value": "dairy-free", "label": "Dairy-Free", "instruction": "Remove all dairy; use plant milks and dairy-free margarine/cheese."},
            {"value": "nut-free", "label": "Nut-Free", "instruction": "Remove all tree nuts and peanuts; use seeds or other safe alternatives."},
            {"value": "egg-free", "label": "Egg-Free", "instruction": "Replace eggs with aquafaba, flax eggs, or commercial egg replacers."},
            {"value": "soy-free", "label": "Soy-Free", "instruction": "Remove soy products (tofu, soy sauce, soy milk); use alternatives."},
            {"value": "low-fodmap", "label": "Low-FODMAP", "instruction": "Adapt for low-FODMAP diet; avoid high-FODMAP ingredients."},
        ],
    },
    {
        "id": "nutrition",
        "label": "Nutrition goals",
        "options": [
            {"value": "low-calorie", "label": "Low-Calorie", "instruction": "Reduce calories: leaner proteins, less oil/sugar, lighter cooking methods."},
            {"value": "low-fat", "label": "Low-Fat", "instruction": "Reduce fat content significantly while keeping flavor."},
            {"value": "low-carb", "label": "Low-Carb", "instruction": "Reduce carbohydrates; prefer low-carb flours and sides."},
            {"value": "high-protein", "label": "High-Protein", "instruction": "Increase protein content with practical additions."},
            {"value": "keto", "label": "Keto", "instruction": "Make keto-friendly: very low carb, higher fat, no sugar/grains."},
            {"value": "paleo", "label": "Paleo", "instruction": "Make paleo: no grains, legumes, dairy, or refined sugar."},
            {"value": "sugar-free", "label": "Sugar-Free", "instruction": "Remove added sugar; use stevia, erythritol, or xylitol with conversion ratios."},
            {"value": "low-sodium", "label": "Low-Sodium", "instruction": "Reduce salt and high-sodium ingredients; use herbs and spices."},
        ],
    },
    {
        "id": "method",
        "label": "Cooking method",
        "options": [
            {"value": "oven", "label": "Oven / Bake", "instruction": "Adapt to oven/baking: include temperatures (°C) and times."},
            {"value": "stovetop", "label": "Stovetop", "instruction": "Adapt fully to stovetop cooking with pans and heat levels."},
            {"value": "air-fryer", "label": "Air Fryer", "instruction": "Adapt for air fryer: temperatures, times, batch sizes, light oil spray."},
            {"value": "grill", "label": "Grill / BBQ", "instruction": "Adapt for grill/BBQ: direct/indirect heat, times, and safety notes."},
            {"value": "slow-cooker", "label": "Slow Cooker", "instruction": "Adapt for slow cooker: low/high settings and cook times."},
            {"value": "pressure-cooker", "label": "Instant Pot", "instruction": "Adapt for Instant Pot/pressure cooker: pressure level, times, release method."},
            {"value": "no-cook", "label": "No-Cook", "instruction": "Transform into a no-cook recipe where practical."},
            {"value": "one-pan", "label": "One-Pan", "instruction": "Adapt to one-pan or one-pot preparation."},
            {"value": "microwave", "label": "Microwave", "instruction": "Adapt for microwave cooking with power levels and times."},
        ],
    },
    {
        "id": "time",
        "label": "Time & skill",
        "options": [
            {"value": "15-minute", "label": "15-Minute", "instruction": "Simplify so active time is about 15 minutes."},
            {"value": "30-minute", "label": "30-Minute", "instruction": "Simplify so total time is about 30 minutes."},
            {"value": "beginner", "label": "Beginner-Friendly", "instruction": "Simplify techniques and steps for beginners."},
            {"value": "meal-prep", "label": "Meal-Prep", "instruction": "Adapt for meal prep: storage tips, reheating, batch-friendly steps."},
        ],
    },
    {
        "id": "flavor",
        "label": "Flavor & style",
        "options": [
            {"value": "spicy", "label": "Spicy", "instruction": "Increase heat with specific chili/spice amounts."},
            {"value": "mild", "label": "Mild", "instruction": "Reduce heat and strong spices for a mild profile."},
            {"value": "kid-friendly", "label": "Kid-Friendly", "instruction": "Make kid-friendly: milder flavors, simpler presentation."},
            {"value": "budget-friendly", "label": "Budget-Friendly", "instruction": "Use affordable, common ingredients without sacrificing taste."},
            {"value": "gourmet", "label": "Gourmet", "instruction": "Elevate to a gourmet version with refined techniques and ingredients."},
        ],
    },
]

VALID_ADJUSTMENTS = {
    option["value"]
    for category in ADJUSTMENT_CATEGORIES
    for option in category["options"]
}

ADJUSTMENT_INSTRUCTIONS = {
    option["value"]: option["instruction"]
    for category in ADJUSTMENT_CATEGORIES
    for option in category["options"]
}


def validate_adjustments(adjustments: List[str]) -> List[str]:
    """Normalize and validate adjustments against the allowlist."""
    cleaned = []
    invalid = []
    for adj in adjustments:
        if not adj or not str(adj).strip():
            continue
        key = str(adj).strip().lower()
        if key not in VALID_ADJUSTMENTS:
            invalid.append(key)
        else:
            cleaned.append(key)
    if invalid:
        raise ValueError(
            f"Invalid adjustments: {', '.join(sorted(set(invalid)))}. "
            f"Allowed values include: vegan, gluten-free, air-fryer, etc."
        )
    if not cleaned:
        raise ValueError("At least one valid adjustment is required")
    return sorted(set(cleaned))


def build_adjustment_instructions(adjustments: List[str]) -> str:
    lines = []
    for adj in adjustments:
        instruction = ADJUSTMENT_INSTRUCTIONS.get(adj, adj)
        lines.append(f"- {adj}: {instruction}")
    return "\n".join(lines)
