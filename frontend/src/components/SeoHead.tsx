import { useQuery } from '@tanstack/react-query'
import { Helmet } from 'react-helmet-async'
import { useLocation } from 'react-router-dom'
import { apiGet } from '@/lib/api'

type Metadata = {
  title: string
  description: string
  canonical: string
  lang: 'ar' | 'en'
  image: string
  robots: string
  alternates: Partial<Record<'ar' | 'en', string>>
  schema: Array<{
    '@type': string
    aggregateRating?: { ratingValue: number; ratingCount: number }
    review?: Array<{
      author: { name: string }
      reviewRating: { ratingValue: number }
      reviewBody: string
    }>
  }>
}

/** Uses the same resolver as initial server HTML, including admin SEO overrides. */
function useMetadata() {
  const { pathname, search } = useLocation()
  const path = pathname + search
  return useQuery({
    queryKey: ['seo', path],
    queryFn: () => apiGet<Metadata>(`seo/?path=${encodeURIComponent(path)}&reviews=1`),
    staleTime: 30_000,
  }).data
}

export function ProductReviews() {
  const data = useMetadata()
  const product = data?.schema.find(item => item['@type'] === 'Product')
  const rating = product?.aggregateRating
  if (!rating) return null
  const ar = data?.lang === 'ar'
  return (
    <section className="section container-k border-t border-line" aria-labelledby="reviews-title">
      <h2 id="reviews-title" className="t-h2">{ar ? 'تقييمات المنتج' : 'Product ratings'}</h2>
      <p className="my-4">
        <bdi>{rating.ratingValue} / 5</bdi> · {ar ? 'عدد التقييمات' : 'Ratings'} ({rating.ratingCount})
      </p>
      {product?.review?.map((review, index) => (
        <article key={index} className="border-t border-line py-4">
          <strong><bdi>{review.author.name}</bdi></strong> · <bdi>{review.reviewRating.ratingValue} / 5</bdi>
          <p dir="auto" className="mt-2 whitespace-pre-line break-words">{review.reviewBody}</p>
        </article>
      ))}
    </section>
  )
}

export function SeoHead() {
  const data = useMetadata()
  if (!data) return null
  const json = JSON.stringify(data.schema).replace(/</g, '\\u003c')
  return (
    <Helmet>
      <title>{data.title}</title>
      <meta name="description" content={data.description} />
      <meta name="robots" content={data.robots} />
      <link rel="canonical" href={data.canonical} />
      {Object.entries(data.alternates).map(([code, href]) => (
        <link key={code} rel="alternate" hrefLang={code} href={href} />
      ))}
      {data.alternates.ar && (
        <link rel="alternate" hrefLang="x-default" href={data.alternates.ar} />
      )}
      <meta property="og:type" content="website" />
      <meta
        property="og:site_name"
        content={data.lang === 'ar' ? 'كنت فاين تاتش' : 'Kent Fine Touch'}
      />
      <meta property="og:title" content={data.title} />
      <meta property="og:description" content={data.description} />
      <meta property="og:url" content={data.canonical} />
      <meta property="og:locale" content={data.lang === 'ar' ? 'ar_EG' : 'en_US'} />
      <meta property="og:locale:alternate" content={data.lang === 'ar' ? 'en_US' : 'ar_EG'} />
      <meta name="twitter:card" content={data.image ? 'summary_large_image' : 'summary'} />
      <meta name="twitter:title" content={data.title} />
      <meta name="twitter:description" content={data.description} />
      {data.image && <meta property="og:image" content={data.image} />}
      {data.image && <meta name="twitter:image" content={data.image} />}
      <script type="application/ld+json">{json}</script>
    </Helmet>
  )
}
