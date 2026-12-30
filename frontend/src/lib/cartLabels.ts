import type { CartLine } from '@/stores/cart'
import type { Lang } from './i18n-config'
import type { ProductDetail, Finish } from './types'
import type { CrystalProduct } from './crystal'

/** Never display a persisted label in the other language while new labels load. */
export function cartLabel(text: string | undefined, lang: Lang, fallback: string): string {
  const otherScript = lang === 'en' ? /[\u0600-\u06ff]/ : /[A-Za-z]/
  return text?.trim() && !otherScript.test(text) ? text : fallback
}

/** Display-only projection: identifiers, prices, quantities and customer text stay intact. */
export function localizeCartLine(line: CartLine, lang: Lang, product?: ProductDetail, crystal?: CrystalProduct, finishes: Finish[] = []): CartLine {
  const ar = lang === 'ar'
  const name = line.kind === 'crystal' ? crystal?.name[lang] : product?.name
  const finish = line.finish && (product?.finishes.find(f => f.slug === line.finish?.slug) ?? finishes.find(f => f.slug === line.finish?.slug))
  return {
    ...line,
    name: cartLabel(name, lang, cartLabel(line.name, lang, ar ? 'المنتج المختار' : 'Selected product')),
    collection: cartLabel(product?.collection.name, lang, cartLabel(line.collection, lang, '')),
    finish: line.finish ? {
      ...line.finish,
      name: cartLabel(finish?.name, lang, cartLabel(line.finish.name, lang, ar ? 'التشطيب المختار' : 'Selected finish')),
    } : null,
  }
}
