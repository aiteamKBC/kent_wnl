import metal from '@/assets/materials/metal-original.png'
import leather from '@/assets/materials/leather-original.png'
import wood from '@/assets/materials/beech-original.png'

/** Approved customer photographs, scoped to the home story and materials cards. */
export const materialPhotos = { wood, leather, brass: metal }

export function materialPhotoForTitle(title: string, fallback?: string) {
  if (/خشب|wood|beech/i.test(title)) return wood
  if (/جلد|leather/i.test(title)) return leather
  if (/معدن|معدنية|metal|brass/i.test(title)) return metal
  return fallback
}
