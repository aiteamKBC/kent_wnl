from pathlib import Path
root=Path('frontend/src')
p=root/'components/home/HomeSetCard.tsx'
s=p.read_text(encoding='utf-8'); s=s.replace('import { Availability, Price } from "./ShopBits";', "import { CatalogCardInfo } from '@/components/product/CatalogCardInfo'")
a=s.index('          {colors.length > 0 && ('); b=s.index('\n        </div>\n        <div className="kh-set-actions">',a)
colors=s[a:b].replace('colors.slice(0, 5).map', 'colors.map')
a=s.index('      <div className="kh-set-body">'); b=s.index('\n    </article>',a)
s=s[:a]+f'      <CatalogCardInfo product={{active}} title={{title}} to={{to}}>\n{colors}\n      </CatalogCardInfo>'+s[b:]
s=s.replace('className="kh-set"','className="kh-set catalog-reference-card"'); p.write_text(s,encoding='utf-8')
p=root/'components/product/SetRowCard.tsx'; s=p.read_text(encoding='utf-8'); s=s.replace("import { ArrowLeft, ArrowRight } from 'lucide-react'", "import { CatalogCardInfo } from './CatalogCardInfo'").replace("import { formatPrice } from '@/lib/format'\n",'').replace("  const Arrow = lang === 'ar' ? ArrowLeft : ArrowRight\n",'')
a=s.index('          {colors.length > 0 && (');b=s.index('\n        </div>\n        <p className="kset-price">',a);colors=s[a:b]
a=s.index('      <div className="kset-body">');b=s.index('\n    </article>',a)
s=s[:a]+f'      <CatalogCardInfo product={{active}} title={{title}} to={{to}}>\n{colors}\n      </CatalogCardInfo>'+s[b:];s=s.replace('className="kset-card"','className="kset-card catalog-reference-card"');p.write_text(s,encoding='utf-8')
p=root/'components/product/ProductTile.tsx';s=p.read_text(encoding='utf-8');s=s.replace("import { useTranslation } from 'react-i18next'", "import { CatalogCardInfo } from './CatalogCardInfo'\nimport { setTitle } from '@/lib/shop'").replace("import { formatPrice } from '@/lib/format'\n",'').replace('  const { t } = useTranslation()\n','')
a=s.index('      <span className="product-card-body">');b=s.index('      {color.error',a)
s=s[:a]+'''      <CatalogCardInfo product={product} title={product.is_full_set ? setTitle(product, lang) : product.name} to={lp(lang, `/products/${product.slug}${finish ? `?finish=${encodeURIComponent(finish)}` : ''}`)}>
        {variants.length > 0 && <div className="catalog-info-swatches" role="group" aria-label={lang === 'ar' ? 'الألوان المتاحة' : 'Available colors'}>
          {variants.map((variant) => <SwatchButton key={`${variant.slug}:${variant.finish.slug}`} finish={variant.finish} selected={variant.slug === product.slug && variant.finish.slug === finish} onSelect={() => { void color.select(variant.slug, variant.finish.slug) }} />)}
        </div>}
      </CatalogCardInfo>
'''+s[b:];s=s.replace('className="catalog-product-card group block"','className="catalog-product-card catalog-reference-card group block"');p.write_text(s,encoding='utf-8')
p=root/'pages/KentHomePage.tsx';s=p.read_text(encoding='utf-8');s="import { ProductTile } from '@/components/product/ProductTile'\n"+s
a=s.index('          {pieces.map((p) => (');b=s.index('\n        </div>',a)
s=s[:a]+'''          {pieces.map((p) => <ProductTile key={p.slug} product={p} />)}'''+s[b:];p.write_text(s,encoding='utf-8')
