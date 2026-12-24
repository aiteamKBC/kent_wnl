import { Link } from 'react-router-dom'
import logoOnDark from '@/assets/brand/kent-approved-on-dark.png'
import logoOnLight from '@/assets/brand/kent-approved-on-light.png'
import { lp, useLang } from '@/lib/useLang'
import { useTheme } from '@/stores/theme'

// Unmodified client PNGs. The viewport excludes their surrounding transparent canvas.
const LOGOS = {
  dark: { src: logoOnDark, viewBox: '504 1034 1237 835', ratio: 1237 / 835 },
  light: { src: logoOnLight, viewBox: '430 1078 1385 937', ratio: 1385 / 937 },
}

/**
 * The approved Kent logo in its original colors. Only the version for the current theme is loaded;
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
        <image href={logo.src} width="2245" height="3179" />
      </svg>
    </Link>
  )
}
