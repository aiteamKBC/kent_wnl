import { useEffect, useState } from 'react'
import { apiPost } from './api'
import { ENGRAVING_FONTS, type EngravingStyle } from './nameplate'

const offered = ENGRAVING_FONTS.filter((f) => !('hidden' in f && f.hidden)).map((f) => f.id)
type Result = { key: string; styles: EngravingStyle[] | null }

export function useEngravingFonts(line1: string, line2: string) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<Result>()
  const key = JSON.stringify([line1, line2, attempt])
  const empty = !line1 && !line2
  useEffect(() => {
    if (empty) return
    const controller = new AbortController()
    const timer = window.setTimeout(async () => {
      try {
        const data = await apiPost<{ styles: string[] }>('engraving-fonts/',
          { line1, line2, styles: offered }, undefined, { signal: controller.signal })
        const styles = offered.filter((id) => data.styles.includes(id))
        if (!controller.signal.aborted) setResult({ key, styles })
      } catch {
        if (!controller.signal.aborted) setResult({ key, styles: null })
      }
    }, 350)
    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [empty, key, line1, line2])
  const current = result?.key === key ? result.styles : undefined
  return {
    styles: empty ? offered : current ?? [],
    loading: !empty && current === undefined,
    failed: !empty && current === null,
    retry: () => setAttempt((n) => n + 1),
  }
}
