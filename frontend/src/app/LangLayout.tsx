import { useSettings } from '@/lib/queries'
import { Suspense, useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { Outlet, ScrollRestoration, useParams, useLocation, useNavigation } from 'react-router-dom'
import { CartDrawer } from '@/components/layout/CartDrawer'
import { CartToast } from '@/components/layout/CartToast'
import { CookieNotice } from '@/components/layout/CookieNotice'
import { Footer } from '@/components/layout/Footer'
import { Header } from '@/components/layout/Header'
import { KentAssistant } from '@/components/layout/KentAssistant'
import { AnnouncementBar } from '@/components/layout/AnnouncementBar'
import { WhatsAppFab } from '@/components/layout/WhatsAppFab'
import { QuoteModalHost } from '@/components/product/QuoteModalHost'
import { ProductImageFilters } from '@/components/product/ProductImageFilters'
import { dirFor, isLang } from '@/lib/i18n-config'
import { useHashScroll } from '@/lib/useHashScroll'
import { useNavTrail } from '@/lib/navTrail'
import NotFoundPage from '@/pages/NotFoundPage'
import { SeoHead } from '@/components/SeoHead'
import { useCart } from '@/stores/cart'
import { cartEvent } from '@/lib/commerceEvents'
import { useRef } from 'react'

/** Validates the locale prefix, keeps <html lang dir> and i18next in sync, renders the shell. */
export function LangLayout() {
  // One polling observer for the shared settings query, across all route consumers.
  useSettings(true)
  useEffect(() => {
    try {
      document.documentElement.classList.toggle(
        'kent-large-reading',
        localStorage.getItem('kent-large-reading') === 'true',
      )
    } catch {
      /* Optional storage. */
    }
  }, [])
  const { lang } = useParams()
  const navigation = useNavigation()
  const { pathname } = useLocation()
  const lastPath = useRef('')
  useEffect(() => {
    if (lastPath.current !== pathname && /^\/(ar|en)\/checkout\/?$/.test(pathname))
      cartEvent('begin_checkout', useCart.getState().lines)
    lastPath.current = pathname
  }, [pathname])
  useEffect(() => useCart.subscribe((next, prev) => {
    if (next.lines === prev.lines) return
    const added = next.lines.map(line => ({
      ...line, qty: line.qty - (prev.lines.find(old => old.key === line.key)?.qty ?? 0),
    })).filter(line => line.qty > 0)
    if (added.length) cartEvent('add_to_cart', added)
  }), [])
  const home = pathname.replace(/\/$/, '') === `/${lang}`
  useEffect(() => {
    document.documentElement.classList.toggle('kent-home-route', home)
    return () => document.documentElement.classList.remove('kent-home-route')
  }, [home])
  const { i18n, t } = useTranslation()
  const valid = isLang(lang)
  useHashScroll()
  useNavTrail()

  useEffect(() => {
    if (!valid) return
    document.documentElement.lang = lang
    document.documentElement.dir = dirFor(lang)
    if (i18n.language !== lang) void i18n.changeLanguage(lang)
  }, [lang, valid, i18n])

  if (!valid) return <NotFoundPage />
  // A full-height column: on short pages <main> grows, so the footer always sits at the bottom.
  return (
    <div className="flex min-h-dvh flex-col">
      <ProductImageFilters />
      <SeoHead />
      <a href="#main" className="sr-only-focusable fixed start-4 top-4 z-[60] bg-surface px-4 py-2">
        {t('nav.skip')}
      </a>
      <AnnouncementBar />
      <Header home={home} />
      {navigation.state === 'loading' && <div role="status" className="fixed bottom-4 start-1/2 z-50 -translate-x-1/2 rounded-lg border border-line bg-surface px-4 py-2 text-text">{lang === 'ar' ? 'جارٍ فتح الصفحة…' : 'Opening page…'}</div>}
      <main id="main" tabIndex={-1} className="kent-store-canvas flex-1 outline-none">
        <Suspense fallback={<div className="min-h-screen" aria-busy="true" />}>
          <Outlet />
        </Suspense>
      </main>
      <Footer />
      <div className="floating-contact-actions">
        <WhatsAppFab />
        <KentAssistant />
      </div>
      <CookieNotice />
      <QuoteModalHost />
      <CartDrawer />
      <CartToast />
      <ScrollRestoration getKey={(location) => location.pathname} />
    </div>
  )
}
