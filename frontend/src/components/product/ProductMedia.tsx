import { useProductAction } from './ActionGate'
import type { ProductActionGroup } from '@/lib/types'
import { Box, Images } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import type { Finish, ProductImage } from '@/lib/types'
import { useLang } from '@/lib/useLang'
import { ModelViewer3D, type Viewer3DProduct } from './ModelViewer3D'

/**
 * Product media: the 3D viewer when the product has a model (with a switch to the photos), the
 * photo gallery otherwise. If the viewer cannot run (old browser, model failed to load), the
 * photos take over and a short line says why.
 */
export type MediaView = '3d' | 'photos'

export function ProductMedia({
  actionGroup = "pieces",
  product,
  finish,
  images,
  gallery,
  view: controlled,
  onViewChange,
  showViewSwitch = true,
}: {
  actionGroup?: ProductActionGroup
  product: Viewer3DProduct
  finish: Finish | null
  images: ProductImage[]
  gallery: ReactNode
  /** Optional: let the page switch the view (e.g. a "View in 3D" button in the side panel). */
  view?: MediaView
  onViewChange?: (view: MediaView) => void
  showViewSwitch?: boolean
}) {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [own, setOwn] = useState<MediaView>('photos')
  const view = controlled ?? own
  const setView = (v: MediaView) => {
    setOwn(v)
    onViewChange?.(v)
  }
  const [failed, setFailed] = useState<string | null>(null)
  const allow3d = useProductAction(actionGroup, "model_3d")
  const has3d = allow3d && !!product.model_3d && failed !== product.model_3d

  if (!has3d)
    return (
      <div>
        {gallery}
        {allow3d && failed && failed === product.model_3d && (
          <div>
          <p className="mt-3 text-sm text-fg-muted" role="status">
            {tr(
              'نعرض الصور الآن. يمكنك إعادة محاولة تحميل العرض ثلاثي الأبعاد.',
              'Photos are shown now. You can retry loading the 3D view.',
            )}
          </p>
          <button type="button" className="btn btn-secondary mt-3" onClick={() => { setFailed(null); setView('3d') }}>
            {tr('إعادة محاولة العرض ثلاثي الأبعاد', 'Retry 3D view')}
          </button>
          </div>
        )}
      </div>
    )

  return (
    <div>
      {showViewSwitch && <div className="media-switch" role="group" aria-label={tr('طريقة العرض', 'View')}>
        <button type="button" aria-pressed={view === '3d'} onClick={() => setView('3d')}>
          <Box size={16} strokeWidth={1.5} aria-hidden="true" />
          {tr('ثلاثي الأبعاد', '3D')}
        </button>
        <button
          type="button"
          aria-pressed={view === 'photos'}
          onClick={() => setView('photos')}
          disabled={!images.length}
        >
          <Images size={16} strokeWidth={1.5} aria-hidden="true" />
          {tr('الصور', 'Photos')}
        </button>
      </div>}
      {view === '3d' ? (
        <ModelViewer3D
          key={product.model_3d}
          product={product}
          finish={finish}
          poster={images[0] ?? null}
          onFail={() => setFailed(product.model_3d ?? null)}
        />
      ) : (
        gallery
      )}
    </div>
  )
}
