import { useEffect, useRef, useState } from 'react'
import { highPriority } from '@/lib/priority'
import type { HomeItem } from '@/lib/types'
import { useLang } from '@/lib/useLang'
import { useLocation } from 'react-router-dom'
import { finishHomeVideo, hasFinishedHomeVideo } from '@/lib/homeVideoPlayback'

const IMAGE_SECONDS = 7

const reducedMotion = () =>
  typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * Background of the home hero. Each visible hero item with an image or a video (Admin → Home
 * sections → Hero → items) is one slide, in item order. Images stay IMAGE_SECONDS; a video plays
 * to its end (muted), then the next slide fades in. No slides → the section's own background:
 * its video (once per document visit, `fallback` as poster) or the single fallback photo.
 */
export function HeroSlides({
  items,
  fallback,
  video,
  onIntroChange,
}: {
  items: HomeItem[]
  fallback: string
  video?: string | null
  onIntroChange?: (playing: boolean) => void
}) {
  const lang = useLang()
  const { hash } = useLocation()
  const listed = items.filter((i) => i.visible && (i.image || i.video))
  // Completed videos become still slides for the rest of this document visit.
  const slides: HomeItem[] = listed.length
    ? listed
    : video
      ? [{ id: 0, title: '', body: '', image: fallback, video, url: '', visible: true }]
      : []
  const [intro, setIntro] = useState(() => !reducedMotion() && !hash)
  const [remaining, setRemaining] = useState<number | null>(null)
  const [active, setActive] = useState(0)
  const [paused, setPaused] = useState(reducedMotion)
  const [completionVersion, setCompletionVersion] = useState(0)
  const videos = useRef<(HTMLVideoElement | null)[]>([])
  const count = slides.length
  const current = slides[Math.min(active, count - 1)]

  const currentFinished = !!current?.video && hasFinishedHomeVideo(`hero:${current.video}`)
  const introducing = intro && !!current?.video && !currentFinished && !hash
  const finishVideo = (src: string) => {
    finishHomeVideo(`hero:${src}`)
    setCompletionVersion((version) => version + 1)
    setIntro(false)
  }
  if (hash && intro) setIntro(false)
  useEffect(() => {
    onIntroChange?.(introducing)
  }, [introducing, onIntroChange])

  // Images advance on a timer; videos advance on `ended` (see onEnded below).
  useEffect(() => {
    if (count < 2 || paused || !current || (current.video && !currentFinished)) return
    const timer = window.setTimeout(() => setActive((i) => (i + 1) % count), IMAGE_SECONDS * 1000)
    return () => window.clearTimeout(timer)
  }, [active, count, paused, current, currentFinished])

  // Only the visible video plays.
  useEffect(() => {
    videos.current.forEach((video, i) => {
      if (!video) return
      if (i === active && !paused) {
        void video.play().catch(() => { setPaused(true); setIntro(false) })
      } else {
        video.pause()
        if (i !== active) video.currentTime = 0
      }
    })
  }, [active, paused, count, introducing, completionVersion, current?.video])

  useEffect(() => {
    const mountedVideos = [...videos.current]
    return () => mountedVideos.forEach((media) => media?.pause())
  }, [])

  if (!count) {
    return <img src={fallback} alt="" {...highPriority} width="1536" height="744" />
  }

  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  return (
    <>
      <div className="kh-hero-media">
        {slides.map((slide, i) => {
          const shown = i === active
          return (
            <div
              key={slide.id}
              className={`kh-hero-slide${shown ? ' is-active' : ''}`}
              aria-hidden={!shown}
            >
              {slide.video && !hasFinishedHomeVideo(`hero:${slide.video}`) ? (
                <video
                  ref={(el) => {
                    videos.current[i] = el
                  }}
                  src={slide.video}
                  poster={slide.image ?? undefined}
                  muted
                  playsInline
                  preload={i === 0 ? 'auto' : 'metadata'}
                  onLoadedMetadata={(event) => {
                    const media = event.currentTarget
                    if (shown && media.videoWidth && media.videoHeight) {
                      media.closest<HTMLElement>('.kh-hero')?.style.setProperty('--hero-video-ratio', `${media.videoWidth} / ${media.videoHeight}`)
                    }
                    if (shown && Number.isFinite(media.duration)) setRemaining(Math.ceil(media.duration - media.currentTime))
                  }}
                  onTimeUpdate={(event) => {
                    const media = event.currentTarget
                    if (shown && Number.isFinite(media.duration)) setRemaining(Math.max(0, Math.ceil(media.duration - media.currentTime)))
                  }}
                  onError={() => finishVideo(slide.video!)}
                  onEnded={() => {
                    finishVideo(slide.video!)
                    setActive((n) => (n + 1) % count)
                  }}
                />
              ) : (
                <img
                  src={slide.image || fallback}
                  alt={slide.title}
                  width="1536"
                  height="744"
                  {...(i === 0 ? highPriority : { loading: 'lazy' as const })}
                />
              )}
            </div>
          )
        })}
      </div>
      {introducing && (
        <button type="button" className="kh-hero-skip" onClick={() => current?.video && finishVideo(current.video)}>
          <span>{tr('تخطّي', 'Skip')}</span>
          {remaining !== null && <span className="kh-hero-countdown">{tr(`متبقي ${remaining} ثانية`, `${remaining}s remaining`)}</span>}
        </button>
      )}
      {count > 1 && !introducing && (
        <div className="kh-hero-controls">
          {count > 1 &&
            slides.map((slide, i) => (
              <button
                key={slide.id}
                type="button"
                className={`kh-hero-dot${i === active ? ' is-active' : ''}`}
                aria-label={tr(`الشريحة ${i + 1} من ${count}`, `Slide ${i + 1} of ${count}`)}
                aria-current={i === active}
                onClick={() => setActive(i)}
              />
            ))}

        </div>
      )}
    </>
  )
}
