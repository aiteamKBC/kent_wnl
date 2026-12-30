import { useState, type ImgHTMLAttributes } from 'react'
import { CatalogImage } from '@/components/product/CatalogImage'
import { homeStudioImage } from '@/lib/homeStudioImages'

/** Use only in the three requested home sections; a failed derivative retries once. */
export function HomeStudioImage({ source, src, srcSet, ...props }: ImgHTMLAttributes<HTMLImageElement> & { source?: string }) {
  const derivative = homeStudioImage(source ?? src)
  const [failed, setFailed] = useState<string>()
  if (!derivative || derivative === failed) {
    return <CatalogImage {...props} studio={false} source={source} src={src} srcSet={srcSet} />
  }
  return <img {...props} src={derivative} data-home-cutout="true" onError={() => setFailed(derivative)} />
}
