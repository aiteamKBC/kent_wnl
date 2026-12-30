import { useRef, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { apiGet } from './api'
import { useLang } from './useLang'
import type { ProductDetail } from './types'

/** Keep the current image/data visible while a colour loads; latest click wins. */
export function useInlineColor(owner: string | undefined) {
  const lang = useLang()
  const client = useQueryClient()
  const sequence = useRef(0)
  const [value, setValue] = useState<{ owner: string | undefined; product: ProductDetail; finish: string } | null>(null)
  const [status, setStatus] = useState<{ owner: string | undefined; busy: boolean; error: boolean } | null>(null)
  const reset = () => { sequence.current++; setValue(null); setStatus(null) }
  async function select(slug: string, finish: string) {
    const request = ++sequence.current
    setStatus({ owner, busy: true, error: false })
    try {
      const product = client.getQueryData<ProductDetail>(['product', slug, lang]) ?? await client.fetchQuery({
        queryKey: ['product-color', slug, lang],
        queryFn: () => apiGet<ProductDetail>(`products/${slug}/?inline_color=1`, lang),
        staleTime: 5 * 60 * 1000,
      })
      if (!product) throw new Error('Color product unavailable')
      if (request !== sequence.current) return
      setValue({ owner, product, finish })
      setStatus({ owner, busy: false, error: false })
      return { product, finish }
    } catch {
      if (request === sequence.current) setStatus({ owner, busy: false, error: true })
    }
  }
  return { selected: value?.owner === owner ? value : null, busy: Boolean(status && status.owner === owner && status.busy), error: Boolean(status && status.owner === owner && status.error), select, reset }
}
