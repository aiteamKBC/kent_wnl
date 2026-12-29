import type { CartLine } from '@/stores/cart'
import type { QuoteContext } from '@/stores/quote'

/** Request confirmation without treating an unpublished price as zero or charging a card. */
export function purchaseRequestFor(lines: CartLine[]): QuoteContext {
  return {
    purchaseIntent: true,
    subject: lines.map((line) => `${line.name} × ${line.qty}`).join(' · '),
    purchaseItems: lines.map((line) => ({
      product: line.kind === 'crystal' ? undefined : line.slug,
      crystal: line.kind === 'crystal' ? line.slug : undefined,
      finish: line.kind === 'crystal' ? undefined : line.finish?.slug,
      quantity: line.qty,
      personalization: line.personalization,
    })),
  }
}
