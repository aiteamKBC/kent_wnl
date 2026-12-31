import { useEffect, useRef, useState, type ReactNode } from 'react'

/** Mount expensive previews once near the viewport; retain state after scrolling away. */
export function DeferredPreview({ children }: { children: ReactNode }) {
  const element = useRef<HTMLDivElement>(null)
  const [ready, setReady] = useState(false)
  useEffect(() => {
    const node = element.current
    if (!node) return
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) {
        setReady(true)
        observer.disconnect()
      }
    }, { rootMargin: '300px' })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  return <div ref={element} style={{ aspectRatio: '796 / 587', width: '100%' }}>{ready ? children : null}</div>
}
