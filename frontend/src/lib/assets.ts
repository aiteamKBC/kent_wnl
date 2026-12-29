/** Public site assets; no API key belongs in a browser bundle. */
export function assetUrl(path: string): string {
  const base = (import.meta.env.VITE_ASSET_BASE_URL || '').replace(/\/$/, '')
  return base && path.startsWith('/') ? `${base}${path}` : path
}

export function configureAssetBackgrounds(): void {
  if (!import.meta.env.VITE_ASSET_BASE_URL) return
  // The stage photograph ships in public/images; product-stage.css uses that local copy.
  document.documentElement.style.setProperty(
    '--kent-materials-bg', `url("${assetUrl('/images/ref/craft-wood.webp')}")`,
  )
}
