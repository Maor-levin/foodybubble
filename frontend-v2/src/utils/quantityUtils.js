/**
 * Scale recipe list items using a quantity_map from the AI extractor.
 */
export function formatScaledAmount(amount) {
  if (amount == null || Number.isNaN(amount)) return ''
  const rounded = Math.round(amount * 100) / 100
  if (Number.isInteger(rounded)) return String(rounded)
  return String(rounded)
}

function renderFromTemplate(meta, multiplier) {
  const scaled = meta.amount * multiplier
  const amountStr = formatScaledAmount(scaled)
  const unit = meta.unit || ''
  const ingredient = meta.ingredient || ''

  let text = (meta.display_template || '{amount} {unit} {ingredient}')
    .replaceAll('{amount}', amountStr)
    .replaceAll('{unit}', unit)
    .replaceAll('{ingredient}', ingredient)

  if (meta.imperial_amount != null && meta.imperial_unit) {
    const imperialScaled = formatScaledAmount(meta.imperial_amount * multiplier)
    text = text
      .replaceAll('{imperial_amount}', imperialScaled)
      .replaceAll('{imperial_unit}', meta.imperial_unit)
  } else {
    text = text
      .replaceAll('{imperial_amount}', '')
      .replaceAll('{imperial_unit}', '')
      .replace(/\(\s*\)/g, '')
      .replace(/\s+/g, ' ')
      .trim()
  }

  return text
}

export function applyQuantityScale(blocks, quantityMap, multiplier = 1) {
  if (!blocks || !quantityMap?.items?.length) {
    return blocks
  }

  const byKey = new Map()
  for (const item of quantityMap.items) {
    if (item.scalable === false) continue
    byKey.set(`${item.block_index}:${item.item_index}`, item)
  }

  return blocks.map((block, blockIndex) => {
    if (block.type !== 'list' || !Array.isArray(block.items)) {
      return block
    }

    const items = block.items.map((text, itemIndex) => {
      const meta = byKey.get(`${blockIndex}:${itemIndex}`)
      if (!meta || meta.amount == null) return text

      if (multiplier === 1) return text

      return renderFromTemplate(meta, multiplier) || text
    })

    return { ...block, items }
  })
}
