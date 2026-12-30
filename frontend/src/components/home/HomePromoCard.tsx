import { studioImageUrl } from '@/lib/studioImages'
import kardianPhoto from '@/assets/product-cutouts/kardian-dimentio-set-studio-v1.webp'
import trustOlivePhoto from '@/assets/product-cutouts/trust-olive-promo-4834ae7a.webp'
import { ArrowLeft, ArrowRight, Play } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useHomeContent } from '@/lib/homeContent'
import { setImage, setTitle } from '@/lib/shop'
import type { ProductTile, SettingsPayload } from '@/lib/types'
import { lp, useLang } from '@/lib/useLang'
import '@/styles/home-promo-card.css'

/** One connected card; kept mounted during the film so its photograph is ready on reveal. */
export function HomePromoCard({
  lead,
  corporate,
  hidden,
  onReplay,
  preferProductDetails = false,
}: {
  lead?: ProductTile
  corporate?: NonNullable<SettingsPayload['home']>['corporate']
  hidden: boolean
  onReplay: () => void
  preferProductDetails?: boolean
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const { block, url } = useHomeContent()
  const section = block('promos')
  const items = section?.items.filter((item) => item.visible) ?? []
  const featured = items[0]
  const institution = items[1]
  const picture = lead ? setImage(lead) : null
  const productImage = picture?.renditions.large || picture?.src
  const image = preferProductDetails ? productImage : featured?.image || section?.image || productImage
  const studioImage = studioImageUrl(image)
  const isKardian = lead?.slug === 'kardian-dimentio-set'
  // Match the reviewed photograph, not the product slug: admin replacements stay intact.
  const isReviewedOlive = /\/(?:renditions\/)?products\/reference-20261227\/4834ae7ac36238db589954530c056ccd(?=[./])/.test(image ?? '')
  // Use the reviewed raster directly here; the shared SVG frame embeds its own images.
  const promoImage = isReviewedOlive ? trustOlivePhoto : isKardian && (!image || studioImage !== image) ? kardianPhoto : studioImage
  const showCorporate = corporate?.show !== false
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  return (
    <article
      hidden={hidden}
      className={`kh-promo-card${showCorporate ? '' : 'kh-promo-card-product-only'}`}
    >
      <div className="kh-promo-card-photo">
        {promoImage && (
          <img
            key={promoImage}
            src={promoImage}
            data-promo-cutout={isReviewedOlive ? 'true' : undefined}
            onError={(event) => {
              const fallback = isKardian ? kardianPhoto : productImage
              if (fallback && event.currentTarget.getAttribute('src') !== fallback) {
                event.currentTarget.removeAttribute('data-promo-cutout')
                event.currentTarget.src = fallback
              }
            }}
            alt={lead?.name ?? featured?.title ?? ''}
            loading="eager"
            decoding="async"
            sizes="(max-width: 640px) 100vw, 55vw"
          />
        )}
      </div>
      <div className="kh-promo-card-feature" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
        <span className="kh-promo-card-badge">
          {section?.eyebrow || tr('جديد كنت', 'New from Kent')}
        </span>
        <h2>
          {(!preferProductDetails && (featured?.title || section?.title)) ||
            (lead ? setTitle(lead, lang) : tr('جديد كنت', 'New from Kent'))}
        </h2>
        <p>
          {(!preferProductDetails && (featured?.body || section?.subtitle)) ||
            lead?.subtitle ||
            tr('طقم جديد، تفاصيل متكاملة.', 'A new set, considered details.')}
        </p>
        <div className="kh-promo-card-actions">
          <Link
            className="kh-promo-card-discover"
            to={url(
              preferProductDetails ? undefined : featured?.url || section?.button_url,
              lp(lang, lead ? `/products/${lead.slug}` : '/sets'),
            )}
          >
            <span>{section?.button_text || tr('اكتشف الطقم', 'Discover the set')}</span>
            <Arrow size={23} aria-hidden="true" />
          </Link>
          <button type="button" className="kh-promo-card-replay" onClick={onReplay}>
            <span className="kh-promo-card-play">
              <Play size={18} fill="currentColor" aria-hidden="true" />
            </span>
            <span>{tr('شاهد حكاية كنت', "Watch Kent's story")}</span>
          </button>
        </div>
      </div>
      {showCorporate && (
        <div className="kh-promo-card-corporate" dir={lang === 'ar' ? 'rtl' : 'ltr'}>
          <h2>
            {institution?.title ||
              corporate?.title ||
              tr('تحتاجون تجهيزًا لجهتكم؟', 'Furnishing your organization?')}
          </h2>
          <p className="sr-only">
            {institution?.body ||
              tr(
                'حلول مكتبية متكاملة للجهات والشركات، بتصميم متناسق وتفاصيل راقية.',
                'Complete desk solutions for organizations, with considered design and refined details.',
              )}
          </p>
          <Link
            className="kh-promo-card-request"
            to={url(institution?.url, lp(lang, '/corporate'))}
          >
            {corporate?.button || tr('طلب مؤسسي', 'Corporate request')}
          </Link>
        </div>
      )}
    </article>
  )
}
