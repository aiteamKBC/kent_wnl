import { EngravingPicker } from '@/components/product/EngravingPicker'
import { BackButton } from '@/components/layout/BackButton'
import { TryOnDeskButton } from '@/components/product/TryOnDesk'
import { SETS_TYPE } from '@/lib/sets'
import { Check, CheckCheck, Package, ShoppingCart, SlidersHorizontal } from 'lucide-react'
import { useId, useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { FontPicker } from '@/components/product/FontPicker'
import { NameplatePhoto } from '@/components/product/NameplatePhoto'
import { RequestFiles } from '@/components/ui/RequestFiles'
import { RuleTitle } from '@/components/home/ShopBits'
import {
  DEFAULT_ENGRAVING,
  engravingFont,
  nameplateSnapshot,
  NAMEPLATE_PHOTO,
  type EngravingStyle,
} from '@/lib/nameplate'
import { formatPrice } from '@/lib/format'
import { useProduct, useProducts, useCollection, useSettings } from '@/lib/queries'
import { cartLineFor } from '@/lib/shop'
import { lp, useLang } from '@/lib/useLang'
import { useQuote } from '@/stores/quote'
import { lineKey, MAX_QTY, useCart } from '@/stores/cart'

export default function PersonalizationPage() {
  const lang = useLang()
  const tr = (ar: string, en: string) => (lang === 'ar' ? ar : en)
  const [params] = useSearchParams()
  const productSlug = params.get('product') ?? undefined
  const collectionSlug = params.get('collection') ?? undefined
  const { data: collection } = useCollection(collectionSlug)
  const selected = useProduct(productSlug)
  const candidates = useProducts({
    personalizable: true,
    collection: params.get('collection') ?? undefined,
  })
  const product = productSlug
    ? selected.data
    : collectionSlug
      ? candidates.data?.results.find(
          (p) =>
            p.collection.slug === collectionSlug &&
            !p.is_full_set &&
            p.product_type === 'nameplates',
        )
      : undefined
  const { data: settings } = useSettings()
  const homePlateSource =
    settings?.home?.sections?.find((section) => section.key === 'signature')?.image ||
    NAMEPLATE_PHOTO.src
  const openQuote = useQuote((s) => s.openQuote)
  const add = useCart((s) => s.add)
  const navigate = useNavigate()
  const [name, setName] = useState(() => (params.get('name') ?? '').slice(0, 60))
  const [title, setTitle] = useState('')
  const [engraving, setEngraving] = useState(() => ['gold', 'silver', 'black'].includes(params.get('engraving') ?? '') ? params.get('engraving')! : 'gold')
  const [showPrice, setShowPrice] = useState(false)
  const [mode, setMode] = useState(() =>
    ['logo', 'signature'].includes(params.get('mode') ?? '') ? params.get('mode')! : 'name',
  )
  const [style, setStyle] = useState<EngravingStyle>(DEFAULT_ENGRAVING)
  // From the set page: its finish and quantity come along.
  const [pickedFinish, setFinish] = useState(() => params.get('finish') ?? '')
  const [files, setFiles] = useState<File[]>([])
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState(false)
  const fontLabel = useId()
  const formId = useId()
  const nameId = useId()
  const finishes = product?.finishes ?? []
  const finish =
    finishes.find((f) => f.slug === pickedFinish) ??
    finishes.find((f) => f.slug === product?.default_finish) ??
    finishes[0]
  // Resolve the actual component, rather than using the same sample for every set.
  const componentPlate = selected.data?.components.find(
    (piece) => piece.product_type === 'nameplates' || piece.slug === 'leyenda-letter-holder',
  )
  const collectionPlates = useProducts({
    type: 'nameplates',
    collection: product?.collection.slug ?? params.get('collection') ?? undefined,
    pageSize: 100,
  })
  const plateSlug =
    product?.product_type === 'nameplates'
      ? product.slug
      : product?.is_full_set
        ? componentPlate?.slug
        : collectionPlates.data?.results.find(
            (piece) => piece.collection.slug === product?.collection.slug,
          )?.slug
  const plateQuery = useProduct(plateSlug)
  const plate = plateQuery.data
  const plateImage =
    plate?.images_by_finish[finish?.slug ?? '']?.[0] ??
    plate?.images.find((image) => image.finish === finish?.slug) ??
    plate?.image ??
    componentPlate?.image
  const plateSource = plateImage?.renditions.large ?? plateImage?.src
  const hasProductContext = Boolean(productSlug || params.get('collection'))
  const fee = settings?.site.personalization_fee
  const line =
    product && product.in_stock !== false && product.is_personalizable
      ? cartLineFor(product, finish?.slug)
      : null
  const canBuy = mode === 'name' && !files.length && !notes.trim() && line && fee != null
  const quantity = Math.max(
    1,
    Math.min(product?.stock_left ?? MAX_QTY, MAX_QTY, Math.floor(Number(params.get('qty')) || 1)),
  )
  function buyWithoutEngraving() {
    if (!line) return
    const qty = Math.max(
      1,
      Math.min(product?.stock_left ?? MAX_QTY, MAX_QTY, Number(params.get('qty')) || 1),
    )
    useCart.getState().buyNow(line, qty)
    useCart.getState().closeDrawer()
    navigate(lp(lang, '/checkout'))
  }
  const isSet = Boolean(product?.is_full_set)
  // A standalone nameplate previews its parent set, never just the nameplate.
  const relatedSets = useProducts({ type: SETS_TYPE, collection: product?.collection.slug ?? collectionSlug, pageSize: 100 })
  const matchingSets = relatedSets.data?.results.filter((item) => item.collection.slug === (product?.collection.slug ?? collectionSlug)) ?? []
  const parentSet = useProduct(!isSet && matchingSets.length === 1 ? matchingSets[0].slug : undefined)
  const deskSet = isSet ? product : parentSet.data
  const deskFinish = deskSet?.finishes.find((item) => item.slug === finish?.slug)
    ?? deskSet?.finishes.find((item) => item.slug === deskSet.default_finish)
    ?? deskSet?.finishes[0] ?? null
  /** “Done”: the designed set goes to the cart, in place of the same set without a design,
   * and the visitor continues straight to checkout. */
  function finishDesign() {
    if (!line || fee == null) return
    const personalized = { ...line, unitPrice: line.unitPrice + fee, personalization: details }
    const key = lineKey(personalized)
    const { lines } = useCart.getState()
    const plain = lines.find(
      (l) => l.slug === line.slug && l.finish?.slug === line.finish?.slug && !l.personalization,
    )
    const requested = Number(params.get('qty'))
    const qty = Math.max(
      1,
      Math.min(product?.stock_left ?? MAX_QTY, MAX_QTY, requested || plain?.qty || 1),
    )
    useCart.setState({ lines: lines.filter((l) => l !== plain && l.key !== key) })
    add(personalized, qty, { silent: true })
    useCart.getState().closeDrawer()
    navigate(lp(lang, '/checkout'))
  }
  const details = {
    line1: name.trim(),
    line2: title.trim(),
    style,
    style_name: engravingFont(style).ar,
    base_finish: finish?.slug ?? '',
    engraving,
    surface: 'original',
    nameplate_product: plateSlug ?? '',
    nameplate_image:
      plateImage?.original ?? plateSource ?? (!hasProductContext ? homePlateSource : ''),
  }
  async function requestDesign(bespoke = false) {
    setBusy(true)
    try {
      const preview =
        mode === 'name' && name.trim() && (!hasProductContext || plateSource)
          ? await nameplateSnapshot(
              name.trim(),
              title.trim(),
              style,
              plateSource,
              homePlateSource,
              engraving,
            )
          : null
      openQuote({
        requestKind: 'personalization',
        requestDetails: {
          ...details,
          mode: bespoke && mode === 'name' && !name.trim() ? 'logo' : mode,
          notes,
        },
        files: preview && files.length < 3 ? [...files, preview] : files,
        product: product ? { slug: product.slug, name: product.name } : undefined,
        finish: finish ? { slug: finish.slug, name: finish.name } : undefined,
        quantity: Math.max(1, Math.min(MAX_QTY, Math.floor(Number(params.get('qty')) || 1))),
        collection:
          !product && collection ? { slug: collection.slug, name: collection.name } : undefined,
      })
    } finally {
      setBusy(false)
    }
  }
  if (
    productSlug &&
    product &&
    (!product.is_personalizable || (!product.is_full_set && product.product_type !== 'nameplates'))
  ) {
    return <Navigate to={lp(lang, `/products/${product.slug}`)} replace />
  }
  return (
    <div className="signature-page container-k">
      <BackButton
        sticky
        label={productSlug ? (isSet ? tr('رجوع للطقم', 'Back to set') : tr('رجوع للمنتج', 'Back to product')) : tr('رجوع للتصفح', 'Back to browsing')}
        fallback={
          productSlug
            ? `/products/${productSlug}${finish ? `?${new URLSearchParams({ finish: finish.slug })}` : ''}`
            : collectionSlug
              ? `/collections/${collectionSlug}`
              : '/sets'
        }
      />
      <nav aria-label={tr('مسار التصفح', 'Breadcrumb')} className="k-breadcrumb signature-crumb">
        <ol>
          <li>
            <Link to={lp(lang)}>{tr('الرئيسية', 'Home')}</Link>
          </li>
          <li aria-current="page">{tr('التخصيص', 'Personalization')}</li>
        </ol>
      </nav>
      <header className="signature-heading">
        <h1>{tr('خصّص لوحتك', 'Personalize your nameplate')}</h1>
        <p>
          {tr(
            'أضف اسمك ومسمّاك واختر تفاصيل النقش لتحصل على لوحة اسم فاخرة تعكس هويتك المهنية.',
            'Add your name and title and choose the engraving details for a fine nameplate that reflects your professional identity.',
          )}
        </p>
      </header>
      <div className="signature-workspace">
        <form
          id={formId}
          className="signature-controls"
          onSubmit={(event) => {
            event.preventDefault()
            if (canBuy) finishDesign()
            else void requestDesign()
          }}
        >
          <div
            className="signature-tabs"
            role="group"
            aria-label={tr('نوع التخصيص', 'Personalization type')}
          >
            {[
              ['name', 'الاسم', 'Name'],
              ['logo', 'الشعار', 'Logo'],
              ['signature', 'التوقيع', 'Signature'],
            ].map(([value, ar, en]) => (
              <button
                key={value}
                type="button"
                aria-pressed={mode === value}
                onClick={() => setMode(value)}
              >
                {tr(ar, en)}
              </button>
            ))}
          </div>
          {product && <small className="signature-product">{product.name}</small>}
          <div className="signature-desk-preview">
            {deskSet ? <TryOnDeskButton
              product={deskSet}
              finish={deskFinish}
              label={tr('شوف طقمك على مكتبك', 'See your set on your desk')}
              showUnavailable
              className="k-btn k-btn-outline"
            /> : <>
              <Link className="k-btn k-btn-primary" to={lp(lang, '/sets')}>
                {tr('اختَر طقمك أولًا لبدء التخصيص', 'Choose your set first to start personalizing')}
              </Link>
              <small className="signature-hint">
                {tr('اختَر الطقم لتخصيص لوحة الاسم الخاصة به.', 'Choose a set to personalize its nameplate.')}
              </small>
            </>}
          </div>
          {mode === 'name' ? (
            <>
              <label className="signature-row signature-name-entry" htmlFor={nameId}>
                <span>{tr('الاسم', 'Name')}</span>
                <input
                  id={nameId}
                  name="engravingName"
                  style={{ textAlign: lang === 'ar' ? 'right' : 'left' }}
                  type="text"
                  inputMode="text"
                  autoComplete="name"
                  enterKeyHint="done"
                  dir="auto"
                  className="field"
                  required
                  pattern=".*\S.*"
                  maxLength={60}
                  placeholder={tr('اكتب اسمك هنا', 'Type your name here')}
                  value={name}
                  // Virtual keyboards can set .value before dispatching input;
                  // onInput also catches these edits when React skips onChange.
                  onInput={(e) => setName(e.currentTarget.value)}
                  onChange={(e) => setName(e.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' && !event.nativeEvent.isComposing) {
                      event.preventDefault()
                      event.currentTarget.blur()
                    }
                  }}
                />
              </label>
              <label className="signature-row">
                <span>{tr('المسمى الوظيفي', 'Job title')}</span>
                <input
                  name="engravingTitle"
                  dir="auto"
                  style={{ textAlign: lang === 'ar' ? 'right' : 'left' }}
                  className="field"
                  maxLength={80}
                  placeholder={tr('المدير التنفيذي', 'Executive director')}
                  value={title}
                  onInput={(e) => setTitle(e.currentTarget.value)}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </label>
              <div className="signature-row">
                <span id={fontLabel}>{tr('خط الكتابة', 'Lettering')}</span>
                <FontPicker
                  value={style}
                  onChange={setStyle}
                  sample={name.trim() || tr('الاسم الكريم', 'Your name')}
                  labelId={fontLabel}
                />
                <small className="signature-hint">
                  {tr('اختر الخط وشاهد المعاينة', 'Pick a lettering and see the preview')}
                </small>
              </div>
            </>
          ) : (
            <p className="signature-mode-note">
              {tr(
                'ارفعوا ملف الشعار أو التوقيع في طلب التصميم الخاص أدناه؛ نراجعه ونرسل لكم عرض السعر والبروفة قبل التنفيذ.',
                'Upload your logo or signature below. We will review it and send a quote and artwork proof before production.',
              )}
            </p>
          )}
          {finishes.length > 0 && (
            <fieldset className="signature-row">
              <legend>{tr('التشطيب', 'Finish')}</legend>
              <div className="signature-choices">
                {finishes.map((f) => (
                  <button
                    className="choice"
                    type="button"
                    key={f.slug}
                    aria-pressed={finish?.slug === f.slug}
                    onClick={() => setFinish(f.slug)}
                  >
                    <i style={{ background: f.swatch_hex }}>
                      {finish?.slug === f.slug && <Check size={16} />}
                    </i>
                    {f.name}
                  </button>
                ))}
              </div>
            </fieldset>
          )}
          <fieldset className="signature-row">
            <legend>{tr('لون النقش', 'Engraving color')}</legend>
            <EngravingPicker value={engraving} onChange={setEngraving} />
            <small className="signature-hint">
              {tr(
                'لون الكتابة فقط يتغير؛ اللوحة الأصلية تظل كما هي وفارغة من الكتابة القديمة.',
                'Only the lettering color changes; the original plate is retained with the old lettering removed.',
              )}
            </small>
          </fieldset>
          <button
            type="button"
            className="k-btn k-btn-outline"
            aria-expanded={showPrice}
            onClick={() => setShowPrice(!showPrice)}
          >
            {tr('عرض قيمة التخصيص والإجمالي', 'View personalization price and total')}
          </button>
          {showPrice && (
            <dl className="signature-price" aria-live="polite">
              <div>
                <dt>{isSet ? tr('سعر الطقم', 'Set price') : tr('سعر القطعة', 'Piece price')}</dt>
                <dd>
                  {product?.price != null
                    ? formatPrice(product.price, lang)
                    : tr('حسب القطعة المختارة', 'Based on the selected piece')}
                </dd>
              </div>
              <div>
                <dt>{tr('تخصيص الاسم', 'Name engraving')}</dt>
                <dd>
                  {mode === 'name' && fee != null
                    ? formatPrice(fee, lang)
                    : tr('حسب عرض السعر', 'On quotation')}
                </dd>
              </div>
              <div>
                <dt>{tr('الإجمالي', 'Total')}</dt>
                <dd>
                  {canBuy
                    ? formatPrice((line.unitPrice + fee!) * quantity, lang)
                    : tr('حسب عرض السعر', 'On quotation')}
                </dd>
              </div>
            </dl>
          )}
          {selected.isError && (
            <p role="alert">
              {tr(
                'تعذر تحميل القطعة. يرجى إعادة المحاولة.',
                'Could not load the piece. Please retry.',
              )}{' '}
              <button type="button" onClick={() => void selected.refetch()}>
                {tr('إعادة المحاولة', 'Retry')}
              </button>
            </p>
          )}
          {line && (
            <button type="button" className="k-btn k-btn-outline" onClick={buyWithoutEngraving}>
              {tr('شراء بدون تخصيص الاسم', 'Buy without name engraving')}
            </button>
          )}
        </form>
        <section className="signature-preview" aria-labelledby="signature-preview-title">
          <h2 id="signature-preview-title">{tr('معاينة التخصيص', 'Personalization preview')}</h2>
          <div className="signature-preview-stage">
            {!hasProductContext || plateSource ? (
              <NameplatePhoto
                key={plateSource ?? 'sample'}
                src={hasProductContext ? plateSource : homePlateSource}
                productPhoto={Boolean(plateSource)}
                alt={plate?.name ?? componentPlate?.name ?? ''}
                name={mode === 'name' ? name.trim() : ''}
                title={mode === 'name' ? title.trim() : ''}
                style={style}
                engraving={engraving}
              />
            ) : (
              <p className="signature-plate-status" role="status">
                {selected.isLoading || plateQuery.isLoading
                  ? tr('جاري تحميل لوحة الاسم الخاصة بالطقم...', 'Loading this set’s nameplate...')
                  : tr(
                      'صورة لوحة الاسم غير متاحة حاليًا.',
                      'This nameplate photo is currently unavailable.',
                    )}
              </p>
            )}
          </div>
          <p className="signature-preview-note">{tr('معاينة مبدئية', 'Indicative preview')}</p>
        </section>
      </div>
      <section className="signature-custom" aria-labelledby="signature-custom-title">
        <div className="signature-custom-copy">
          <h2 id="signature-custom-title">{tr('طلب تصميم خاص', 'A bespoke design')}</h2>
          <p>
            {tr(
              'ارفع ملف الشعار أو التوقيع، وأضف ملاحظاتك لمراجعة التصميم وتسعيره.',
              'Upload your logo or signature and add your notes for the design to be reviewed and priced.',
            )}
          </p>
        </div>
        <RequestFiles files={files} onChange={setFiles} />
        <div className="signature-custom-notes">
          <label htmlFor="design-notes">{tr('ملاحظات التصميم', 'Design notes')}</label>
          <textarea
            id="design-notes"
            className="field"
            rows={3}
            maxLength={1000}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={tr(
              'مثال: استخدام الشعار بخط ذهبي، أو تعديلات خاصة في الحجم والموقع.',
              'For example: a gold logo, or a particular size and position.',
            )}
          />
        </div>
        <button
          type={canBuy ? 'submit' : 'button'}
          form={formId}
          className="k-btn k-btn-primary signature-custom-submit"
          disabled={busy || Boolean(productSlug && !selected.data)}
          onClick={canBuy ? undefined : () => void requestDesign(true)}
        >
          {canBuy && <ShoppingCart size={23} />}
          {canBuy
            ? tr('إكمال خطوات الشراء', 'Continue to checkout')
            : tr('طلب عرض سعر للتصميم الخاص', 'Request a quote for the bespoke design')}
        </button>
      </section>
      <section className="signature-process">
        <RuleTitle>{tr('خطوات التخصيص', 'Personalization steps')}</RuleTitle>
        <ol>
          {[
            {
              Icon: SlidersHorizontal,
              title: tr('اختيار التفاصيل', 'Choose the details'),
              body: tr(
                'حدد الاسم أو الشعار أو التوقيع، والخط والتشطيب المطلوب.',
                'Choose the name, logo or signature, lettering and finish.',
              ),
            },
            {
              Icon: CheckCheck,
              title: tr('اعتماد البروفة', 'Approve the artwork'),
              body: tr(
                'نشارككم بروفة التصميم للمراجعة والتأكيد على التفاصيل.',
                'Review the artwork proof and confirm the details.',
              ),
            },
            {
              Icon: Package,
              title: tr('التنفيذ', 'Production'),
              body: tr(
                'بعد اعتماد البروفة، يتم تنفيذ القطعة بأعلى جودة وإتقان.',
                'Your approved design is carefully crafted into your piece.',
              ),
            },
          ].map(({ Icon, title: heading, body }, i) => (
            <li key={i}>
              <Icon />
              <span className="signature-step-number">{i + 1}</span>
              <div>
                <h3>{heading}</h3>
                <p>{body}</p>
              </div>
            </li>
          ))}
        </ol>
        <p className="signature-proof">
          <CheckCheck />
          {tr('اعتماد البروفة قبل التنفيذ.', 'Artwork approval before production.')}
        </p>
      </section>
    </div>
  )
}
