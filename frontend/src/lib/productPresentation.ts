import { SETS_TYPE } from './sets'
import { isAccessoryStudioImage, isSetStudioImage, studioImageUrl } from './studioImages'
import type { ImagePayload } from './types'
import type { CSSProperties } from 'react'
import { contactShadow } from './productContactShadows'
import { cardFraming } from './cardFraming'

type Classification = { is_full_set: boolean; product_type: string }
export type ProductStage = 'set' | 'accessory' | 'crystal'

/** Background-only opt-in for existing layouts, using reviewed image identities. */
export function backdropAttributes(image: ImagePayload | string | null | undefined) {
  const source = typeof image === 'string' ? image : (image?.renditions.card ?? image?.src)
  const stage = isSetStudioImage(source) ? 'set' : isAccessoryStudioImage(source) ? 'accessory' : undefined
  return {
    'data-product-backdrop': source && studioImageUrl(source) !== source ? stage : undefined,
  }
}

// Existing catalogue type slugs, not product names or individual product IDs.
const accessoryTypes = new Set([
  'desk-pads',
  'nameplates',
  'pen-holders',
  'trays-files',
  'boxes',
  'accessories',
])

export function productStage(product: Classification): ProductStage | undefined {
  if (product.is_full_set || product.product_type === SETS_TYPE) return 'set'
  if (accessoryTypes.has(product.product_type)) return 'accessory'
  return undefined
}

export function stageAttributes(
  category: Classification | ProductStage,
  image: ImagePayload | string | null | undefined,
) {
  const source = typeof image === 'string' ? image : (image?.renditions.card ?? image?.src)
  const stage = typeof category === 'string' ? category : productStage(category)
  // Unknown/opaque uploads retain their existing presentation until reviewed.
  const ready = Boolean(source && studioImageUrl(source) !== source)
  const shadow = contactShadow(studioImageUrl(source))
  const framing = stage === 'set' || stage === 'accessory' ? cardFraming(source, stage === 'accessory' ? .54 : .88) : undefined
  return {
    'data-product-stage': stage,
    'data-stage-ready': stage && ready ? 'true' : undefined,
    'data-background-review':
      source && (stage === 'set' || stage === 'accessory') && !ready ? 'required' : undefined,
    style: shadow || framing
      ? ({ ...framing, ...(shadow ? { '--product-contact-shadow': `url("${shadow}")` } : {}) } as CSSProperties)
      : undefined,
  }
}
