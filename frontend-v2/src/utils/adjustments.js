/**
 * AI adjustment catalog — mirrors backend/core/adjustments.py
 */
export const ADJUSTMENT_CATEGORIES = [
  {
    id: 'diet',
    label: 'Diet & lifestyle',
    options: [
      { value: 'vegan', label: 'Vegan' },
      { value: 'vegetarian', label: 'Vegetarian' },
      { value: 'pescatarian', label: 'Pescatarian' },
      { value: 'kosher', label: 'Kosher' },
      { value: 'halal', label: 'Halal' },
      { value: 'gluten-free', label: 'Gluten-Free' },
      { value: 'dairy-free', label: 'Dairy-Free' },
      { value: 'nut-free', label: 'Nut-Free' },
      { value: 'egg-free', label: 'Egg-Free' },
      { value: 'soy-free', label: 'Soy-Free' },
      { value: 'low-fodmap', label: 'Low-FODMAP' },
    ],
  },
  {
    id: 'nutrition',
    label: 'Nutrition goals',
    options: [
      { value: 'low-calorie', label: 'Low-Calorie' },
      { value: 'low-fat', label: 'Low-Fat' },
      { value: 'low-carb', label: 'Low-Carb' },
      { value: 'high-protein', label: 'High-Protein' },
      { value: 'keto', label: 'Keto' },
      { value: 'paleo', label: 'Paleo' },
      { value: 'sugar-free', label: 'Sugar-Free' },
      { value: 'low-sodium', label: 'Low-Sodium' },
    ],
  },
  {
    id: 'method',
    label: 'Cooking method',
    options: [
      { value: 'oven', label: 'Oven / Bake' },
      { value: 'stovetop', label: 'Stovetop' },
      { value: 'air-fryer', label: 'Air Fryer' },
      { value: 'grill', label: 'Grill / BBQ' },
      { value: 'slow-cooker', label: 'Slow Cooker' },
      { value: 'pressure-cooker', label: 'Instant Pot' },
      { value: 'no-cook', label: 'No-Cook' },
      { value: 'one-pan', label: 'One-Pan' },
      { value: 'microwave', label: 'Microwave' },
    ],
  },
  {
    id: 'time',
    label: 'Time & skill',
    options: [
      { value: '15-minute', label: '15-Minute' },
      { value: '30-minute', label: '30-Minute' },
      { value: 'beginner', label: 'Beginner-Friendly' },
      { value: 'meal-prep', label: 'Meal-Prep' },
    ],
  },
  {
    id: 'flavor',
    label: 'Flavor & style',
    options: [
      { value: 'spicy', label: 'Spicy' },
      { value: 'mild', label: 'Mild' },
      { value: 'kid-friendly', label: 'Kid-Friendly' },
      { value: 'budget-friendly', label: 'Budget-Friendly' },
      { value: 'gourmet', label: 'Gourmet' },
    ],
  },
]

export const ALL_ADJUSTMENT_VALUES = ADJUSTMENT_CATEGORIES.flatMap((c) =>
  c.options.map((o) => o.value)
)

export function getAdjustmentLabel(value) {
  for (const category of ADJUSTMENT_CATEGORIES) {
    const option = category.options.find((o) => o.value === value)
    if (option) return option.label
  }
  return value
}
