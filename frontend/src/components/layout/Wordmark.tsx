import { Link } from 'react-router-dom'
import { useId } from 'react'
import logoOnDark from '@/assets/brand/kent-client-dark-20261227.jpeg'
import logoOnLight from '@/assets/brand/kent-client-light-20261227.jpeg'
import { lp, useLang } from '@/lib/useLang'
import { useTheme } from '@/stores/theme'

// Original client JPEGs remain unchanged; the SVG viewport and mask handle presentation.
const LOGOS = {
  dark: { src: logoOnDark, viewBox: '170 105 1195 810', ratio: 1195 / 810, width: 1526, height: 1030,
    color: '#dfc9a5', alpha: '22 0 -22 0 -0.12' },
  light: { src: logoOnLight, viewBox: '405 185 835 570', ratio: 835 / 570, width: 1600, height: 900,
    color: '#432519', alpha: '-1.5 0 0 0 1.45' },
}

/**
 * The client logo with theme-specific display colors. Only the current theme's version is loaded;
 * the theme is set before first paint, so there is no flash. Never mirrored (spec §6.6).
 */
export function Wordmark({
  height = 52,
  className = '',
  variant,
}: {
  height?: number
  className?: string
  variant?: 'dark' | 'light'
}) {
  const lang = useLang()
  const theme = useTheme((s) => s.theme)
  const logo = LOGOS[variant ?? theme]
  const filterId = `kent-logo-${useId().replace(/:/g, '')}`
  return (
    <Link to={lp(lang)} className={`inline-block shrink-0 ${className}`}>
      <svg
        role="img"
        aria-label={lang === 'ar' ? 'كنت فاين تاتش' : 'Kent Fine Touch'}
        viewBox={logo.viewBox}
        width={Math.round(height * logo.ratio)}
        height={height}
        className="block kent-wordmark"
        overflow="hidden"
      >
        <defs>
          <filter id={filterId} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB">
            <feColorMatrix type="matrix" values={`0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 ${logo.alpha}`} />
            <feComponentTransfer result="logoMask"><feFuncA type="linear" slope="1.25" intercept="-0.025" /></feComponentTransfer>
            <feFlood floodColor={logo.color} />
            <feComposite operator="in" in2="logoMask" />
          </filter>
        </defs>
        <image href={logo.src} width={logo.width} height={logo.height} filter={`url(#${filterId})`} />
      </svg>
    </Link>
  )
}
