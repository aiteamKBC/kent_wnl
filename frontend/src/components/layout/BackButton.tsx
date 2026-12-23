import { ArrowLeft, ArrowRight } from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { lp, useLang } from '@/lib/useLang'
import { pageOf } from '@/lib/navTrail'

/** Stable parent routes, independent of colour, filter and personalization history. */
function parentOf(page: string): string {
  if (page === '/checkout') return '/cart'
  if (page.startsWith('/checkout/')) return ''
  if (page.startsWith('/legal/')) return ''
  const parent = page.replace(/\/[^/]+$/, '')
  return parent === page ? '' : parent
}

/** A contextual parent can be supplied by set details and personalization. */
export function BackButton({ fallback, label, sticky = false }: { fallback?: string; label?: string; sticky?: boolean }) {
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const lang = useLang()
  const Arrow = lang === 'ar' ? ArrowRight : ArrowLeft

  function goBack() {
    navigate(lp(lang, fallback ?? parentOf(pageOf(pathname))), { replace: true })
  }

  return (
    <button type="button" className={`page-back-button${sticky ? ' is-sticky' : ''}`} onClick={goBack}>
      <Arrow size={18} strokeWidth={1.6} aria-hidden="true" />
      <span>{label ?? (lang === 'ar' ? 'رجوع' : 'Back')}</span>
    </button>
  )
}
