import { useSettings } from '@/lib/queries'
import { X } from 'lucide-react'
import { useState } from 'react'

export function AnnouncementBar() {
  const { data } = useSettings()
  const [dismissed, setDismissed] = useState(false)
  const ann = data?.announcement
  if (!ann?.active || !ann.text || dismissed) return null
  const Tag = ann.url ? 'a' : 'div'
  const linkProps = ann.url ? { href: ann.url } : {}
  return (
    <div
      className="relative z-50 flex items-center justify-center gap-2 px-4 py-2 text-center text-sm"
      style={{ backgroundColor: ann.bg, color: ann.fg }}
    >
      <Tag {...linkProps} className="flex-1 truncate font-medium">
        {ann.text}
      </Tag>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        className="shrink-0 opacity-70 hover:opacity-100"
        aria-label="Close"
      >
        <X size={16} />
      </button>
    </div>
  )
}
