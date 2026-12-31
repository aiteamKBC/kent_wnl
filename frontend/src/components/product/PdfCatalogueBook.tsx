import { useEffect, useRef, useState, useSyncExternalStore, useCallback, type CSSProperties } from 'react'
import { Link } from 'react-router-dom'
import { ChevronLeft, ChevronRight, Expand, List, X } from 'lucide-react'
import { Select } from '@/components/ui/Select'
import { BackButton } from '@/components/layout/BackButton'
import { useCatalogue } from '@/lib/queries'
import { lp, useLang } from '@/lib/useLang'
import { bookAnchor, bookPages, turnBook } from '@/lib/bookNavigation'
import { createBookImageCache } from '@/lib/bookImageCache'
import { bookSwipeDirection, bookTurnFaces } from '@/lib/bookTurn'
import { BookTurningLeaf } from './BookTurningLeaf'
import { BookPageSurface } from './BookPageSurface'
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
  const suppressClickUntil = useRef(0)
  const onTouchStart = useCallback((e: React.TouchEvent) => {
    if (e.touches.length !== 1) { start.current = null; return }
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
    const direction = bookSwipeDirection(dx, dy, dt)
    if (Math.abs(dx) > 10 || Math.abs(dy) > 10) suppressClickUntil.current = Date.now() + 450
    if (direction) onSwipe(direction)
  }, [onSwipe])
  return {
    onTouchStart, onTouchEnd,
    onTouchCancel: () => { start.current = null },
    onTouchMove: (event: React.TouchEvent) => { if (event.touches.length !== 1) start.current = null },
    onClickCapture: (event: React.MouseEvent) => {
      if (Date.now() < suppressClickUntil.current) { event.preventDefault(); event.stopPropagation() }
    },
  }
}

export default function PdfCatalogueBook() {
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const query = useCatalogue()
  const pages = query.data?.pages ?? EMPTY_PAGES
  const wide = useSyncExternalStore(subscribe, getWide, () => false)
  const [page, setPage] = useState(0)
  const anchor = bookAnchor(Math.min(page, Math.max(0, pages.length - 1)), wide)
  const [turn, setTurn] = useState<{ from: number; to: number; direction: 1 | -1; front?: HTMLImageElement; back?: HTMLImageElement } | null>(null)
  const [loading, setLoading] = useState(false)
  const [imageError, setImageError] = useState(false)
  const busy = useRef(false)
  const images = useRef(createBookImageCache())
  const generation = useRef(0)
  const mounted = useRef(true)
  const dialog = useRef<HTMLDialogElement>(null)
  const [zoomPage, setZoomPage] = useState(0)
  const [zoomOpen, setZoomOpen] = useState(false)
  const [pageRatio, setPageRatio] = useState(2021 / 2858)
  const [layout, setLayout] = useState({ wide, pages })
  const visible = bookPages(anchor, pages.length, wide)

  // A resize or replaced catalogue cancels just the transient leaf. Keep the
  // selected page, and reset before painting the new layout rather than in an effect.
  if (layout.wide !== wide || layout.pages !== pages) {
    setLayout({ wide, pages })
    setTurn(null)
    setLoading(false)
  }

  useEffect(() => {
    mounted.current = true
    const cancelPending = () => { generation.current++ }
    return () => { mounted.current = false; cancelPending() }
  }, [])

  useEffect(() => {
    const urls = pages.slice(Math.max(0, anchor - 4), anchor + 6).map(source).filter((url): url is string => Boolean(url))
    images.current.retain(urls)
    for (const url of urls) void images.current.prepare(url).catch(() => {})
  }, [anchor, pages])

  useEffect(() => {
    generation.current++
    busy.current = false
  }, [wide, pages])

  function finishTurn() {
    if (!turn) return
    setPage(turn.to); setTurn(null); busy.current = false
  }

  async function navigate(direction: 1 | -1) {
    const target = turnBook(anchor, pages.length, wide, direction)
    if (busy.current || target === anchor || zoomOpen || window.getSelection()?.toString()) return
    const request = ++generation.current
    busy.current = true; setImageError(false)
    try {
      const urls = [...new Set([...bookPages(anchor, pages.length, wide), ...bookPages(target, pages.length, wide)])].map(index => source(pages[index]))
      if (urls.some(url => !url)) throw new Error('Missing page')
      if (!urls.every(url => images.current.get(url))) {
        setLoading(true)
        await Promise.all(urls.map(url => images.current.prepare(url!)))
      }
      if (!mounted.current || request !== generation.current) return
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        setPage(target); busy.current = false
      } else {
        const faces = bookTurnFaces(anchor, target, pages.length, wide)
        setTurn({ from: anchor, to: target, direction,
          front: images.current.get(source(pages[faces.front])),
          back: images.current.get(source(pages[faces.back])),
        })
      }
    } catch {
      if (mounted.current && request === generation.current) { setImageError(true); busy.current = false }
    } finally { if (mounted.current && request === generation.current) setLoading(false) }
  }

  const swipe = useSwipe(dir => { void navigate(dir) })

  // Arabic binding is intentionally preserved in both UI languages.
  const next = turn?.direction === 1
  const faces = turn ? bookTurnFaces(turn.from, turn.to, pages.length, wide) : null
  const left = faces?.left ?? (anchor + 1 < pages.length ? anchor + 1 : -1)
  const right = faces?.right ?? anchor

  function pageImage(index: number, decorative = false, original = false) {
    if (index < 0 || !pages[index]) return <span className="pdf-book-endpaper" aria-hidden="true" />
    if (!original) return <BookPageSurface src={source(pages[index])}
      alt={decorative ? '' : `${tr('صفحة', 'Page')} ${index + 1} — ${pages[index].title}`}
      onSize={index === anchor ? ratio => { if (Number.isFinite(ratio) && ratio > 0) setPageRatio(ratio) } : undefined}
      onError={() => setImageError(true)} />
    return <img src={original ? pages[index].image?.original || source(pages[index]) : source(pages[index])} alt={decorative ? '' : `${tr('صفحة', 'Page')} ${index + 1} — ${pages[index].title}`} draggable={false} onLoad={event => {
      if (!decorative && !original && index === anchor) {
        const image = event.currentTarget
        const ratio = image.naturalWidth / image.naturalHeight
        if (Number.isFinite(ratio) && ratio > 0) setPageRatio(ratio)
      }
    }} onError={() => setImageError(true)} />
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
        <div className="pdf-book-stage">
          {wide && <button className="pdf-book-side-arrow side-prev" disabled={loading || Boolean(turn) || turnBook(anchor,pages.length,true,1) === anchor} onClick={() => void navigate(1)} aria-label={tr('الصفحة التالية', 'Next page')}><ChevronLeft size={32} /></button>}
          <div className={`pdf-book-desk ${wide ? 'is-wide' : 'is-single'}`} style={{ '--book-page-ratio': pageRatio } as CSSProperties}>
            <div className="pdf-book-binding" style={{
              '--left-stack': `${8 + 12 * (1 - anchor / Math.max(1, pages.length - 1))}px`,
              '--right-stack': `${8 + 12 * anchor / Math.max(1, pages.length - 1)}px`,
            } as CSSProperties}>
              <div className="pdf-book-cover" aria-hidden="true" />
              <div className="pdf-paper-stack stack-left" aria-hidden="true">{Array.from({ length: 8 }, (_, index) => <i key={index} style={{ '--sheet': 8 - index } as CSSProperties} />)}</div>
              <div className="pdf-paper-stack stack-right" aria-hidden="true">{Array.from({ length: 8 }, (_, index) => <i key={index} style={{ '--sheet': 8 - index } as CSSProperties} />)}</div>
              <div className={`pdf-book ${turn ? 'is-turning' : ''}`} dir="ltr" tabIndex={0} role="group" aria-label={tr('صفحات الكتالوج؛ السهم الأيسر للتقدم والأيمن للرجوع', 'Catalogue pages; left arrow for next, right arrow for previous')} aria-busy={loading || Boolean(turn)} onKeyDown={e => {
                if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); void navigate(e.key === 'ArrowLeft' ? 1 : -1) }
              }} {...swipe}>
                {wide ? <>
                  <button className="pdf-book-page is-left" disabled={loading || Boolean(turn) || turnBook(anchor,pages.length,true,1) === anchor} onClick={() => void navigate(1)} aria-label={tr('اقلب الصفحة للتالي', 'Turn page forward')}>{pageImage(left)}</button>
                  <button className="pdf-book-page is-right" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('اقلب الصفحة للسابق', 'Turn page backward')}>{pageImage(right)}</button>
                </> : <div className="pdf-book-page single-page">
                  {pageImage(right)}
                  <button className="pdf-book-touch is-left" disabled={loading || Boolean(turn) || anchor === pages.length - 1} onClick={() => void navigate(1)} aria-label={tr('اقلب الصفحة للتالي', 'Turn page forward')} />
                  <button className="pdf-book-touch is-right" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('اقلب الصفحة للسابق', 'Turn page backward')} />
                </div>}
                {turn && <BookTurningLeaf key={`${turn.from}-${turn.to}`} forward={next} wide={wide} front={turn.front} back={turn.back} onFinish={finishTurn} />}
              </div>
            </div>
            <div className="pdf-book-bar" role="toolbar">
              <div className="pdf-book-bar-group">
                <button className="pdf-book-bar-btn" onClick={() => { setZoomPage(anchor); setZoomOpen(true); dialog.current?.showModal() }} aria-label={tr('تكبير', 'Enlarge')}><Expand size={16} /></button>
              </div>
              <span className="pdf-book-bar-pages" role="status" aria-live="polite" dir="ltr">
                {wide ? `${visible[0] + 1} – ${visible[visible.length - 1] + 1}` : `${anchor + 1}`} / {pages.length}
              </span>
              <div className="pdf-book-bar-group">
                {!wide && <>
                  <button className="pdf-book-bar-btn" disabled={loading || Boolean(turn) || anchor === pages.length - 1} onClick={() => void navigate(1)} aria-label={tr('الصفحة التالية', 'Next page')}><ChevronLeft size={18} /></button>
                  <button className="pdf-book-bar-btn" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('الصفحة السابقة', 'Previous page')}><ChevronRight size={18} /></button>
                </>}
                <div className="pdf-book-bar-index">
                  <List size={16} />
                  <span>{tr('الفهرس', 'Index')}</span>
                  <Select aria-label={tr('انتقل إلى صفحة', 'Go to page')} value={anchor} disabled={loading || Boolean(turn)} onChange={e => { setPage(Number(e.target.value)); setImageError(false) }}>
                    {pages.map((item, index) => <option key={item.id} value={index}>{index + 1} — {item.title}</option>)}
                  </Select>
                </div>
              </div>
            </div>
            {loading && <p role="status" className="pdf-book-status">{tr('جارٍ تجهيز الصفحة…', 'Preparing the page…')}</p>}
            {imageError && <p role="alert" className="pdf-book-status">{tr('تعذّر تحميل إحدى الصفحات.', 'A page could not load.')}</p>}
          </div>
          {wide && <button className="pdf-book-side-arrow side-next" disabled={loading || Boolean(turn) || anchor === 0} onClick={() => void navigate(-1)} aria-label={tr('الصفحة السابقة', 'Previous page')}><ChevronRight size={32} /></button>}
        </div>
        <details className="pdf-book-transcript"><summary>{tr('قراءة نص الصفحات المعروضة', 'Read the displayed pages as text')}</summary>{visible.map(index => <section key={index} dir="rtl"><h2>{pages[index].title}</h2><p>{pages[index].subtitle}</p></section>)}</details>
      </>}
    <dialog className="pdf-book-dialog" ref={dialog} onClose={() => setZoomOpen(false)} onClick={e => { if (e.target === e.currentTarget) dialog.current?.close() }}>
      <div className="pdf-book-dialog-tools"><label>{tr('الصفحة', 'Page')} <select value={zoomPage} onChange={e => setZoomPage(Number(e.target.value))}>{pages.map((p,i) => <option value={i} key={p.id}>{i+1}</option>)}</select></label><button autoFocus onClick={() => dialog.current?.close()} aria-label={tr('إغلاق التكبير', 'Close enlarged page')}><X /></button></div>
      {zoomOpen && pageImage(zoomPage, false, true)}
    </dialog>
  </main>
}
