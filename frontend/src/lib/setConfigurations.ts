import type { ProductTile } from './types'

// Existing inventory only: configuration and colour are independent selections.
export const SET_CONFIGURATIONS: Record<string, { family: string; kind: string; color: string }> = {
  'leyenda-brown-set': { family: 'leyenda', kind: 'pens', color: 'brown' },
  'leyenda-brown-oval-set': { family: 'leyenda', kind: 'nameplate', color: 'brown' },
  'leyenda-brown-nameplate-set': { family: 'leyenda', kind: 'nameplate', color: 'brown' },
  'leyenda-set': { family: 'leyenda', kind: 'nameplate', color: 'wood' },
  'leyenda-black-set': { family: 'leyenda', kind: 'nameplate', color: 'black' },
  'leyenda-brown-crystal-set': { family: 'leyenda', kind: 'crystal', color: 'brown' },
  'leyenda-black-crystal-set': { family: 'leyenda', kind: 'crystal', color: 'black' },
  'lilac-brown-set': { family: 'lilac', kind: 'standard', color: 'brown' },
  'lilac-set': { family: 'lilac', kind: 'standard', color: 'black' },
  'lilac-brown-clock-set': { family: 'lilac', kind: 'clock', color: 'brown' },
  'lilac-clock-set': { family: 'lilac', kind: 'clock', color: 'black' },
}

export const configurationLabels: Record<string, [string, string]> = {
  pens: ['بحامل أقلام', 'With pen holder'],
  nameplate: ['بلوحة اسم', 'With nameplate'],
  crystal: ['بستاند كريستال', 'With crystal stand'],
  standard: ['بدون ساعة', 'Without clock'],
  clock: ['بساعة', 'With clock'],
}

export function configurationOptions(product: ProductTile, sets: ProductTile[]) {
  const current = SET_CONFIGURATIONS[product.slug]
  if (!current) return []
  const available = [product, ...sets.filter(s => s.slug !== product.slug)]
  const kinds = current.family === 'leyenda' ? ['pens', 'nameplate', 'crystal'] : ['standard', 'clock']
  return kinds.flatMap(kind => {
    const candidates = available.filter(s => {
      const config = SET_CONFIGURATIONS[s.slug]
      return config?.family === current.family && config.kind === kind
    })
    const target = candidates.find(s => SET_CONFIGURATIONS[s.slug].color === current.color) ?? candidates[0]
    return target ? [{ kind, product: target, changesColor: SET_CONFIGURATIONS[target.slug].color !== current.color }] : []
  })
}

export function configurationColors(product: ProductTile, sets: ProductTile[]) {
  const current = SET_CONFIGURATIONS[product.slug]
  if (!current) return null
  const seen = new Set<string>()
  return [product, ...sets].filter(s => {
    const config = SET_CONFIGURATIONS[s.slug]
    if (!config || config.family !== current.family || config.kind !== current.kind || seen.has(config.color)) return false
    seen.add(config.color)
    return true
  }).flatMap(s => s.finishes.map(finish => ({ slug: s.slug, finish, current: s.slug === product.slug })))
}
