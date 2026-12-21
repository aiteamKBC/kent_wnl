/** Remove only bright matte fringes at the transparent edge of cutouts.
 * The interior photograph, its colors and the studio background remain intact.
 */
export function ProductImageFilters() {
  return (
    <svg width="0" height="0" aria-hidden="true" focusable="false" style={{ position: 'absolute' }}>
      <defs>
        <filter
          id="product-matte-edge"
          colorInterpolationFilters="sRGB"
          x="0"
          y="0"
          width="100%"
          height="100%"
        >
          <feComponentTransfer in="SourceAlpha" result="solid">
            <feFuncA type="linear" slope="20" intercept="-19" />
          </feComponentTransfer>
          <feMorphology in="solid" operator="erode" radius="2" result="interior" />
          <feComposite in="SourceAlpha" in2="interior" operator="out" result="edge" />
          <feColorMatrix
            in="SourceGraphic"
            type="matrix"
            values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  6 6 6 0 -16"
            result="matte"
          />
          <feComposite in="matte" in2="edge" operator="in" result="brightEdge" />
          <feComposite in="SourceGraphic" in2="brightEdge" operator="out" />
        </filter>
      </defs>
    </svg>
  )
}
