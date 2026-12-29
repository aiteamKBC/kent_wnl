import { materialPhotoForTitle } from '@/lib/materialPhotos'
import { CatalogImage } from '@/components/product/CatalogImage'
import { HomeStudioImage } from './HomeStudioImage'
import { categoryImageUrl } from '@/lib/categoryImageUrl'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, ArrowRight, PenLine } from 'lucide-react'
import { lp, useLang } from '@/lib/useLang'
import { useHomeContent } from '@/lib/homeContent'

export function HomeItems({ blockKey, children }: { blockKey: string; children: ReactNode }) {
  const { block, url } = useHomeContent()
  const lang = useLang()
  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight
  const items = block(blockKey)?.items
  if (!items?.length) return <>{children}</>
  return (
    <>
      {items
        .filter((i) => i.visible)
        .map((i, index) => {
          const itemImage = i.image || (blockKey === 'materials' ? materialPhotoForTitle(i.title) : undefined)
          const picture = itemImage && (blockKey === 'categories'
            ? <HomeStudioImage source={itemImage} src={categoryImageUrl(itemImage)} alt="" loading="lazy" />
            : <CatalogImage source={itemImage} src={itemImage} alt="" loading="lazy" />)
          const officeSetup = blockKey === 'services' && /تجهيز\s*المكاتب|office[\s-]*fit[\s-]*out/i.test(i.title)
          const link = officeSetup ? lp(lang, '/office-setup') : url(i.url, '#')
          if (blockKey === 'services')
            return (
              <li key={i.id}>
                <Link to={link}>
                  <PenLine size={30} />
                  {i.title}
                </Link>
              </li>
            )
          if (blockKey === 'categories')
            return (
              <li key={i.id}>
                <Link to={link}>
                  {picture}
                  <span className="kh-category-caption"><strong>{i.title}</strong><Arrow size={20} aria-hidden="true" /></span>
                </Link>
              </li>
            )
          if (blockKey === 'promos')
            return (
              <article key={i.id} className={`kh-promo ${index === 0 ? 'kh-new' : 'kh-corporate'}`}>
                <div>
                  <h2>{i.title}</h2>
                  <p>{i.body}</p>
                  <Link className="kh-text-link" to={link}>
                    {block(blockKey)?.button_text || i.title} ←
                  </Link>
                </div>
                {index === 0 && i.image ? (
                  <span className="kh-new-media">{picture}</span>
                ) : (
                  picture
                )}
              </article>
            )
          return (
            <article key={i.id}>
              {picture}
              <h3>{i.title}</h3>
              <p>{i.body}</p>
            </article>
          )
        })}
    </>
  )
}
