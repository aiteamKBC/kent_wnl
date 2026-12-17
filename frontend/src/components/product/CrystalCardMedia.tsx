import type { CSSProperties } from 'react'
import { crystalCardAsset } from '@/lib/crystalCardAssets'

/** Shared card-only presentation; originals and the detail gallery remain untouched. */
export function CrystalCardMedia({ source, alt }: { source: string; alt: string }) {
  const asset = crystalCardAsset(source)
  return (
    <div
      className="kc-card-media"
      data-product-stage="crystal"
      data-stage-ready={asset ? 'true' : undefined}
      data-stage-composite={asset?.composite ? 'true' : undefined}
      style={
        asset?.shadow
          ? ({ '--product-contact-shadow': `url("${asset.shadow}")` } as CSSProperties)
          : undefined
      }
    >
      <img src={asset?.src ?? source} alt={alt} loading="lazy" />
    </div>
  )
}
