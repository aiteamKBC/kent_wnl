import { useId } from 'react'
import { useLang } from '@/lib/useLang'

import { engravingOptions } from '@/lib/engravingOptions'

export function EngravingPicker({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  const lang = useLang()
  const group = useId()
  return (
    <div className="signature-engraving-options" role="radiogroup" aria-label={lang === 'ar' ? 'لون النقش' : 'Engraving color'}>
      {engravingOptions.map((option) => (
        <label className="signature-engraving-option" key={option.value}>
          <input type="radio" name={group} value={option.value} checked={value === option.value} onChange={() => onChange(option.value)} />
          <i aria-hidden="true" style={{ backgroundColor: option.color }} />
          <span>{option[lang]}</span>
        </label>
      ))}
    </div>
  )
}
