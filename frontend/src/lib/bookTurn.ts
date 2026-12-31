/** Faces of one physical leaf; Arabic page 1 is on the right. */
export function bookTurnFaces(from: number, to: number, total: number, wide: boolean) {
  const next = to > from
  const valid = (index: number) => index < total ? index : -1
  if (!wide) return {
    left: -1,
    right: next ? to : from,
    front: next ? from : to,
    back: -1,
  }
  return {
    left: valid(next ? to + 1 : from + 1),
    right: next ? from : to,
    front: valid(next ? from + 1 : from),
    back: valid(next ? to : to + 1),
  }
}

/** A horizontal gesture must clearly dominate scrolling; pinch gestures are ignored. */
export function bookSwipeDirection(dx: number, dy: number, elapsed: number): 1 | -1 | null {
  return Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.5 && elapsed < 700
    ? dx < 0 ? 1 : -1
    : null
}

export const BOOK_TURN_MS = 740
export const BOOK_LEAF_SEGMENTS = 8
