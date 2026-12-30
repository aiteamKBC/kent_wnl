/** Open the Arabic PDF as facing pages: 1–2, 3–4; mobile shows one page. */
export function bookAnchor(page: number, wide: boolean) {
  return wide ? page - page % 2 : page
}

export function bookPages(page: number, total: number, wide: boolean): number[] {
  const anchor = bookAnchor(page, wide)
  return wide && anchor + 1 < total ? [anchor, anchor + 1] : [anchor]
}

export function turnBook(page: number, total: number, wide: boolean, direction: 1 | -1) {
  const anchor = bookAnchor(page, wide)
  const next = direction === 1
    ? anchor + (wide ? 2 : 1)
    : anchor - (wide ? 2 : 1)
  return next >= 0 && next < total ? next : anchor
}
