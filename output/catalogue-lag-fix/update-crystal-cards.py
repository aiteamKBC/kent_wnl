from pathlib import Path
p=Path('frontend/src/pages/KentHomePage.tsx');s=p.read_text(encoding='utf-8');s=s.replace("import { CrystalCardMedia } from '@/components/product/CrystalCardMedia'", "import { CrystalCard } from '@/components/product/CrystalCard'");s=s.replace("import { Price } from '@/components/home/ShopBits'\n",'')
a=s.index('          {crystalProducts.filter((p) => p.featured).map((p) => (');b=s.index('\n        </div>',a)
s=s[:a]+'''          {crystalProducts.filter((p) => p.featured).map((p) => <CrystalCard key={p.slug} product={p} />)}'''+s[b:];p.write_text(s,encoding='utf-8')
p=Path('frontend/src/pages/CrystalPage.tsx');s=p.read_text(encoding='utf-8');s=s.replace("import { CrystalCardMedia } from '@/components/product/CrystalCardMedia'", "import { CrystalCard } from '@/components/product/CrystalCard'")
a=s.index('        {products.map(product => (');b=s.index('        {Array.from',a)
s=s[:a]+'''        {products.map(product => <CrystalCard key={product.slug} product={product} />)}
'''+s[b:];p.write_text(s,encoding='utf-8')
