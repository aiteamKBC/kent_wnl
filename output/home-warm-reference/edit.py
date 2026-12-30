from pathlib import Path
p=Path('frontend/src/components/home/HomeSetCard.tsx');s=p.read_text('utf8');s=s.replace('import { Palette } from "lucide-react";\n','').replace('import { useState } from "react";\n','');s=s.replace('import { useSetColors } from "@/lib/setColors";', 'import { useSetCardSelection } from "@/lib/useSetCardSelection";').replace('import { setImage, setTitle }','import { setTitle }')
a=s.index('  const to =');b=s.index('  return (',a)
s=s[:a]+'''  const selection = useSetCardSelection(product);
  const { active, source, colors } = selection;
  const to = lp(lang, selection.to);
  const image = studioImage(source);
  const title = setTitle(active, lang);
  const inStock = active.in_stock !== false;

'''+s[b:];s=s.replace('stageAttributes(product, setImage(product))','stageAttributes(active, source)').replace('setImage(product)?.renditions.card ?? setImage(product)?.src','source?.renditions.card ?? source?.src').replace('{product.name}','{active.name}').replace('value={product.price}','value={active.price}').replace('stockLeft={product.stock_left}','stockLeft={active.stock_left}')
a=s.index("                // This set's own finishes");b=s.index('\n              })}',a)
s=s[:a]+'''                return (
                  <button
                    key={`${c.slug}-${c.finish.slug}`}
                    type="button"
                    aria-pressed={selection.selected(c)}
                    aria-label={c.finish.name}
                    title={c.finish.name}
                    className="kh-swatch"
                    style={{ background }}
                    onClick={() => selection.select(c)}
                  />
                );'''+s[b:]
a=s.index('          {inStock ? (',s.index('className="kh-set-actions"'));b=s.index('          <Link to={to}',a);s=s[:a]+s[b:];s=s.replace('<Link to={to} className="kh-button kh-outline">','<Link to={to} className="kh-button kh-champagne">');p.write_text(s,encoding='utf8')
p=Path('frontend/src/components/product/SetRowCard.tsx');s=p.read_text('utf8').replace("import { useSetColors } from '@/lib/setColors'","import { useSetCardSelection } from '@/lib/useSetCardSelection'")
a=s.index('  const to =');b=s.index('\n  return (',a);s=s[:a]+'''  const selection = useSetCardSelection(product)
  const { active, source, colors } = selection
  const to = lp(lang, selection.to)
  const image = studioImage(source)
  const title = setTitle(active, lang)
'''+s[b:];s=s.replace('stageAttributes(product, source)','stageAttributes(active, source)').replace('{product.name}','{active.name}').replace('{product.subtitle || product.name}','{active.subtitle || active.name}').replace('product.price','active.price')
a=s.index('                    {c.current ? (');b=s.index('\n                  </li>',a)
s=s[:a]+'''                    <button
                      type="button"
                      className="kset-color"
                      aria-pressed={selection.selected(c)}
                      onClick={() => selection.select(c)}
                      title={c.finish.name}
                      aria-label={c.finish.name}
                      style={style}
                    />'''+s[b:];s=s.replace('className="kset-btn" tabIndex={-1} aria-hidden="true"','className="kset-btn"');p.write_text(s,encoding='utf8')
p=Path('frontend/src/pages/KentHomePage.tsx');s=p.read_text('utf8');s=s.replace('blockKey="categories"\n        className="kh-wrap kh-section"','blockKey="categories"\n        className="kh-wrap kh-section kh-category-editorial"');p.write_text(s,encoding='utf8')
p=Path('frontend/src/main.tsx');s=p.read_text('utf8');s=s.replace("import '@/styles/storefront-product-cards.css'", "import '@/styles/storefront-product-cards.css'\nimport '@/styles/home-warm-reference.css'");p.write_text(s,encoding='utf8')
