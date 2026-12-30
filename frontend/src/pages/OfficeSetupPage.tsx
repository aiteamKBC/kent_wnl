import { Link } from 'react-router-dom'
import { useState } from 'react'
import { Camera } from 'lucide-react'
import { BackButton } from '@/components/layout/BackButton'
import { useProducts, useSettings } from '@/lib/queries'
import { SETS_TYPE } from '@/lib/sets'
import { lp, useLang } from '@/lib/useLang'
import { CatalogImage } from '@/components/product/CatalogImage'
import { setImage } from '@/lib/shop'
import { studioImageUrl } from '@/lib/studioImages'
import { formatPrice } from '@/lib/format'

export default function OfficeSetupPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => lang === 'ar' ? ar : en
  const [page, setPage] = useState(1)
  const sets = useProducts({ type: SETS_TYPE, groupColors: true, sort: 'position', page, pageSize: 24 })
  const settings = useSettings()
  const available = settings.data?.site.features?.try_on
  return (
    <div className="container-k pb-24 pt-28 lg:pt-32">
      <BackButton fallback="" />
      <header className="mb-8 max-w-2xl">
        <h1>{tr('اختاري طقمك أولًا', 'Choose your desk set first')}</h1>
        <p className="mt-4">{tr('اختاري الطقم الذي تريدين تجربته، ثم التقطي صورة لمكتبك أو ارفعي صورة موجودة. بعد تحديد زوايا المكتب وعرضه، نجهّز معاينة للطقم عليه.', 'Choose a set, then take or upload a desk photo. Mark the desk corners and enter its width to create a preview of the set on your desk.')}</p>
      </header>
      {sets.isPending && <p role="status">{tr('جارٍ تحميل الأطقم…', 'Loading sets…')}</p>}
      {sets.isError && <button className="k-btn k-btn-outline" onClick={() => void sets.refetch()}>{tr('تعذر التحميل — حاولي مرة أخرى', 'Unable to load — try again')}</button>}
      {settings.isSuccess && !available && <p className="mb-6 text-fg-muted" role="status">{tr('اختاري من الأطقم أدناه. تركيب الطقم على صورة المكتب غير متاح حاليًا، لكن يمكنك عرض تفاصيل الطقم وألوانه.', 'Choose from the sets below. Desk-photo rendering is currently unavailable, but you can view each set and its colors.')}</p>}
      {sets.isSuccess && <>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sets.data.results.map((set) => {
            const image = setImage(set)
            return <Link key={set.slug} className="office-set-card flex min-w-0 flex-col overflow-hidden rounded-lg border border-line bg-surface focus-visible:outline focus-visible:outline-2 focus-visible:outline-gold" to={lp(lang, `/products/${set.slug}?tryon=1`)}>
              {image ? <CatalogImage data-product-studio="true" src={studioImageUrl(image.renditions.card ?? image.src)} alt={set.name} loading="lazy" className="aspect-[4/3] w-full object-contain" /> : <div className="flex aspect-[4/3] items-center justify-center"><Camera size={40} aria-hidden="true" /></div>}
              <div className="flex flex-1 flex-col gap-3 p-4">
                <h2 className="product-card-name">{set.name}</h2>
                <p>{set.price === null ? tr('السعر عند الطلب', 'Price on request') : formatPrice(set.price, lang)}</p>
                <span className="k-btn k-btn-outline mt-auto"><Camera size={20} aria-hidden="true" />{tr('اختيار هذا الطقم', 'Choose this set')}</span>
              </div>
            </Link>
          })}
        </div>
        {!sets.data.results.length && <p>{tr('لا توجد أطقم منشورة حاليًا.', 'No sets are currently published.')}</p>}
        <nav className="mt-6 flex flex-wrap gap-3" aria-label={tr('صفحات الأطقم', 'Set pages')}>
          {page > 1 && <button className="k-btn k-btn-outline" onClick={() => setPage(page - 1)}>{tr('السابق', 'Previous')}</button>}
          {sets.data.next && <button className="k-btn k-btn-outline" onClick={() => setPage(page + 1)}>{tr('التالي', 'Next')}</button>}
        </nav>
      </>}
    </div>
  )
}
