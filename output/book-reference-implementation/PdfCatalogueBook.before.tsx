import { useEffect, useRef, useState, useSyncExternalStore, useCallback, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { Expand, X } from 'lucide-react'
import { BackButton } from '@/components/layout/BackButton'
import { useCatalogue } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { bookAnchor, bookPages, turnBook } from '@/lib/bookNavigation'
import { createBookImageCache } from '@/lib/bookImageCache'
import type { CataloguePageData } from '@/lib/types'
import '@/styles/pdf-book.css'

const EMPTY_PAGES: CataloguePageData[] = []
const wideQuery = '(min-width: 760px)'
const subscribe = (callback: () => void) => {
  const media = window.matchMedia(wideQuery)
  media.addEventListener('change', callback)
  return () => media.removeEventListener('change', callback)
}
const getWide = () => window.matchMedia(wideQuery).matches
const source = (page?: CataloguePageData) => page?.image?.renditions.large || page?.image?.src || page?.image?.original

function useSwipe(onSwipe: (dir: 1 | -1) => void) {
  const start = useRef<{ x: number; y: number; t: number } | null>(null)
  const onTouchStart = useCallback((e: React.TouchEvent) => {
    const touch = e.touches[0]
    start.current = { x: touch.clientX, y: touch.clientY, t: Date.now() }
  }, [])
  const onTouchEnd = useCallback((e: React.TouchEvent) => {
    if (!start.current) return
    const touch = e.changedTouches[0]
    const dx = touch.clientX - start.current.x
    const dy = touch.clientY - start.current.y
    const dt = Date.now() - start.current.t
    start.current = null
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5 && dt < 500) {
      onSwipe(dx < 0 ? 1 : -1)
    }
  }, [onSwipe])
  return { onTouchStart, onTouchEnd }
}

export default function PdfCatalogueBook() {
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const query = useCatalogue()
  const pages = query.data?.pages ?? EMPTY_PAGES
  const wide = useSyncExternalStore(subscribe, getWide, () => false)
  const [page, setPage] = useState(0)
  const anchor = bookAnchor(Math.min(page, Math.max(0, pages.length - 1)), wide)
  const [turn, setTurn] = useState<{ from: number; to: number; direction: 1 | -1 } | null>(null)
  const [loading, setLoading] = useState(false)
  const [imageError, setImageError] = useState(false)
  const busy = useRef(false)
  const images = useRef(createBookImageCache())
  const generation = useRef(0)
  const mounted = useRef(true)
  const timeout = useRef<ReturnType<typeof setTimeout> | null>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const [zoomPage, setZoomPage] = useState(0)
  const [zoomOpen, setZoomOpen] = useState(false)
  const visible = bookPages(anchor, pages.length, wide)

  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false; generation.current++; if (timeout.current) clearTimeout(timeout.current) }
  }, [])

  useEffect(() => {
    const urls = pages.slice(Math.max(0, anchor - 4), anchor + 6).map(source).filter((url): url is string => Boolean(url))
    images.current.retain(urls)
    for (const url of urls) void images.current.prepare(url).catch(() => {})
  }, [anchor, pages])

  useEffect(() => {
    generation.current++
    if (timeout.current) clearTimeout(timeout.current)
    setTurn(null); setLoading(false); busy.current = false
  }, [wide, pages])

  function finishTurn() {
    if (!turn) return
    setPage(turn.to); setTurn(null); busy.current = false
    if (timeout.current) clearTimeout(timeout.current)
  }

  async function navigate(direction: 1 | -1) {
    const target = turnBook(anchor, pages.length, wide, direction)
    if (busy.current || target === anchor) return
    const request = ++generation.current
    busy.current = true; setLoading(true); setImageError(false)
    try {
      await Promise.all(bookPages(target, pages.length, wide).map(async index => {
        const url = source(pages[index])
        if (!url) throw new Error('Missing page')
        await images.current.prepare(url)
      }))
      if (!mounted.current || request !== generation.current) return
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        setPage(target); busy.current = false
      } else {
        setTurn({ from: anchor, to: target, direction })
        timeout.current = setTimeout(() => {
          if (mounted.current && request === generation.current) { setPage(target); setTurn(null); busy.current = false }
        }, 850)
      }
    } catch {
      if (mounted.current && request === generation.current) { setImageError(true); busy.current = false }
    } finally { if (mounted.current && request === generation.current) setLoading(false) }
  }

  const navigateRef = useRef(navigate)
  navigateRef.current = navigate
  const handleSwipe = useCallback((dir: 1 | -1) => { void navigateRef.current(dir) }, [])
  const swipe = useSwipe(handleSwipe)

  // Arabic binding is intentionally preserved in both UI languages.
  const spread = (index: number) => ({ right: index, left: index + 1 < pages.length ? index + 1 : -1 })
  const current = spread(anchor)
  const target = spread(turn?.to ?? anchor)
  const next = turn?.direction === 1
  const left = turn && wide && next ? target.left : current.left
  const right = turn && wide && !next ? target.right : current.right
  const front = !wide ? next ? anchor : turn?.to ?? anchor : next ? current.left : current.right
  const back = !wide ? next ? turn?.to ?? anchor : anchor : next ? target.right : target.left

  function pageImage(index: number, decorative = false, original = false) {
    if (index < 0 || !pages[index]) return <span className="pdf-book-endpaper" aria-hidden="true" />
    return <img src={original ? pages[index].image?.original || source(pages[index]) : source(pages[index])} alt={decorative ? '' : `${tr('صفحة', 'Page')} ${index + 1} — ${pages[index].title}`} draggable={false} onError={() => setImageError(true)} />
  }

  return <main className="pdf-catalogue container-k">
    <BackButton fallback="/" />
    <header className="pdf-book-heading">
      <div><p className="pdf-book-eyebrow">KENT — FINE TOUCH</p><h1>{tr('كتالوج كنت', 'The Kent catalogue')}</h1><p>{tr('اضغط على الصفحة لتقليبها أو اسحب لتقليب الصفحات.', 'Tap a page to turn it, or swipe to flip.')}</p></div>
      <Link to={lp(lang, '/sets')}>{tr('تسوق الأطقم', 'Shop desk sets')}</Link>
    </header>
    {query.isError ? <div role="alert">{tr('تعذّر تحميل الكتالوج.', 'Unable to load the catalogue.')} <button onClick={() => void query.refetch()}>{tr('إعادة المحاولة', 'Retry')}</button></div>
      : !pages.length ? <p role="status">{query.isLoading ? tr('جارٍ فتح الكتالوج…', 'Opening the catalogue…') : tr('الكتالوج غير متاح حاليًا.', 'The catalogue is currently unavailable.')}</p>
      : <>
        <div className="pdf-book-toolbar">
          <label>{tr('الصفحة', 'Page')} <select aria-label={tr('انتقل إلى صفحة', 'Go to page')} value={anchor} disabled={loading || Boolean(turn)} onChange={e => { setPage(Number(e.target.value)); setImageError(false) }}>
            {pages.map((item, index) => <option key={item.id} value={index}>{index + 1} — {item.title}</option>)}
          </select></label>
          <button className="pdf-book-zoom" onClick={() => { setZoomPage(anchor); setZoomOpen(true); dialog.current?.showModal() }}><Expand size={17} />{tr('تكبير للقراءة', 'Enlarge to read')}</button>
          <span role="status" aria-live="polite" dir="ltr">{visible.map(index => index + 1).join(' – ')} / {pages.length}</span>
        </div>
        <div className={`pdf-book-desk ${wide ? 'is-wide' : 'is-single'}`}>
          <div className="pdf-book-binding" style={{
            '--left-stack': `${10 + 16 * (1 - anchor / Math.max(1, pages.length - 1))}px`,
            '--right-stack': `${10 + 16 * anchor / Math.max(1, pages.length - 1)}px`,
          } as CSSProperties}>
            <div className="pdf-book-cover" aria-hidden="true" />
            <div className="pdf-book-spine" aria-hidden="true" />
            <div className="pdf-paper-stack stack-left" aria-hidden="true" />
            <div className="pdf-paper-stack stack-right" aria-hidden="true" />
          <div className={`pdf-book ${turn ? 'is-turning' : ''}`} dir="ltr" tabIndex={0} role="group" aria-label={tr('صفحات الكتالوج؛ السهم الأيسر للتقدم والأيمن للرجوع', 'Catalogue pages; left arrow for next, right arrow for previous')} aria-busy={loading || Boolean(turn)} onKeyDown={e => {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); void navigate(e.key === 'ArrowLeft' ? 1 : -1) }
          }} {...swipe}>
            {wide ? <>
              <button className="pdf-book-page is-left" disabled={loading || Boolean(turn) || turnBook(anchor,pages.length,true,1) === anchor} onClick={() => void navigate(1)} aria-label={tr('اقلب الصفحة للتالي', 'Turn page forward')}>{pageImage(left)}</button>
              <button className="pdf-book-page is-right" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('اقلب الصفحة للسابق', 'Turn page backward')}>{pageImage(right)}</button>
            </> : <div className="pdf-book-page single-page">
              {pageImage(turn && next ? turn.to : anchor)}
              <button className="pdf-book-touch is-left" disabled={loading || Boolean(turn) || anchor === pages.length - 1} onClick={() => void navigate(1)} aria-label={tr('اقلب الصفحة للتالي', 'Turn page forward')} />
              <button className="pdf-book-touch is-right" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('اقلب الصفحة للسابق', 'Turn page backward')} />
            </div>}
            {turn && <div className={`pdf-book-leaf ${next ? 'turn-forward' : 'turn-backward'}`} aria-hidden="true" onAnimationEnd={event => { if (event.target === event.currentTarget) finishTurn() }}>
              <div className="pdf-book-face front">{pageImage(front, true)}</div><div className="pdf-book-face back">{pageImage(back, true)}</div>
            </div>}
          </div>
          </div>
        </div>
        {loading && <p role="status" className="pdf-book-note">{tr('جارٍ تجهيز الصفحة…', 'Preparing the page…')}</p>}
        {imageError && <p role="alert" className="pdf-book-note">{tr('تعذّر تحميل إحدى الصفحات. حاول تقليب الصفحة مرة أخرى أو أعد تحميل الكتالوج.', 'A page could not load. Try turning again or reload the catalogue.')}</p>}
        <p className="pdf-book-note">{wide ? tr('للتقدم اضغط على يسار الكتاب، وللرجوع اضغط على يمينه.', 'Tap the left side to continue, or the right side to go back.') : tr('اسحب يسارًا للتقدم أو يمينًا للرجوع، أو اضغط على جانبي الصفحة.', 'Swipe left to go forward, right to go back, or tap the page sides.')}</p>
        <details className="pdf-book-transcript"><summary>{tr('قراءة نص الصفحات المعروضة', 'Read the displayed pages as text')}</summary>{visible.map(index => <section key={index} dir="rtl"><h2>{pages[index].title}</h2><p>{pages[index].subtitle}</p></section>)}</details>
      </>}
    <dialog className="pdf-book-dialog" ref={dialog} onClose={() => setZoomOpen(false)} onClick={e => { if (e.target === e.currentTarget) dialog.current?.close() }}>
      <div className="pdf-book-dialog-tools"><label>{tr('الصفحة', 'Page')} <select value={zoomPage} onChange={e => setZoomPage(Number(e.target.value))}>{pages.map((p,i) => <option value={i} key={p.id}>{i+1}</option>)}</select></label><button autoFocus onClick={() => dialog.current?.close()} aria-label={tr('إغلاق التكبير', 'Close enlarged page')}><X /></button></div>
      {zoomOpen && pageImage(zoomPage, false, true)}
    </dialog>
  </main>
}
