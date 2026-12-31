import { useQuery } from '@tanstack/react-query'
import { apiGet } from './api'
export type ConsumerPolicy = {
  version: string
  days: number
  inspection: boolean
  body_ar: string
  body_en: string
}
export function useConsumerPolicy() {
  return useQuery({
    queryKey: ['consumer-protection'],
    queryFn: () => apiGet<ConsumerPolicy>('consumer-protection/'),
    staleTime: 0,
  })
}
