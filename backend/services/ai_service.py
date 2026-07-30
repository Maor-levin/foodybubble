import asyncio
import json
from openai import OpenAI
from loguru import logger
from core.config import settings
from core.adjustments import build_adjustment_instructions
from typing import Any, Dict, List, Optional


def get_client():
    """Get or create OpenRouter client"""
    try:
        logger.info(f"Creating OpenAI client with base_url={settings.OPENROUTER_BASE_URL}")
        client = OpenAI(
            base_url=settings.OPENROUTER_BASE_URL,
            api_key=settings.OPENROUTER_API_KEY,
        )
        logger.info("OpenAI client created successfully")
        return client
    except Exception as e:
        logger.error(f"Failed to create OpenAI client: {str(e)}", exc_info=True)
        raise


def _parse_json_content(content: str) -> Dict:
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1] if "\n" in content else content[3:]
        content = content.rsplit("```", 1)[0] if "```" in content else content
        content = content.strip()
    return json.loads(content)


def _normalize_blocks(blocks: List[Dict]) -> List[Dict]:
    """Validate and normalize recipe blocks from AI output."""
    allowed = {"subtitle", "text", "list", "image"}
    normalized = []
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        block_type = block.get("type")
        if block_type not in allowed:
            continue
        if block_type in ("subtitle", "text"):
            text = str(block.get("text", "")).strip()
            if not text:
                continue
            normalized.append({"type": block_type, "text": text[:10000 if block_type == "text" else 200]})
        elif block_type == "list":
            items = [str(i).strip() for i in (block.get("items") or []) if str(i).strip()]
            if not items:
                continue
            normalized.append({"type": "list", "items": [i[:500] for i in items]})
        elif block_type == "image":
            url = str(block.get("url", "")).strip()
            if url.startswith(("http://", "https://")):
                normalized.append({"type": "image", "url": url[:2048]})
    return normalized


def _chat_completion_sync(messages: List[Dict], max_tokens: int = 4000) -> str:
    client = get_client()
    logger.info(f"Calling OpenRouter API with model: {settings.OPENROUTER_MODEL}")
    response = client.chat.completions.create(
        model=settings.OPENROUTER_MODEL,
        messages=messages,
        temperature=0.2,
        max_tokens=max_tokens,
    )
    logger.info("OpenRouter API call completed successfully")
    return response.choices[0].message.content.strip()


async def generate_recipe_variant(
    recipe_data: Dict,
    adjustments: List[str],
    feedback_reasons: Optional[List[str]] = None,
) -> Dict:
    """
    Generate a recipe variant using AI through OpenRouter.
    """
    formatted_recipe = format_recipe_blocks(recipe_data.get("recipe", []))
    adjustments_str = ", ".join(adjustments)
    instructions = build_adjustment_instructions(adjustments)

    feedback_section = ""
    if feedback_reasons:
        reasons = "\n".join(f"- {r}" for r in feedback_reasons if r)
        feedback_section = f"""

Previous version feedback (fix these issues):
{reasons}
"""

    prompt = f"""Transform this recipe according to these adjustments: {adjustments_str}.

Adjustment requirements:
{instructions}
{feedback_section}
Original Recipe:
Title: {recipe_data.get('title', '')}
Description: {recipe_data.get('description', '')}

Recipe Content:
{formatted_recipe}

Requirements:
1. Make SPECIFIC ingredient substitutions with exact product names (no brand names) commonly available in Israel
2. Adjust cooking methods, temperatures, and timing if needed
3. Keep the same recipe structure with the same types of content blocks
4. Document all specific changes made with exact quantities and product names
5. Ensure the adjusted recipe is still practical and tasty
6. Also return a quantity_map for scalable ingredients in the modified recipe
7. Add metric equivalents in parentheses wherever imperial units appear (cups, oz, lb, °F, etc.)

{METRIC_CONVERSION_RULES}

Substitution Guidelines (use products commonly available in Israel):
- Dairy-free: Use soy milk, oat milk, or almond milk. For butter, use dairy-free margarine. For cheese, use vegan cream cheese or vegan cheddar
- Gluten-free: Use gluten-free all-purpose flour or gluten-free flour blends
- Vegan: Replace eggs with aquafaba, flax eggs, or commercial egg replacers
- Sugar-free: Use stevia, erythritol, or xylitol - specify type and conversion ratio
- Nut-free: Replace with seeds (sunflower, pumpkin)
- Low-carb/Keto: Use almond flour, coconut flour, or specify exact low-carb alternatives
- Cooking methods: rewrite steps for the target equipment with temperatures and times

Return ONLY a valid JSON object (no markdown, no code blocks) with this exact structure:
{{
  "modified_title": "adjusted title that mentions it's {adjustments_str}",
  "modified_description": "adjusted description explaining the modifications",
  "modified_blocks": [
    {{"type": "subtitle", "text": "section name"}},
    {{"type": "text", "text": "paragraph text"}},
    {{"type": "list", "items": ["item 1", "item 2"]}},
    {{"type": "image", "url": "keep original image URLs unchanged"}}
  ],
  "changes_made": ["Replaced 200ml regular milk with 200ml soy milk", "..."],
  "quantity_map": {{
    "base_servings": 4,
    "items": [
      {{
        "block_index": 0,
        "item_index": 0,
        "amount": 200,
        "unit": "g",
        "ingredient": "flour",
        "display_template": "{{amount}}{{unit}} {{ingredient}}",
        "scalable": true
      }}
    ]
  }}
}}

Important:
- Be SPECIFIC with product names and exact quantities (no brand names)
- Use products commonly available in Israeli supermarkets
- quantity_map items must reference list block indices in modified_blocks
- Use metric amounts (g, ml) in quantity_map; include imperial_amount/imperial_unit when applicable
- List items with imperial units must show metric in parentheses, e.g. "1 cup (240 ml) milk"
- Skip non-scalable items (to taste, pinches, whole produce counts if awkward)
- Return ONLY the JSON object, no other text or formatting."""

    try:
        content = await asyncio.to_thread(
            _chat_completion_sync,
            [
                {
                    "role": "system",
                    "content": (
                        "You are a professional Israeli chef and recipe developer with deep knowledge of "
                        "products commonly available in Israeli supermarkets. You provide accurate, specific, "
                        "and practical recipe modifications using exact product names (no brand names). "
                        "Always return valid JSON."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            4000,
        )

        result = _parse_json_content(content)

        required_keys = ["modified_title", "modified_description", "modified_blocks", "changes_made"]
        if not all(key in result for key in required_keys):
            raise ValueError(f"AI response missing required keys. Got: {result.keys()}")

        result["modified_blocks"] = _normalize_blocks(result["modified_blocks"])
        if not result["modified_blocks"]:
            raise ValueError("AI returned no valid recipe blocks")

        title = str(result["modified_title"]).strip()
        if len(title) < 3:
            title = f"{recipe_data.get('title', 'Recipe')} ({adjustments_str})"
        result["modified_title"] = title[:200]
        result["modified_description"] = str(result.get("modified_description", ""))[:1000]
        result["changes_made"] = [str(c) for c in (result.get("changes_made") or [])][:50]
        result["quantity_map"] = _normalize_quantity_map(result.get("quantity_map"))

        return result

    except json.JSONDecodeError as e:
        raise Exception(f"AI returned invalid JSON: {str(e)}")
    except Exception as e:
        raise Exception(f"AI generation failed: {str(e)}")


def _normalize_quantity_map(quantity_map: Any) -> Optional[Dict]:
    if not isinstance(quantity_map, dict):
        return None
    items = quantity_map.get("items") or []
    if not isinstance(items, list):
        return None

    normalized_items = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            block_index = int(item["block_index"])
            item_index = int(item["item_index"])
            amount = float(item["amount"])
        except (KeyError, TypeError, ValueError):
            continue
        if amount <= 0:
            continue

        entry = {
            "block_index": block_index,
            "item_index": item_index,
            "amount": amount,
            "unit": str(item.get("unit") or ""),
            "ingredient": str(item.get("ingredient") or ""),
            "display_template": str(
                item.get("display_template") or "{amount} {unit} {ingredient}"
            ),
            "scalable": bool(item.get("scalable", True)),
        }

        if item.get("imperial_amount") is not None and item.get("imperial_unit"):
            try:
                entry["imperial_amount"] = float(item["imperial_amount"])
                entry["imperial_unit"] = str(item["imperial_unit"])
            except (TypeError, ValueError):
                pass

        normalized_items.append(entry)

    if not normalized_items:
        return None

    try:
        base_servings = int(quantity_map.get("base_servings") or 4)
    except (TypeError, ValueError):
        base_servings = 4
    base_servings = max(1, min(base_servings, 100))

    return {"base_servings": base_servings, "items": normalized_items}


METRIC_CONVERSION_RULES = """
Metric conversion rules (use standard approximations):
- 1 cup liquid = 240 ml
- 1 cup flour = 120 g
- 1 cup sugar = 200 g
- 1 tbsp = 15 ml (liquid) or 15 g (dry, context-dependent)
- 1 tsp = 5 ml
- 1 oz (weight) = 28 g
- 1 lb = 450 g
- °F to °C: (°F - 32) × 5/9, round to nearest 5°C when practical
- Keep whole items like "1 onion" or "2 eggs" unchanged (not scalable)
"""


async def process_recipe_quantities(recipe_data: Dict) -> Dict[str, Any]:
    """
    Use OpenRouter to add metric measurements, update recipe blocks, and build quantity_map.
    Returns { updated_blocks, quantity_map }.
    """
    formatted_recipe = format_recipe_blocks(recipe_data.get("recipe", []))
    prompt = f"""Analyze this recipe and prepare it for servings scaling with metric measurements.

Title: {recipe_data.get('title', '')}
Description: {recipe_data.get('description', '')}

Recipe Content (blocks are 0-indexed; list items within a list block are 0-indexed):
{formatted_recipe}

{METRIC_CONVERSION_RULES}

Tasks:
1. Return updated_blocks: same block structure as input, but every imperial/US measurement
   (cups, oz, lb, tsp, tbsp, °F, etc.) must include a metric equivalent in parentheses.
   Examples:
   - "1 cup flour" → "1 cup (120 g) flour"
   - "2 tbsp olive oil" → "2 tbsp (30 ml) olive oil"
   - "Bake at 350°F for 20 minutes" → "Bake at 350°F (175°C) for 20 minutes"
   - Items already in metric only: leave unchanged
   - Non-measurable items ("salt to taste", "1 onion"): leave unchanged
2. Return quantity_map for scalable ingredient list items using METRIC amounts as primary.

Return ONLY valid JSON (no markdown):
{{
  "updated_blocks": [
    {{"type": "subtitle", "text": "..."}},
    {{"type": "text", "text": "..."}},
    {{"type": "list", "items": ["1 cup (240 ml) milk", "..."]}},
    {{"type": "image", "url": "..."}}
  ],
  "quantity_map": {{
    "base_servings": 4,
    "items": [
      {{
        "block_index": 2,
        "item_index": 0,
        "amount": 240,
        "unit": "ml",
        "ingredient": "milk",
        "imperial_amount": 1,
        "imperial_unit": "cup",
        "display_template": "{{amount}} {{unit}} {{ingredient}} ({{imperial_amount}} {{imperial_unit}})",
        "scalable": true
      }}
    ]
  }}
}}

Rules:
- updated_blocks must preserve block order, types, and image URLs exactly
- quantity_map block_index/item_index refer to updated_blocks list blocks
- Use g, ml, kg for metric units in quantity_map
- Include imperial_amount/imperial_unit when original had imperial units
- display_template placeholders: {{amount}}, {{unit}}, {{ingredient}}, {{imperial_amount}}, {{imperial_unit}}
- Skip non-scalable items or set scalable: false
- Guess base_servings from recipe if not stated (default 4)
"""

    try:
        content = await asyncio.to_thread(
            _chat_completion_sync,
            [
                {
                    "role": "system",
                    "content": (
                        "You are a recipe editor specializing in metric conversions for Israeli home cooks. "
                        "You add accurate metric equivalents alongside imperial measurements and extract "
                        "structured scaling data. Always return valid JSON only."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            4000,
        )
        result = _parse_json_content(content)

        updated_blocks = _normalize_blocks(result.get("updated_blocks"))
        if not updated_blocks:
            updated_blocks = _normalize_blocks(recipe_data.get("recipe", []))

        quantity_map = _normalize_quantity_map(result.get("quantity_map"))

        return {
            "updated_blocks": updated_blocks,
            "quantity_map": quantity_map,
        }
    except Exception as e:
        logger.warning(f"Recipe quantity processing failed: {e}")
        return {
            "updated_blocks": _normalize_blocks(recipe_data.get("recipe", [])),
            "quantity_map": None,
        }


async def extract_quantity_map(recipe_data: Dict) -> Optional[Dict]:
    """Legacy wrapper — processes quantities and returns quantity_map only."""
    result = await process_recipe_quantities(recipe_data)
    return result.get("quantity_map")


def format_recipe_blocks(blocks: List[Dict]) -> str:
    """Format recipe blocks as readable text for AI input."""
    output = []

    for index, block in enumerate(blocks or []):
        block_type = block.get("type", "")

        if block_type == "subtitle":
            output.append(f"\n[block {index} subtitle] ## {block.get('text', '')}\n")
        elif block_type == "text":
            output.append(f"[block {index} text] {block.get('text', '')}")
        elif block_type == "list":
            items = block.get("items", [])
            output.append(f"[block {index} list]")
            for item_index, item in enumerate(items):
                output.append(f"  - [{item_index}] {item}")
        elif block_type == "image":
            output.append(f"[block {index} image] {block.get('url', '')}")

    return "\n".join(output)
