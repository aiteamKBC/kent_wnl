import type { ReactNode } from 'react'
import { useSettings } from '@/lib/queries'
import type { ProductAction, ProductActionGroup } from '@/lib/types'

export function useProductAction(group: ProductActionGroup, action: ProductAction) {
  const { data } = useSettings()
  return !!data && data.site.product_actions?.[group]?.[action] !== false
}

export function ActionGate({ group, action, children }: {
  group: ProductActionGroup
  action: ProductAction
  children: ReactNode
}) {
  return useProductAction(group, action) ? <>{children}</> : null
}
