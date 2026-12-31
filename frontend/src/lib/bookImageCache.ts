/** Retain decoded neighbouring pages so a turn never decodes the same image twice. */
export function createBookImageCache(createImage: () => HTMLImageElement = () => new Image()) {
  const entries = new Map<string, { image: HTMLImageElement; ready: Promise<void>; decoded: boolean }>()
  return {
    get(url: string | undefined): HTMLImageElement | undefined {
      const entry = url ? entries.get(url) : undefined
      return entry?.decoded ? entry.image : undefined
    },
    prepare(url: string): Promise<void> {
      const existing = entries.get(url)
      if (existing) return existing.ready
      const image = createImage()
      image.src = url
      const entry = { image, ready: Promise.resolve(), decoded: false }
      entry.ready = image.decode().then(() => { entry.decoded = true }).catch(error => {
        if (entries.get(url) === entry) entries.delete(url)
        throw error
      })
      entries.set(url, entry)
      return entry.ready
    },
    retain(urls: string[]) {
      const keep = new Set(urls)
      for (const url of entries.keys()) if (!keep.has(url)) entries.delete(url)
    },
  }
}
