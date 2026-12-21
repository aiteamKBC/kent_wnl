import { Menu, PackageCheck, Search, ShoppingBag, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useLocation } from 'react-router-dom'
import { cx } from '@/lib/format'
import { lp, useLang } from '@/lib/useLang'
import { cartCount, useCart } from '@/stores/cart'
import { useQuote } from '@/stores/quote'
import { LangSwitch } from './LangSwitch'
import { ThemeToggle } from './ThemeToggle'
import { Wordmark } from './Wordmark'
import { useHomeContent } from '@/lib/homeContent'
import { useProduct } from '@/lib/queries'
import { ReadingToggle } from './ReadingToggle'
import { ViewSwitch } from './ViewSwitch'

/** One word per section; it turns gold and underlined on hover and while that section is open. */
type NavItem = {
  id: string
  label: string
  to: string
  /** Paths (after /ar or /en) that belong to this section; none = the home page only. */
  section?: string[]
}

export function Header({ home = false }: { home?: boolean }) {
  const { block, url } = useHomeContent()
  const { t } = useTranslation()
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const openQuote = useQuote((s) => s.openQuote)
  const defaultItems: NavItem[] = [
    { id: 'home', label: t('nav.home'), to: lp(lang) },
    {
      id: 'sets',
      label: t('nav.sets'),
      to: lp(lang) + '#home-sets',
      section: ['/sets', '/collections'],
    },
    {
      id: 'pieces',
      label: t('nav.byPiece'),
      to: lp(lang) + '#home-pieces',
      section: ['/products'],
    },
    {
      // Jumps to the catalogue section on the home page (KentHomePage, id="home-catalogue").
      id: 'catalogue',
      label: tr('الكتالوج', 'Catalogue'),
      to: lp(lang) + '#home-catalogue',
      section: [],
    },
    { id: 'crystal', label: tr('الكريستال', 'Crystal'), to: lp(lang) + '#home-crystal', section: ['/crystal'] },
    // Services stay in the services band, corporate banner and footer (spec §7), not the top nav.
    { id: 'about', label: t('nav.about'), to: lp(lang, '/about'), section: ['/about'] },
    { id: 'contact', label: t('nav.contact'), to: lp(lang, '/contact'), section: ['/contact'] },
  ]
  const count = useCart((s) => cartCount(s.lines))
  const { pathname, search, hash } = useLocation()
  const [menu, setMenu] = useState(false)
  const menuButton = useRef<HTMLButtonElement>(null)
  const menuDialog = useRef<HTMLDialogElement>(null)
  function closeMenu() {
    setMenu(false)
    menuButton.current?.focus({ preventScroll: true })
  }
  // Once the page moves, the bar (which follows the visitor on every page) gets a solid
  // background so it stays readable over the content beneath it.
  const [scrolled, setScrolled] = useState(() => typeof window !== 'undefined' && window.scrollY > 8)
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])
  const route = pathname + search + hash
  const [menuPath, setMenuPath] = useState(route)
  if (menuPath !== route) {
    setMenuPath(route)
    setMenu(false)
  }
  useEffect(() => {
    if (!menu) return
    const previous = document.body.style.overflow
    const previousRoot = document.documentElement.style.overflow
    document.body.style.overflow = 'hidden'
    document.documentElement.style.overflow = 'hidden'
    menuDialog.current?.showModal()
    menuDialog.current?.querySelector<HTMLButtonElement>('.site-menu-close')?.focus({ preventScroll: true })
    const desktop = window.matchMedia('(min-width: 1280px)')
    const closeOnDesktop = () => {
      if (desktop.matches) setMenu(false)
    }
    desktop.addEventListener('change', closeOnDesktop)
    return () => {
      document.body.style.overflow = previous
      document.documentElement.style.overflow = previousRoot
      desktop.removeEventListener('change', closeOnDesktop)
    }
  }, [menu])
  // Path without the language prefix, e.g. "/collections/filora".
  const homeSectionLink = (to: string) => {
    const path = to.replace(/^\/(ar|en)(?=\/|$)/, '').replace(/\/$/, '')
    const targets: Record<string, string> = { '/sets': 'home-sets', '/products': 'home-pieces', '/catalogue': 'home-catalogue', '/crystal': 'home-crystal' }
    return targets[path] ? `${lp(lang)}#${targets[path]}` : to
  }
  const customNav = block('navigation')
  const items: NavItem[] = customNav?.items.length
    ? customNav.items
        .filter((i) => i.visible)
        .map((i) => ({
          id: String(i.id),
          label: i.title,
          to: homeSectionLink(url(i.url, lp(lang))),
          section: [i.url],
        }))
    : defaultItems
  const current = pathname.replace(/^\/(ar|en)(?=\/|$)/, '') || '/'
  // A full-set detail page lives at /products/{slug}, the same path space as a single piece.
  // We read the current product (shared react-query cache, no extra request) so the bar can tell
  // a set apart: on a set it lights "الأطقم", never "القطع".
  const detailSlug = current.match(/^\/products\/([^/]+)$/)?.[1]
  const { data: detailProduct } = useProduct(detailSlug)
  const onSetDetail = Boolean(detailSlug) && detailProduct?.is_full_set === true
  const inSection = (item: NavItem) => {
    if (current === '/' && hash) return item.to.endsWith(hash)
    if (onSetDetail && item.section) {
      // The set belongs to the Sets section, not Pieces, though both share /products.
      if (item.section.includes('/sets')) return true
      if (item.section.includes('/products')) return false
    }
    return item.section
      ? item.section.some((path) => current === path || current.startsWith(path + '/'))
      : current === '/'
  }
  function navigation() {
    return items.map((item) => {
      const active = inSection(item)
      return (
        <li key={item.id} className="site-nav-item">
          <Link
            to={item.to}
            className={cx('site-nav-link', active && 'is-active')}
            aria-current={active ? 'true' : undefined}
            onClick={() => setMenu(false)}
          >
            {item.label}
          </Link>
        </li>
      )
    })
  }
  function requestQuote() {
    setMenu(false)
    if (customNav?.button_url) {
      window.location.assign(url(customNav.button_url, lp(lang, '/contact')))
      return
    }
    openQuote({ source: 'header' })
  }
  if (customNav?.visible === false) return null
  return (
    <header
      className={cx(
        'site-header fixed inset-x-0 top-0 z-40',
        home && 'site-header-home',
        menu && 'is-menu-open',
        scrolled && 'is-scrolled',
      )}
    >
      <div className="site-header-inner">
        {customNav?.image ? (
          <Link to={lp(lang)} className="site-header-logo">
            <img src={customNav.image} alt={tr('كنت فاين تاتش', 'Kent Fine Touch')} />
          </Link>
        ) : (
          <Wordmark className="site-header-logo" />
        )}
        <span className="site-header-rule site-brand-rule" aria-hidden="true" />
        <nav aria-label={t('nav.main')} className="site-desktop-nav">
          <ul>{navigation()}</ul>
        </nav>
        <div className="site-header-actions">
          <Link
            to={lp(lang, '/orders')}
            className="site-icon-button site-orders-icon"
            title={tr('طلباتي — متابعة الطلبات', 'My orders — track orders')}
            aria-label={tr('طلباتي — متابعة الطلبات', 'My orders — track orders')}
            aria-current={current === '/orders' ? 'page' : undefined}
          >
            <PackageCheck size={22} strokeWidth={1.4} />
          </Link>
          <Link
            to={lp(lang, '/cart')}
            className="site-icon-button"
            aria-label={count ? t('nav.cartCount', { count }) : t('nav.cart')}
          >
            <ShoppingBag size={22} strokeWidth={1.4} />
            {count > 0 && (
              <span className="cart-badge num" aria-hidden="true">
                {count}
              </span>
            )}
          </Link>
          <Link
            to={lp(lang, '/products')}
            className="site-icon-button site-search-icon"
            aria-label={t('nav.search')}
          >
            <Search size={23} strokeWidth={1.4} />
          </Link>
          <ThemeToggle className="site-theme-toggle" />
          <LangSwitch className="site-language-switch" />
          <ViewSwitch className="site-view-switch" />
          <span className="site-header-rule site-action-rule" aria-hidden="true" />
          <button
            type="button"
            className="site-quote-btn site-desktop-quote"
            onClick={requestQuote}
          >
            {customNav?.button_text || t('cta.requestQuote')}
          </button>
          <button
            ref={menuButton}
            type="button"
            className="site-icon-button site-menu-toggle"
            aria-expanded={menu}
            aria-controls="mobile-menu"
            aria-label={t('nav.menu')}
            onClick={() => setMenu(!menu)}
          >
            <Menu size={22} strokeWidth={1.4} />
          </button>
        </div>
      </div>
      {menu && (
        <dialog
          ref={menuDialog}
          id="mobile-menu"
          className="site-menu-dialog"
          aria-label={t('nav.main')}
          onCancel={(event) => { event.preventDefault(); closeMenu() }}
          onClick={(event) => { if (event.target === event.currentTarget) closeMenu() }}
          onKeyDown={(event) => {
            if (event.key !== 'Tab') return
            const controls = Array.from(event.currentTarget.querySelectorAll<HTMLElement>(
              'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex="0"]',
            )).filter((element) => element.getClientRects().length > 0)
            const first = controls[0]
            const last = controls[controls.length - 1]
            if (event.shiftKey && document.activeElement === first) {
              event.preventDefault()
              last?.focus()
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault()
              first?.focus()
            }
          }}
        >
        <div className="site-mobile-menu">
          <div className="site-mobile-menu-heading">
            <strong>{t('nav.menu')}</strong>
            <button type="button" className="site-icon-button site-menu-close" aria-label={t('nav.close')} onClick={closeMenu} autoFocus>
              <X size={22} strokeWidth={1.4} />
            </button>
          </div>
          <nav aria-label={t('nav.main')}>
            <ul>
              {navigation()}
              <li className="site-menu-orders"><Link className="site-nav-link" to={lp(lang, '/orders')} onClick={() => setMenu(false)}><PackageCheck size={20} aria-hidden="true" /> {tr('طلباتي', 'My orders')}</Link></li>
            </ul>
            <div className="site-mobile-tools">
              <Link
                to={lp(lang, '/products')}
                className="site-nav-link"
                onClick={() => setMenu(false)}
              >
                <Search size={22} strokeWidth={1.4} aria-hidden="true" />
                {t('nav.search')}
              </Link>
              <ThemeToggle />
              <ViewSwitch />
            </div>
            <ReadingToggle />
            <button type="button" className="site-quote-btn" onClick={requestQuote}>
              {t('cta.requestQuote')}
            </button>
          </nav>
        </div>
        </dialog>
      )}
    </header>
  )
}
