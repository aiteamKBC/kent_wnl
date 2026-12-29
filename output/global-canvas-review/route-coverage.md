# تغطية المسارات الفعلية

الاختبار فتح المسارات مباشرة في Chromium، في العربية والإنجليزية، والوضعين، بعرضي 390 و1440. يقيس القالب المشترك حتى في حالات التحميل والفراغ، وليس اختبارًا شاملًا لكل عمليات البيع. تم استخراج slugs المجموعات والكريستال من API الفعلي للقراءة فقط.

| المسار بعد `/:lang` | Light AR/EN | Dark AR/EN |
|---|---|---|
| `(الرئيسية)` | تم — 4 فحوص | تم — 4 فحوص |
| `collections` | تم — 4 فحوص | تم — 4 فحوص |
| `collections/velora` | تم — 4 فحوص | تم — 4 فحوص |
| `sets` | تم — 4 فحوص | تم — 4 فحوص |
| `office-setup` | تم — 4 فحوص | تم — 4 فحوص |
| `products` | تم — 4 فحوص | تم — 4 فحوص |
| `products/velora-set` | تم — 4 فحوص | تم — 4 فحوص |
| `personalization` | تم — 4 فحوص | تم — 4 فحوص |
| `corporate` | تم — 4 فحوص | تم — 4 فحوص |
| `about` | تم — 4 فحوص | تم — 4 فحوص |
| `contact` | تم — 4 فحوص | تم — 4 فحوص |
| `catalogue` | تم — 4 فحوص | تم — 4 فحوص |
| `showroom` | تم — 4 فحوص | تم — 4 فحوص |
| `crystal` | تم — 4 فحوص | تم — 4 فحوص |
| `crystal/gold-crystal-watch` | تم — 4 فحوص | تم — 4 فحوص |
| `cart` | تم — 4 فحوص | تم — 4 فحوص |
| `checkout` | تم — 4 فحوص | تم — 4 فحوص |
| `checkout/result` | تم — 4 فحوص | تم — 4 فحوص |
| `orders` | تم — 4 فحوص | تم — 4 فحوص |
| `legal/privacy` | تم — 4 فحوص | تم — 4 فحوص |
| `legal/shipping-returns` | تم — 4 فحوص | تم — 4 فحوص |
| `legal/terms` | تم — 4 فحوص | تم — 4 فحوص |
| `missing-page` | تم — 4 فحوص | تم — 4 فحوص |
| `products?q=zzzz-no-such-product` | تم — 4 فحوص | تم — 4 فحوص |
| `products?type=desk-pad` | تم — 4 فحوص | تم — 4 فحوص |

إجمالي: 200 فحص. إخفاقات لون/قالب الخلفية: 0. أخطاء JavaScript: 0.

المسارات القانونية الثلاثة صفحات placeholder موجودة أصلًا. لا توجد مسارات مستقلة لتسجيل الدخول أو إنشاء حساب أو استعادة كلمة المرور أو wishlist في router الحالي. الطلبات متاحة عبر `/orders`، والبحث والتصنيف عبر `/products`.

نتائج التفاعلات:
```json
{
  "light": {
    "route_preserved": true,
    "form_preserved": true,
    "theme_restored": true,
    "refresh_persistence": true
  },
  "dark": {
    "route_preserved": true,
    "form_preserved": true,
    "theme_restored": true,
    "refresh_persistence": true
  }
}
```

Overflow المرصود:
```json
[]
```