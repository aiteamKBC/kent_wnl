import type { CSSProperties } from 'react'
import subjectBounds from './cardSubjectBounds.json'

const bounds: Record<string, number[]> = subjectBounds

/** Exact source identity survives CDN hosts, query strings and responsive renditions. */
export function cardFraming(source: string | undefined): CSSProperties | undefined {
  if (!source) return undefined
  let path: string
  try { path = new URL(source, 'https://kent.invalid').pathname } catch { return undefined }
  const key = path.match(/\/(?:renditions\/)?products\/reference-20261227\/([a-f0-9]{32})(?:\.[^/]+|\/[^/]+)$/)?.[1]
  const box = key ? bounds[key] : undefined
  if (!box) return undefined
  const [left, top, right, bottom] = box
  // Fit the measured subject inside a common square, with 6% breathing room per side.
  const scale = Math.min(2.5, .88 / Math.max(right-left, bottom-top))
  return {
    '--card-scale': scale,
    '--card-x': `${(0.5-(left+right)/2)*scale*100}%`,
    '--card-y': `${(0.5-(top+bottom)/2)*scale*100}%`,
  } as CSSProperties
}
