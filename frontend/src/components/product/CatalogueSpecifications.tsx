import type { Lang } from '@/lib/i18n-config'

/** Render saved PDF copy verbatim, one paragraph per bullet. */
export function CatalogueSpecifications({ materials, description }: {
  materials: string; description: string; lang: Lang
}) {
  const lines = (description || materials).split(/\r?\n/).map(line => line.trim()).filter(Boolean)
  if (!lines.length) return null
  return <div className="set-detail-lead catalogue-specifications">
    <ul>{lines.map((line, index) => <li key={index}>{line}</li>)}</ul>
  </div>
}
