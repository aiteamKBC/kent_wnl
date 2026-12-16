import { stageAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import { Link, useSearchParams } from 'react-router-dom'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { BackButton } from '@/components/layout/BackButton'
import { useCrystalProducts } from '@/lib/crystal'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/crystal.css'

export default function CrystalPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { data: productsData = [], isPending, isError, refetch } = useCrystalProducts()
  const [params, setParams] = useSearchParams()
  const filter = ['gold', 'silver'].includes(params.get('color') ?? '') ? params.get('color')! : 'all'
  const filtered = productsData.filter(p => filter === 'all' || p.color === filter)
  const pageCount = Math.max(1, Math.ceil(filtered.length / 6))
  const page = Math.min(pageCount, Math.max(1, Math.floor(Number(params.get('page'))) || 1))
  const products = filtered.slice((page - 1) * 6, page * 6)
  const Previous = lang === 'ar' ? ChevronRight : ChevronLeft
  const Next = lang === 'ar' ? ChevronLeft : ChevronRight
  const goToPage = (value: number) => {
    const next = new URLSearchParams(params)
    next.set('page', String(value))
    setParams(next, { preventScrollReset: true })
  }
  return (
    <div className="kc-page container-k">
      <div className="kc-top">
        <div className="kc-nav">
          <BackButton />
          <nav className="kc-crumb" aria-label={tr('مسار التصفح', 'Breadcrumb')}>
            <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
            <Next size={14} aria-hidden="true" />
            <span aria-current="page">{tr('كريستال كنت', 'Kent Crystal')}</span>
          </nav>
        </div>
        <div className="kc-heading">
          <h1>{tr('كريستال كنت', 'Kent Crystal')}</h1>
          <p>{tr('ساعات كريستال مع حوامل أقلام وبطاقات، بتصميم أنيق يضيف لمسة راقية لمكتبكم.', 'Crystal clocks with pen and card holders, elegant designs that add a refined touch to your desk.')}</p>
        </div>
      </div>
      <div className="kc-filters">
        {(['all', 'gold', 'silver'] as const).map(f => (
          <button key={f} type="button" className={`kc-filter${filter === f ? ' is-active' : ''}`}
            aria-pressed={filter === f} onClick={() => setParams(f === 'all' ? {} : { color: f }, { preventScrollReset: true })}>
            {f === 'all' ? tr('الكل', 'All') : f === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}
          </button>
        ))}
      </div>
      {isError && <p role="alert">{tr('تعذر تحميل القطع.', 'Unable to load pieces.')} <button onClick={() => void refetch()}>{tr('إعادة المحاولة', 'Retry')}</button></p>}
      {!isPending && !isError && !productsData.length && <p role="status">{tr('لا توجد قطع متاحة حاليًا.', 'No pieces are currently available.')}</p>}
      <div className="kc-grid" aria-live="polite" aria-busy={isPending}>
        {products.map(product => (
          <Link className="kc-card" key={product.slug} to={lp(lang, `/crystal/${product.slug}`)}>
            <div className="kc-card-media" {...stageAttributes('crystal', product.cover)}><img src={studioImageUrl(product.cover)} alt={product.name[lang]} loading="lazy" /></div>
            <div className="kc-card-body">
              <h3>{product.name[lang]}</h3>
              <p>{product.description[lang]}</p>
              <div className="kc-card-meta">
                <span className={`kc-color-tag kc-${product.color}`}>{product.color === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}</span>
                <span>{product.price === null ? tr('السعر عند الطلب', 'Price on request') : `${product.price.toLocaleString(lang)} ${tr('ج.م.', 'EGP')}`}</span>
              </div>
              <span className="kc-details-link">{tr('عرض التفاصيل', 'View details')} <Next size={16} /></span>
            </div>
          </Link>
        ))}
        {Array.from({ length: 6 - products.length }, (_, i) => <span key={i} className="kc-card kc-empty-slot" aria-hidden="true" />)}
      </div>
      <nav className="kc-pagination" aria-label={tr('صفحات الكريستال', 'Crystal pages')}>
        <button type="button" disabled={page <= 1} onClick={() => goToPage(page - 1)}><Previous size={18} />{tr('السابق', 'Previous')}</button>
        <span role="status">{tr(`صفحة ${page} من ${pageCount} · ${filtered.length} قطعة`, `Page ${page} of ${pageCount} · ${filtered.length} pieces`)}</span>
        <button type="button" disabled={page >= pageCount} onClick={() => goToPage(page + 1)}>{tr('التالي', 'Next')}<Next size={18} /></button>
      </nav>
    </div>
  )
}
