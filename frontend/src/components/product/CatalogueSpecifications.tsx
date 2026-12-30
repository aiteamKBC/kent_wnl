import type { Lang } from '@/lib/i18n-config'

/** Present saved catalogue copy as separate specifications, without changing it. */
export function CatalogueSpecifications({ materials, description, lang }: {
  materials: string; description: string; lang: Lang
}) {
  const lines = materials.split('\n').map(line => line.trim()).filter(Boolean)
  const wood = lines.find(line => /^(الخشب|الخامة الأساسية|Wood|Main material)\s*:/i.test(line))
  const primary = wood
    ?.replace(/^[^:]+:\s*/, '')
    .split(/\s+(?:بتشطيب|with)\s+|[.،,]/i)[0]
    ?? materials.match(/خشب MDF|MDF/i)?.[0]
  const specifications = lines.filter(line => !/^(الخامة الأساسية|Main material)\s*:/i.test(line))
  const additional = (materials ? description.replace(materials, '') : description)
    .split('\n').map(line => line.trim()).filter(Boolean)

  if (!lines.length) return <p className="set-detail-lead">{description}</p>
  return <div className="set-detail-lead catalogue-specifications">
    {primary && <p className="catalogue-primary-material">
      <strong>{lang === 'ar' ? 'الخامة الأساسية:' : 'Main material:'}</strong>{' '}{primary}
    </p>}
    {specifications.length > 0 && <ul>
      {specifications.map((line, index) => <li key={index}>{line}</li>)}
    </ul>}
    {additional.length > 0 && <details className="catalogue-additional-description">
      <summary>{lang === 'ar' ? 'وصف الطقم وتفاصيله' : 'Set description and details'}</summary>
      {additional.map((line, index) => <p key={index}>{line}</p>)}
    </details>}
  </div>
}
