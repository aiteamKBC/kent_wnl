import type { CSSProperties, ReactNode } from 'react'
import { BOOK_LEAF_SEGMENTS } from '@/lib/bookTurn'

/** Hinged strips share the same decoded page images. Only the moving leaf mounts
 * these layers; no canvas, extra downloads, or idle animation loop is needed. */
export function BookTurningLeaf({ forward, front, back, onFinish }: {
  forward: boolean
  front: ReactNode
  back: ReactNode
  onFinish: () => void
}) {
  function strip(index: number): ReactNode {
    return <div className="pdf-book-segment" style={{ '--segment': index } as CSSProperties}>
      <div className="pdf-book-segment-face front">
        <div className="pdf-book-face-content">{front}</div>
      </div>
      <div className="pdf-book-segment-face back">
        <div className="pdf-book-face-content">{back}</div>
      </div>
      {index + 1 < BOOK_LEAF_SEGMENTS && strip(index + 1)}
    </div>
  }
  return <div
    className={`pdf-book-leaf ${forward ? 'turn-forward' : 'turn-backward'}`}
    style={{ '--leaf-segments': BOOK_LEAF_SEGMENTS } as CSSProperties}
    aria-hidden="true"
    onAnimationEnd={event => { if (event.target === event.currentTarget) onFinish() }}
  >{strip(0)}</div>
}
