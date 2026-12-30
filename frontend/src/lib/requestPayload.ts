/** Keep structured data intact when a request includes private file uploads. */
export function requestPayload(data: Record<string, unknown>, files: File[] = [], preview?: File) {
  if (!files.length && !preview) return data
  const body = new FormData()
  for (const [key, value] of Object.entries(data)) {
    if (value == null) continue
    body.append(key, typeof value === 'object' ? JSON.stringify(value) : String(value))
  }
  for (const file of files) body.append('files', file)
  if (preview) body.append('personalization_preview', preview)
  return body
}

export function earliestRequestDate(now = new Date()) {
  const date = new Date(now)
  date.setDate(date.getDate() + 7)
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}
