// Reviewed source photographs, shared with catalogue media. Originals stay intact.
import { catalogCutoutImage } from './catalogCutoutImages'
import deskPad from '../assets/home-studio/5d87488c2ace193e066b57b0c0e196fb.webp'
import nameplate from '../assets/home-studio/0d7ba3cd28da1e4d402d7c1e67a35517.webp'
import penCup from '../assets/home-studio/c61678f63b3de5f49e66c9c8e0022482.webp'
import trays from '../assets/home-studio/3d110f43dc2d2a9cf88d84b6a304b59e.webp'
import tissueBox from '../assets/home-studio/da78609842e3408d064ee967aa136399.webp'
import phoneHolder from '../assets/home-studio/b8afd86e1509a8b39b17a27c3d76f13c.webp'
import velora from '../assets/home-studio/8b28eaa0fdb65686fd918aebd88522e6.webp'
import lilac from '../assets/home-studio/640aee4bdb40f0e59a52f6d4ceb2f7b1.webp'
import dopa from '../assets/home-studio/3072dd51fb6c86f088e223ec7738f8a1.webp'
import goldPens from '../assets/studio-reviewed-20261231/gold-pens.webp'
import silverPens from '../assets/studio-reviewed-20261231/silver-pens.webp'
import quadradOpener from '../assets/studio-reviewed-20261231/quadrad-opener.webp'

const reviewed: Record<string, string> = {
  '3d7c343239ddcd6696af254287eb94ef': goldPens,
  'd19eaca31855063f29b6f7910ceace85': silverPens,
  '0db50d148ca54f03abf2a9ed847891fc': quadradOpener,
  '8b28eaa0fdb65686fd918aebd88522e6': velora,
  '640aee4bdb40f0e59a52f6d4ceb2f7b1': lilac,
  '3072dd51fb6c86f088e223ec7738f8a1': dopa,
  '5d87488c2ace193e066b57b0c0e196fb': deskPad,
  '0d7ba3cd28da1e4d402d7c1e67a35517': nameplate,
  'c61678f63b3de5f49e66c9c8e0022482': penCup,
  '3d110f43dc2d2a9cf88d84b6a304b59e': trays,
  'da78609842e3408d064ee967aa136399': tissueBox,
  'b8afd86e1509a8b39b17a27c3d76f13c': phoneHolder,
}

export function homeStudioImage(source: string | undefined): string | undefined {
  if (!source) return undefined
  try {
    const path = new URL(source, 'https://kent.invalid').pathname
    const key = path.match(/\/(?:renditions\/)?products\/reference-20261227\/([a-f0-9]{32})(?:\.[^/]+|\/[^/]+)$/)?.[1]
    return (key ? reviewed[key] : undefined) ?? catalogCutoutImage(source)
  } catch {
    return undefined
  }
}
