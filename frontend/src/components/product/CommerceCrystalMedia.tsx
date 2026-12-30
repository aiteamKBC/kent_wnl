import { CrystalCardMedia } from './CrystalCardMedia'

/** Keep saved cart and order photos on the same reviewed scene as the product page. */
export function CommerceCrystalMedia({ source }: { source: string }) {
  return <CrystalCardMedia source={source} alt="" className="h-full w-full [&>img]:h-full [&>img]:w-full" />
}
