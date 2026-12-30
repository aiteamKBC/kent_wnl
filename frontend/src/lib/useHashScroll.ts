import { useEffect, useRef } from 'react'
import { useLocation, useNavigationType } from 'react-router-dom'

/** The path without its /ar or /en prefix: a language switch keeps the same page. */
const pagePath = (pathname: string) => pathname.replace(/^\/(ar|en)(?=\/|$)/, '') || '/'

/**
 * Where the window lands after a navigation.
 *
 * - Opening another page (a link, a button, a card): always its top, under the header. React
 *   Router's ScrollRestoration (keyed by path in LangLayout) would otherwise put a page the
 *   visitor saw before back where they left it, often in its middle or at its end.
 * - Fresh homepage loads and plain homepage links start at the hero, even if restoration
 *   has a saved position. Browser back / forward on other pages keeps its saved position.
 * - A language switch or a filter change on the same page: the window stays where it is.
 * - A `#id` link on the same page (e.g. the home hero's “explore the sets”): scroll to it once
 *   it exists, below the sticky header. Fresh homepage visits always start at the hero.
 */
export function useHashScroll() {
  const location = useLocation()
  const navigationType = useNavigationType()
  const previous = useRef<typeof location | null>(null)

  useEffect(() => {
    const before = previous.current
    previous.current = location
    // A re-run for the same navigation (React's dev double effects) counts as the first one.
    const firstLoad = before === null || before.key === location.key
    const samePage = !firstLoad && pagePath(before.pathname) === pagePath(location.pathname)

    const id = decodeURIComponent(location.hash.slice(1))
    const hasTarget = Boolean(id) && id !== 'main'
    const home = pagePath(location.pathname) === '/'

    // ScrollRestoration runs in a layout effect and may restore a previous home visit.
    // Override it after restoration; section links clicked inside the site still work.
    if (home && !hasTarget) {
      window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
      return
    }

    if (!firstLoad && !samePage) {
      // Back / forward is left to ScrollRestoration.
      if (navigationType === 'POP') return
      // A new page opens at its top, unless the link points at one of its sections
      // (e.g. the header's “Catalogue” → /#home-catalogue), which is scrolled to below.
      window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
      if (!hasTarget) return
    }

    if (!hasTarget) {
      if (samePage && navigationType !== 'POP') window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
      return
    }
    // A language switch or filter change keeps the hash: stay put. Clicking the same `#id`
    // link again (same path, search and hash) scrolls back to it.
    if (
      !firstLoad &&
      samePage &&
      before.hash === location.hash &&
      (before.pathname !== location.pathname || before.search !== location.search)
    )
      return
    let cancelled = false
    let userScrolled = false
    const timers: number[] = []
    let crystalResize: ResizeObserver | undefined
    const stop = () => { userScrolled = true; crystalResize?.disconnect() }
    window.addEventListener('wheel', stop, { passive: true })
    window.addEventListener('touchmove', stop, { passive: true })
    window.addEventListener('keydown', stop)
    window.addEventListener('pointerdown', stop, { passive: true })

    const scroll = (target: HTMLElement) => {
      if (cancelled || userScrolled) return
      const header = document.querySelector('header')?.getBoundingClientRect().bottom ?? 0
      const top = target.getBoundingClientRect().top - Math.max(header, 0) - 16
      if (Math.abs(top) > 2) window.scrollTo({ top: window.scrollY + top, behavior: 'auto' })
    }
    const started = Date.now()
    const find = () => {
      if (cancelled) return
      const target = document.getElementById(id)
      if (target) {
        scroll(target)
        // The crystal section follows async home content and a video. Keep its landing
        // position aligned while those assets settle; user scrolling always takes over.
        if (id.startsWith('home-') && !crystalResize) {
          crystalResize = new ResizeObserver(() => scroll(target))
          crystalResize.observe(document.querySelector('.kent-home') ?? target)
          timers.push(window.setTimeout(() => crystalResize?.disconnect(), 8000))
        }
        timers.push(window.setTimeout(() => scroll(target), 450))
        timers.push(window.setTimeout(() => scroll(target), 1200))
      } else if (Date.now() - started < 15000 && !userScrolled) {
        timers.push(window.setTimeout(find, 60))
      }
    }
    find()

    return () => {
      cancelled = true
      timers.forEach((t) => window.clearTimeout(t))
      crystalResize?.disconnect()
      window.removeEventListener('wheel', stop)
      window.removeEventListener('touchmove', stop)
      window.removeEventListener('keydown', stop)
      window.removeEventListener('pointerdown', stop)
    }
    // Runs once per navigation (location.key); the other values belong to that location.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.key])
}
