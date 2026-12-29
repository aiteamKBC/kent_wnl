import { catalogCanvases, catalogCutouts, dimensionPhotos } from './catalogCutoutManifest'

export function catalogPhotoKey(source: string | undefined): string | undefined {
  if (!source) return undefined
  try {
    const path = new URL(source, 'https://kent.invalid').pathname
    return path.match(/\/(?:renditions\/)?products\/reference-20261227\/([a-f0-9]{32})(?:\.[^/]+|\/[^/]+)$/)?.[1]
  } catch {
    return undefined
  }
}

export function catalogCutoutImage(source: string | undefined): string | undefined {
  const key = catalogPhotoKey(source)
  return key ? catalogCutouts[key] : undefined
}

/** Original canvas proportions keep existing engraving coordinates unchanged. */
export function catalogCanvasImage(source: string | undefined): string | undefined {
  const key = catalogPhotoKey(source)
  return key ? catalogCanvases[key] : undefined
}

export function isDimensionPhoto(source: string | undefined): boolean {
  const key = catalogPhotoKey(source)
  return Boolean(key && dimensionPhotos.has(key))
}
