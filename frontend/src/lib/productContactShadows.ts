// Separate alpha-only contact shadows; original product assets are untouched.
import photo0 from '../assets/product-cutouts/trust-set-studio-v1.webp'
import shadow0 from '../assets/product-contact-shadows/trust-set-studio-v1.webp'
import photo1 from '../assets/product-cutouts/brown-walnut-set-studio-v1.webp'
import shadow1 from '../assets/product-contact-shadows/brown-walnut-set-studio-v1.webp'
import photo3 from '../assets/product-cutouts/kardian-dimentio-set-studio-v1.webp'
import shadow3 from '../assets/product-contact-shadows/kardian-dimentio-set-studio-v1.webp'
import photo4 from '../assets/product-cutouts/leyenda-desk-pad-studio-v1.webp'
import shadow4 from '../assets/product-contact-shadows/leyenda-desk-pad-studio-v1.webp'
import photo5 from '../assets/product-cutouts/leyenda-black-nameplate-studio-v1.webp'
import shadow5 from '../assets/product-contact-shadows/leyenda-black-nameplate-studio-v1.webp'
import photo6 from '../assets/product-cutouts/leyenda-pen-stand-studio-v1.webp'
import shadow6 from '../assets/product-contact-shadows/leyenda-pen-stand-studio-v1.webp'
import photo7 from '../assets/product-cutouts/leyenda-document-tray-studio-v1.webp'
import shadow7 from '../assets/product-contact-shadows/leyenda-document-tray-studio-v1.webp'
import photo8 from '../assets/product-cutouts/leyenda-tissue-box-studio-v1.webp'
import shadow8 from '../assets/product-contact-shadows/leyenda-tissue-box-studio-v1.webp'
import photo9 from '../assets/product-cutouts/leyenda-phone-stand-studio-v1.webp'
import shadow9 from '../assets/product-contact-shadows/leyenda-phone-stand-studio-v1.webp'
import photo10 from '../assets/product-cutouts/linora-desk-pad-studio-v1.webp'
import shadow10 from '../assets/product-contact-shadows/linora-desk-pad-studio-v1.webp'
import photo11 from '../assets/product-cutouts/linora-nameplate-studio-v1.webp'
import shadow11 from '../assets/product-contact-shadows/linora-nameplate-studio-v1.webp'
import photo12 from '../assets/product-cutouts/brown-walnut-pen-holder-studio-v1.webp'
import shadow12 from '../assets/product-contact-shadows/brown-walnut-pen-holder-studio-v1.webp'
import photo13 from '../assets/product-cutouts/gold-crystal-watch-1-studio-v1.webp'
import shadow13 from '../assets/product-contact-shadows/gold-crystal-watch-1-studio-v1.webp'
import photo14 from '../assets/product-cutouts/gold-watch-cards-thick-pen-3-studio-v1.webp'
import shadow14 from '../assets/product-contact-shadows/gold-watch-cards-thick-pen-3-studio-v1.webp'
import photo15 from '../assets/product-cutouts/gold-watch-black-base-2pens-2-studio-v1.webp'
import shadow15 from '../assets/product-contact-shadows/gold-watch-black-base-2pens-2-studio-v1.webp'
import photo16 from '../assets/product-cutouts/silver-watch-black-base-2pens-2-studio-v1.webp'
import shadow16 from '../assets/product-contact-shadows/silver-watch-black-base-2pens-2-studio-v1.webp'
import { accessoryShadows } from './accessoryStudioImages'
import { setShadows } from './setStudioImages'
const shadows = new Map<string, string>([
  ...accessoryShadows,
  ...setShadows,
  [photo0, shadow0],
  [photo1, shadow1],
  [photo3, shadow3],
  [photo4, shadow4],
  [photo5, shadow5],
  [photo6, shadow6],
  [photo7, shadow7],
  [photo8, shadow8],
  [photo9, shadow9],
  [photo10, shadow10],
  [photo11, shadow11],
  [photo12, shadow12],
  [photo13, shadow13],
  [photo14, shadow14],
  [photo15, shadow15],
  [photo16, shadow16],
])
export const contactShadow = (source: string | undefined) =>
  source ? shadows.get(source) : undefined
