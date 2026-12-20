import type { CSSProperties } from 'react'
import { crystalCardAsset } from '@/lib/crystalCardAssets'

/** Shared crystal photography for storefront cards, details and thumbnails. */
export function CrystalCardMedia({ source, alt, className = 'kc-card-media', loading = 'lazy' }: {
  source: string
  alt: string
  className?: string
  loading?: 'eager' | 'lazy'
}) {
  const asset = crystalCardAsset(source)
  return (
    <div
      className={className}
      data-product-stage="crystal"
      data-stage-ready={asset ? 'true' : undefined}
      data-stage-composite={asset?.composite ? 'true' : undefined}
      style={
        asset?.shadow
          ? ({ '--product-contact-shadow': `url("${asset.shadow}")` } as CSSProperties)
          : undefined
      }
    >
      <img src={asset?.src ?? source} alt={alt} loading={loading} />
    </div>
  )
}
