import manifest from './nameplateOrnaments.json'

export const NAMEPLATE_ORNAMENTS = manifest.ornaments
export type NameplateOptions = { plate_color?: string; font_scale?: number; ornament?: string }
export const fontScale = (value?: number) => Math.min(1.3, Math.max(0.7, Number.isFinite(value) ? value! : 1))
export const ornamentPath = (item: typeof NAMEPLATE_ORNAMENTS[number]) => item.paths.map(points =>
  points.map(([x, y], i) => `${i ? 'L' : 'M'}${x} ${y}`).join(' ')).join(' ')

/** Top-left CAD coordinates, uniformly fitted to the reserved decoration slots. */
export function ornamentPlacement(id: string | undefined, width: number, height: number) {
  const item = NAMEPLATE_ORNAMENTS.find(o => o.id === id)
  if (!item) return { paths: [] as number[][][], text: [0, 0, width, height] }
  const corner = item.kind === 'corner'
  const scale = Math.min(width * (corner ? 0.12 : 0.8) / item.width, height * (corner ? 0.34 : 0.18) / item.height)
  const w = item.width * scale
  const paths = item.paths.map(points => points.map(([x, y]) => [
    (corner ? width * 0.02 : (width - w) / 2) + x * scale, height * 0.02 + y * scale,
  ]))
  if (corner) paths.push(...paths.map(points => points.map(([x, y]) => [width - x, height - y])))
  return { paths, text: corner ? [width * 0.16, 0, width * 0.68, height] : [0, height * 0.25, width, height * 0.75] }
}
