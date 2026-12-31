import { NAMEPLATE_ORNAMENTS, ornamentPath } from '@/lib/nameplateDecoration'
import { ConsumerProtection } from '@/components/order/ConsumerProtection'
import { EngravingPicker } from '@/components/product/EngravingPicker'
import { BackButton } from '@/components/layout/BackButton'
import { TryOnDeskButton } from '@/components/product/TryOnDesk'
import { SETS_TYPE } from '@/lib/sets'
import { Check, CheckCheck, ChevronLeft, ChevronRight, Package, ShoppingCart, SlidersHorizontal } from 'lucide-react'
import { useId, useState, useEffect } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { FontPicker } from '@/components/product/FontPicker'
import { NameplatePhoto } from '@/components/product/NameplatePhoto'
import { RequestFiles } from '@/components/ui/RequestFiles'
import { RuleTitle } from '@/components/home/ShopBits'
import {
  DEFAULT_ENGRAVING,
  engravingFont,
  nameplateSnapshot,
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
  const openQuote = useQuote((s) => s.openQuote)
  const add = useCart((s) => s.add)
  const navigate = useNavigate()
  const [name, setName] = useState(() => (params.get('name') ?? '').slice(0, 60))
  const [title, setTitle] = useState('')
  const [engraving, setEngraving] = useState(() => ['gold', 'silver', 'black'].includes(params.get('engraving') ?? '') ? params.get('engraving')! : 'black')
  const [plateColor, setPlateColor] = useState('original')
  const [fontScale, setFontScale] = useState(1)
  const [ornament, setOrnament] = useState('none')
  const designOptions = { plate_color: plateColor, font_scale: fontScale, ornament }
  const [showPrice, setShowPrice] = useState(false)
  const [mode] = useState(() =>
    ['logo', 'signature'].includes(params.get('mode') ?? '') ? params.get('mode')! : 'name',
  )
  const [style, setStyle] = useState<EngravingStyle>(DEFAULT_ENGRAVING)
  // From the set page: its finish and quantity come along.
  const [pickedFinish, setFinish] = useState(() => params.get('finish') ?? '')
  const [files, setFiles] = useState<File[]>([])
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState(false)
  const [submitError, setSubmitError] = useState('')
  const [mobileStep, setMobileStep] = useState(0)
  const [isMobile, setIsMobile] = useState(() => typeof window !== 'undefined' && window.innerWidth <= 760)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 760px)')
    const onChange = () => setIsMobile(mq.matches)
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])
  const stepLabels = [
    tr('البيانات', 'Details'),
    tr('التصميم', 'Design'),
    tr('الإضافات', 'Extras'),
  ]
  const fontLabel = useId()
  const formId = useId()
  const nameId = useId()
  const finishes = product?.finishes ?? []
  const finish =
    finishes.find((f) => f.slug === pickedFinish) ??
    finishes.find((f) => f.slug === product?.default_finish) ??
    finishes[0]
  // Resolve the actual component, rather than using the same sample for every set.
  const componentPlates = selected.data?.slug === product?.slug
    ? selected.data?.components.filter((piece) => piece.product_type === 'nameplates') ?? []
    : []
  const componentPlate = componentPlates.length === 1 ? componentPlates[0] : undefined
  const plateSlug =
    product?.product_type === 'nameplates'
      ? product.slug
      : product?.is_full_set
        ? componentPlate?.slug
        : undefined
  const plateQuery = useProduct(plateSlug)
  const plate = plateQuery.data?.slug === plateSlug ? plateQuery.data : undefined
  const plateImage =
    plate?.images_by_finish[finish?.slug ?? '']?.[0] ??
    plate?.images.find((image) => image.finish === finish?.slug) ??
    plate?.image ??
    componentPlate?.image
  const plateSource = plateImage?.renditions.large ?? plateImage?.src
  const hasProductContext = Boolean(productSlug || params.get('collection'))
  const fee = product?.is_full_set ? 0 : settings?.site.personalization_fee
  const line =
    product && product.in_stock !== false && product.is_personalizable
      ? cartLineFor(product, finish?.slug)
      : null
  const canBuy = mode === 'name' && !files.length && !notes.trim() && line && fee != null && Boolean(plateSlug && plateSource)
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
    if (!canBuy || !line || fee == null || !name.trim()) return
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
    plate_color: plateColor,
    font_scale: String(fontScale),
    ornament,
    nameplate_product: plateSlug ?? '',
    nameplate_image:
      plateImage?.original ?? plateSource ?? '',
  }
  async function requestDesign() {
    if (busy) return
    if (product && (!name.trim() || !plateSlug || !plateSource || product.in_stock === false)) {
      setSubmitError(tr('اكتب الاسم وتأكد من توفر الطقم ولوحة الاسم قبل الشراء.', 'Enter the name and ensure the set and its nameplate are available before buying.'))
      return
    }
    setSubmitError('')
    setBusy(true)
    try {
      const preview =
        name.trim() && plateSource
          ? await nameplateSnapshot(
              name.trim(),
              title.trim(),
              style,
              plateSource,
              plateSource,
              engraving,
              files,
              designOptions,
            )
          : null
      if (product && !preview) {
        setSubmitError(tr('تعذر تجهيز صورة النيم تاج كاملة. تأكد من ظهور اللوحة والشعار في المعاينة ثم حاول مرة أخرى.', 'Could not prepare the full nameplate image. Check that the plate and logo appear in the preview and retry.'))
        return
      }
      openQuote({
        requestKind: 'personalization',
        purchaseIntent: Boolean(product),
        requestDetails: {
          ...details,
          intent: product ? 'purchase' : 'quote',
          mode,
          notes,
        },
        files,
        personalizationPreview: preview ?? undefined,
        product: product ? { slug: product.slug, name: product.name } : undefined,
        finish: finish ? { slug: finish.slug, name: finish.name } : undefined,
        quantity: Math.max(1, Math.min(MAX_QTY, Math.floor(Number(params.get('qty')) || 1))),
        collection:
          !product && collection ? { slug: collection.slug, name: collection.name } : undefined,
      })
    } catch {
      setSubmitError(tr('تعذر تجهيز الطلب. حاول مرة أخرى؛ بياناتك ما زالت محفوظة هنا.', 'Could not prepare your request. Please retry; your details are still here.'))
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
            if (canBuy && !isSet) finishDesign()
            else void requestDesign()
          }}
        >
          {isMobile && (
            <div className="sig-step-tabs" role="tablist" aria-label={tr('خطوات التخصيص', 'Personalization steps')}>
              {stepLabels.map((label, i) => (
                <button key={i} type="button" role="tab" aria-selected={mobileStep === i} onClick={() => setMobileStep(i)}>{label}</button>
              ))}
            </div>
          )}
          {product && <small className="signature-product">{product.name}</small>}
          {/* Step 0: البيانات — name, title, font */}
          <div className={isMobile ? `sig-step-panel${mobileStep === 0 ? '' : ' sig-step-hidden'}` : undefined}>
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
          </div>
          {/* Step 1: التصميم — finish, engraving, plate color, font size, ornaments */}
          <div className={isMobile ? `sig-step-panel${mobileStep === 1 ? '' : ' sig-step-hidden'}` : undefined}>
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
            </fieldset>
            <fieldset className="signature-row">
              <legend>{tr('لون اللوحة', 'Plate color')}</legend>
              <div className="signature-choices">
                {(['original', 'gold', 'silver'] as const).map(color => (
                  <button className="choice" type="button" key={color} aria-pressed={plateColor === color} onClick={() => setPlateColor(color)}>
                    {color === 'original' ? tr('لون اللوحة الأصلي', 'Original plate') : color === 'gold' ? tr('ذهبي', 'Gold') : tr('فضي', 'Silver')}
                  </button>
                ))}
              </div>
            </fieldset>
            <label className="signature-row">
              <span>{tr('حجم الكتابة', 'Lettering size')} — {Math.round(fontScale * 100)}%</span>
              <input name="fontScale" type="range" min="70" max="130" step="5" value={Math.round(fontScale * 100)} onChange={e => setFontScale(Number(e.target.value) / 100)} />
              <small className="signature-hint">{tr('تكبير وتصغير الاسم والمسمى مع الحفاظ على حدود مساحة الكتابة.', 'Resize the name and title within the lettering area.')}</small>
            </label>
            <fieldset className="signature-row">
              <legend>{tr('زخارف اللوحة', 'Plate ornaments')}</legend>
              <div className="signature-ornaments">
                <button type="button" className="choice" aria-pressed={ornament === 'none'} onClick={() => setOrnament('none')}>{tr('بدون زخرفة إضافية', 'No added ornament')}</button>
                {NAMEPLATE_ORNAMENTS.map(item => (
                  <button type="button" className="choice" key={item.id} aria-pressed={ornament === item.id} onClick={() => setOrnament(item.id)}>
                    <svg viewBox={`-1 -1 ${item.width + 2} ${item.height + 2}`} aria-hidden="true"><path d={ornamentPath(item)} fill="none" stroke="currentColor" strokeWidth="0.8" vectorEffect="non-scaling-stroke" /></svg>
                    <span>{tr('زخرفة', 'Ornament')} {item.id.replace('cad-', '')}</span>
                  </button>
                ))}
              </div>
            </fieldset>
          </div>
          {/* Step 2: الإضافات — logo, notes, price, buy */}
          <div className={isMobile ? `sig-step-panel${mobileStep === 2 ? '' : ' sig-step-hidden'}` : undefined}>
            <div className="signature-row">
              <span>{tr('الشعار أو التوقيع (اختياري)', 'Logo or signature (optional)')}</span>
              <RequestFiles files={files} onChange={setFiles} imagesOnly />
              <small className="signature-hint">{tr('الشعار يظهر على اللوحة ويُحفظ في صورة التصميم الكاملة. لملفات PDF أو AI صدّر الشعار كصورة PNG أو SVG أولًا.', 'Your logo appears on the plate and is saved in the full design. Export PDF or AI artwork as PNG or SVG first.')}</small>
            </div>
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
                    {fee != null
                      ? fee === 0 ? tr('مجاني', 'Free') : formatPrice(fee, lang)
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
            {fee === 0 && (
              <p className="signature-hint">{tr('التخصيص بالاسم والمسمى الوظيفي والشعار مجاني مع الطقم.', 'Name, job-title and logo personalization is included free with the set.')}</p>
            )}
            <button type="submit" className="k-btn k-btn-primary signature-buy" disabled={busy || Boolean(productSlug && (!selected.data || !plateSource || !plateSlug || product?.in_stock === false))}>
              <ShoppingCart size={23} />
              {busy ? tr('جاري تجهيز الطلب...', 'Preparing request...') : product ? tr('شراء', 'Buy') : tr('إرسال طلب التخصيص', 'Submit personalization request')}
            </button>
            {submitError && <p role="alert" className="text-danger">{submitError}</p>}
            {product && !line && product.price == null && (
              <p className="signature-hint">{tr('التخصيص مجاني. نؤكد معك سعر الطقم والتوصيل بعد استلام طلب الشراء.', 'Personalization is free. We will confirm the set price and delivery after receiving your purchase request.')}</p>
            )}
            {line && (
              <button type="button" className="k-btn k-btn-outline" onClick={buyWithoutEngraving}>
                {tr('شراء بدون تخصيص الاسم', 'Buy without name engraving')}
              </button>
            )}
          </div>
          {/* Mobile step navigation */}
          {isMobile && (
            <div className="sig-step-nav">
              {mobileStep < 2 ? (
                <button type="button" className="k-btn k-btn-primary" onClick={() => setMobileStep(mobileStep + 1)}>
                  {mobileStep === 0 ? tr('التالي للتصميم', 'Next to design') : tr('التالي للإضافات', 'Next to extras')}
                  {lang === 'ar' ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
                </button>
              ) : (
                <button type="submit" className="k-btn k-btn-primary signature-buy" disabled={busy || Boolean(productSlug && (!selected.data || !plateSource || !plateSlug || product?.in_stock === false))}>
                  <ShoppingCart size={23} />
                  {busy ? tr('جاري تجهيز الطلب...', 'Preparing request...') : product ? tr('شراء', 'Buy') : tr('إرسال طلب التخصيص', 'Submit personalization request')}
                </button>
              )}
            </div>
          )}
        </form>
        <section className="signature-preview" aria-labelledby="signature-preview-title">
          <h2 id="signature-preview-title">{tr('معاينة التخصيص', 'Personalization preview')}</h2>
          <div className="signature-preview-stage">
            {plateSource ? (
              <NameplatePhoto
                key={plateSource}
                src={plateSource}
                productPhoto
                alt={plate?.name ?? componentPlate?.name ?? ''}
                name={name.trim()}
                title={title.trim()}
                style={style}
                engraving={engraving}
                logos={files}
                options={designOptions}
              />
            ) : !hasProductContext ? (
              <div className="signature-plate-status">
                <p>{tr('اختَر طقمك لعرض لوحة الاسم الخاصة به وتخصيصها.', 'Choose your set to preview and personalize its own nameplate.')}</p>
                <Link className="k-btn k-btn-primary" to={lp(lang, '/sets')}>
                  {tr('اختَر طقمك', 'Choose your set')}
                </Link>
              </div>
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
          <h2 id="signature-custom-title">{tr('ملاحظات التخصيص', 'Personalization notes')}</h2>
          <p>
            {tr(
              'أضف أي تعليمات خاصة بمكان الشعار أو تنسيق الاسم؛ تُرسل مع طلبك.',
              'Add instructions for the logo position or name layout; these are sent with your request.',
            )}
          </p>
        </div>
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
          type="submit"
          form={formId}
          className="k-btn k-btn-primary signature-custom-submit"
          disabled={busy || Boolean(productSlug && !selected.data)}
        >
          {product ? tr('شراء بالتخصيص', 'Buy with personalization') : tr('إرسال طلب التخصيص', 'Submit personalization request')}
        </button>
      </section>
      <ConsumerProtection />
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
