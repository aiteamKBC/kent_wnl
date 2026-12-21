// model-viewer caches failed loads as well as successful ones. A retry needs a fresh
// loader identity. A fragment changes that identity without changing the HTTP URL,
// signed query parameters, or the browser's cache for successful downloads.
const attempts = new Map<string, number>()

export function modelSourceForAttempt(source: string): string {
  const attempt = attempts.get(source) ?? 0
  return attempt ? `${source}${source.includes('#') ? '&' : '#'}kent-3d-retry=${attempt}` : source
}

export function recordModelLoadFailure(source: string) {
  attempts.set(source, (attempts.get(source) ?? 0) + 1)
}
