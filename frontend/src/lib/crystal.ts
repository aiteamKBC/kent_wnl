import { useQuery } from '@tanstack/react-query'
import { apiGet } from './api'
import { useLang } from './useLang'

export interface CrystalProduct {
  slug: string
  name: { ar: string; en: string }
  description: { ar: string; en: string }
  color: 'gold' | 'silver'
  images: string[]
  cover: string
  price: number | null
  model_3d?: string | null
  featured?: boolean
  show_price?: boolean
  is_purchasable?: boolean
  in_stock?: boolean
  stock_left?: number | null
  dimensions?: { ar: string; en: string }
  materials?: { ar: string; en: string }
  care?: { ar: string; en: string }
  seo?: { title: { ar: string; en: string }; description: { ar: string; en: string } }
}

export function useCrystalProducts() {
  const lang = useLang()
  return useQuery({
    queryKey: ['crystal', lang],
    queryFn: () => apiGet<CrystalProduct[]>('crystal/', lang, { cache: 'no-store' }),
    staleTime: 30_000,
    refetchOnWindowFocus: 'always',
    refetchInterval: 60_000,
  })
}
