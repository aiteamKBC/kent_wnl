import { ActionGate } from '@/components/product/ActionGate'
import { CatalogImage } from '@/components/product/CatalogImage'
import { CatalogueSpecifications } from '@/components/product/CatalogueSpecifications'
import { studioImage, studioImageUrl } from '@/lib/studioImages'
import { backdropAttributes, stageAttributes } from '@/lib/productPresentation'
import { BackButton } from "@/components/layout/BackButton";
import {
  Box,
  Check,
  CreditCard,
  HandHeart,
  Images,
  Layers,
  Pencil,
  ShoppingCart,
  Trash2,
  X,
  ZoomIn,
} from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useSearchParams, useNavigate } from "react-router-dom";
import { Availability, Price } from "@/components/home/ShopBits";
import { AccordionItem } from "@/components/ui/Accordion";
import { QtyStepper } from "@/components/ui/QtyStepper";
import { SwatchDot } from "@/components/ui/Swatch";
import { cx, formatNumber } from "@/lib/format";
import type { Lang } from "@/lib/i18n-config";
import { useSetColors, useAllSets, viewerColors } from "@/lib/setColors";
import { configurationOptions, configurationLabels, SET_CONFIGURATIONS } from '@/lib/setConfigurations';
import { useInlineColor } from "@/lib/useInlineColor";
import { cartLineFor, selectionCartLineFor, setTitle } from "@/lib/shop";
import { ConsumerProtection } from '@/components/order/ConsumerProtection'
import { useCartToggle } from "@/lib/useCartToggle";
import type {
  Finish,
  ProductDetail,
  ProductImage,
  SetComponent,
} from "@/lib/types";
import { lp, useLang } from "@/lib/useLang";
import { useCart } from "@/stores/cart";
import { NameplatePhoto } from "./NameplatePhoto";
import { ProductGallery } from "./ProductGallery";
import { ProductMedia, type MediaView } from "./ProductMedia";
import { TryOnDeskButton } from "./TryOnDesk";
import { SetAlbum, type AlbumPhoto } from "./SetAlbum";
import '@/styles/set-detail-reference.css'

/** Arabic counted nouns: 1 طقم, 2 طقمان, 3–10 أطقم, 11+ طقمًا. */
function counted(
  n: number,
  lang: Lang,
  ar: [string, string, string, string],
  en: [string, string],
) {
  const num = formatNumber(n, lang);
  if (lang === "en") return `${num} ${n === 1 ? en[0] : en[1]}`;
  if (n === 1) return `${num} ${ar[0]}`;
  if (n === 2) return ar[1];
  return `${num} ${n <= 10 ? ar[2] : ar[3]}`;
}

function FinishTile({
  finish,
  selected,
  onSelect,
}: {
  finish: Finish;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <li>
      <button
        type="button"
        className={cx("finish-tile", selected && "is-selected")}
        aria-pressed={selected}
        onClick={onSelect}
      >
        <span
          className="finish-tile-swatch"
          style={{
            background: finish.swatch_image
              ? `center/cover url(${finish.swatch_image})`
              : `linear-gradient(135deg, ${finish.swatch_hex} 0 55%, color-mix(in srgb, ${finish.swatch_hex} 55%, #000) 55%)`,
          }}
        >
          {selected && (
            <i aria-hidden="true">
              <Check size={12} strokeWidth={2.4} />
            </i>
          )}
        </span>
        <span className="finish-tile-name">{finish.name}</span>
      </button>
    </li>
  );
}

/** “Add to cart”, or “remove from cart” once the item is in it, with a matching icon. */
function CartToggleButton({
  inCart,
  onClick,
  label,
  disabled = false,
}: {
  inCart: boolean;
  onClick: () => void;
  /** The item's name, for screen readers. */
  label: string;
  disabled?: boolean;
}) {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const Icon = inCart ? Trash2 : ShoppingCart;
  return (
    <button
      type="button"
      className={cx("k-btn k-btn-outline set-detail-cart", inCart && "is-in-cart")}
      disabled={disabled}
      title={disabled ? tr("الشراء غير متاح لهذه القطعة حاليًا", "Purchase is currently unavailable for this item") : undefined}
      aria-label={
        inCart
          ? tr(`إزالة ${label} من السلة`, `Remove ${label} from cart`)
          : tr(`أضف ${label} إلى السلة`, `Add ${label} to cart`)
      }
      onClick={onClick}
    >
      <Icon size={16} strokeWidth={1.6} aria-hidden="true" />
      {inCart
        ? tr("إزالة من السلة", "Remove from cart")
        : tr("أضف إلى السلة", "Add to cart")}
    </button>
  );
}

function PieceCard({
  piece,
  set,
  shown,
  onShow,
  onColor,
  busy,
}: {
  piece: SetComponent;
  set: ProductDetail;
  /** True while this piece fills the set's main viewer. */
  shown: boolean;
  /** Select this piece and show its photo first. */
  onShow: () => void;
  onColor: (slug: string, finish: string) => void;
  busy: boolean;
}) {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const to = lp(lang, `/products/${piece.slug}`);
  const colors = piece.color_variants?.length
    ? piece.color_variants
    : (piece.finishes ?? []).map((finish) => ({ slug: piece.slug, finish }));
  const image = studioImage(piece.image);
  const canBuy =
    piece.is_available &&
    piece.is_purchasable &&
    piece.price !== null &&
    piece.in_stock;
  const cart = useCartToggle(
    piece.is_available
      ? {
          slug: piece.slug,
          name: piece.name,
          collection: piece.collection?.name ?? set.collection.name,
          finish: piece.finish
            ? {
                slug: piece.finish.slug,
                name: piece.finish.name,
                hex: piece.finish.swatch_hex,
              }
            : null,
          image: image?.renditions.thumb ?? image?.src ?? null,
          unitPrice: piece.price,
          purchasable: Boolean(canBuy),
        }
      : null,
  );
  return (
    <article className={cx("piece-card", shown && "is-shown")}>
      <div className="piece-card-body">
        <h3>{piece.name}</h3>
        {piece.is_available && colors.length > 1 && (
          <details className="piece-color-options">
          <summary>{tr('الألوان', 'Colors')} <SwatchDot finish={piece.finish ?? colors[0].finish} size={13} /></summary>
          <ul
            className="shop-swatches"
            aria-label={tr("الألوان المتاحة", "Available finishes")}
          >
            {colors.map(({ slug, finish: f }) => (
              <li key={`${slug}-${f.slug}`}>
                <button type="button"
                  onClick={() => onColor(slug, f.slug)}
                  aria-label={f.name}
                  title={f.name}
                  aria-current={slug === piece.slug && f.slug === piece.finish?.slug ? 'true' : undefined}
                >
                  <SwatchDot finish={f} size={16} />
                </button>
              </li>
            ))}
          </ul>
          </details>
        )}
        <Availability inStock={piece.is_available && piece.in_stock} className="is-plain" />
        <dl>
          {piece.price !== null && <div>
            <dt>{tr("السعر:", "Price:")}</dt>
            <dd>{piece.price === null ? tr("السعر عند الطلب", "Price on request") : `${formatNumber(piece.price, lang)} ${tr("ج.م", "EGP")}`}</dd>
          </div>}
          {piece.dimensions && <div>
            <dt>{tr("المقاس:", "Size:")}</dt>
            <dd className="num">{piece.dimensions || "—"}</dd>
          </div>}
          {piece.quantity > 1 && <div>
            <dt>{tr("داخل الطقم:", "In the set:")}</dt>
            <dd className="num">{formatNumber(piece.quantity, lang)}</dd>
          </div>}
        </dl>
        <div className="piece-card-actions">
          {piece.sold_individually && <ActionGate group="pieces" action="cart"><CartToggleButton
            inCart={cart.inCart}
            disabled={!piece.is_available || busy}
            onClick={() => cart.toggle()}
            label={piece.name}
          /></ActionGate>}
          {piece.is_available ? (
            <Link to={to} className="k-btn k-btn-outline">
              {tr("تفاصيل القطعة", "Piece details")}
            </Link>
          ) : null}
        </div>
      </div>
      {image ? (
        <button
          type="button"
          className="piece-card-media is-button"
          {...stageAttributes({is_full_set:false,product_type:piece.product_type}, piece.image)}
          onClick={onShow}
          aria-pressed={shown}
          aria-label={tr(
            `عرض ${piece.name} في الصورة الكبيرة`,
            `Show ${piece.name} in the large photo`,
          )}
        >
          <CatalogImage
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1024px) 220px, (min-width: 640px) 30vw, 40vw"
            alt=""
            loading="lazy"
          />
          <span className="piece-card-zoom" aria-hidden="true">
            <ZoomIn size={16} strokeWidth={1.6} />
          </span>
        </button>
      ) : (
        <div className="piece-card-media" />
      )}
    </article>
  );
}

/** Full-set page from the approved design (22): the set, its pieces, contents and care. */
export function SetDetail({ product: originalProduct }: { product: ProductDetail }) {
  const setColor = useInlineColor(originalProduct.slug);
  const product = setColor.selected?.product ?? originalProduct;
  const [pieceChoices, setPieceChoices] = useState<{ owner: string; items: Record<number, { product: ProductDetail; finish: string }> }>({ owner: product.slug, items: {} });
  const choices = pieceChoices.owner === product.slug ? pieceChoices.items : {};
  const navigate = useNavigate();
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const { t } = useTranslation();
  const buyNow = useCart((s) => s.buyNow);
  // Its own finishes plus the other colours the same set comes in (each opens its own page).
  const colors = useSetColors(product);
  const { data: allSets } = useAllSets();
  const configurations = configurationOptions(product, allSets?.results ?? []);
  const [params] = useSearchParams();
  const [picked, setPicked] = useState<string | null>(() => {
    const requested = params.get("finish");
    return product.finishes.some((f) => f.slug === requested)
      ? requested
      : null;
  });
  const [qty, setQty] = useState(1);
  // A piece the visitor asked to see larger: its photo takes the set's main photo.
  const [shownPiece, setShownPiece] = useState<number | null>(null);
  const pieceColor = useInlineColor(product.slug);
  // “Personalize your set”: the main photo becomes the nameplate, as on the home page.
  const [signature, setSignature] = useState(false);
  const galleryRef = useRef<HTMLDivElement>(null);
  const [albumOpen, setAlbumOpen] = useState(false);
  const finish =
    picked && product.finishes.some((f) => f.slug === picked)
      ? picked
      : (setColor.selected?.finish ?? product.default_finish ?? product.finishes[0]?.slug ?? null);
  const title = setTitle(product, lang);
  const personalizationUrl = lp(lang, `/personalization?${new URLSearchParams({
    product: product.slug,
    ...(finish ? { finish } : {}),
    qty: String(qty),
  })}`);
  const nameplate = product.components.find((piece) =>
    piece.product_type === 'nameplates'
  );
  const inStock = product.in_stock !== false;
  const line = inStock ? cartLineFor(product, finish) : null;
  const heroCart = useCartToggle(selectionCartLineFor(product, finish));

  const images = useMemo<ProductImage[]>(() => {
    const byFinish = finish ? product.images_by_finish[finish] : undefined;
    const all = byFinish?.length ? byFinish : product.images;
    const gallery = [all.find((image) => image.is_primary) ?? all[0]].filter(
      (image): image is ProductImage => Boolean(image),
    );
    // The admin's studio photo leads, as on the set cards.
    return product.card_image && !picked && !setColor.selected
      ? [
          { ...product.card_image, id: -1, finish: null, is_primary: true },
          ...gallery,
        ]
      : gallery;
  }, [product, finish, picked, setColor.selected]);

  const components = product.components.map((base, index): SetComponent => {
    const choice = choices[index];
    if (!choice) return base;
    const item = choice.product;
    const selected = item.finishes.find((f) => f.slug === choice.finish) ?? item.finishes[0] ?? null;
    const photos = item.images_by_finish[choice.finish]?.length ? item.images_by_finish[choice.finish] : item.images;
    return { ...base, collection: item.collection, slug: item.slug, name: item.name, finish: selected, finishes: item.finishes, image: photos[0] ?? item.image, price: item.price, dimensions: item.dimensions, in_stock: item.in_stock !== false, is_purchasable: item.is_purchasable, sold_individually: item.sold_individually, model_3d: item.model_3d, color_variants: item.color_variants };
  });
  const baseShown = shownPiece !== null ? components[shownPiece] : undefined;
  const selectedChoice = shownPiece !== null ? choices[shownPiece] : undefined;
  const selectedPiece = selectedChoice?.product;
  const pieceFinish = selectedPiece?.finishes.find((f) => f.slug === selectedChoice?.finish) ?? selectedPiece?.finishes[0] ?? null;
  const pieceImages = selectedPiece ? (selectedPiece.images_by_finish[pieceFinish?.slug ?? '']?.length ? selectedPiece.images_by_finish[pieceFinish!.slug] : selectedPiece.images) : [];
  const shown = baseShown && selectedPiece ? { ...baseShown, slug: selectedPiece.slug, name: selectedPiece.name, finish: pieceFinish, image: pieceImages[0] ?? null, price: selectedPiece.price, in_stock: selectedPiece.in_stock !== false, model_3d: selectedPiece.model_3d, color_variants: selectedPiece.color_variants } : baseShown;
  const displayedProduct = selectedPiece ?? shown ?? product;
  const displayedColors = viewerColors(colors, shown);
  const displayedColorState = shown ? pieceColor : setColor;
  const pieceLine = selectedPiece ? selectionCartLineFor(selectedPiece, pieceFinish?.slug) : null;
  const selectedPieceCart = useCartToggle(pieceLine);
  const galleryImages: ProductImage[] = selectedPiece ? pieceImages : shown?.image
    ? [{ ...shown.image, id: -2, alt: shown.image.alt || shown.name }]
    : shown ? [] : images;
  // The album: the set's photos (in the chosen finish), then one photo per piece.
  const album: AlbumPhoto[] = (() => {
    const seen = new Set<string>();
    const photos: AlbumPhoto[] = [];
    const push = (
      key: string,
      image: AlbumPhoto["image"] | null,
      caption: string,
    ) => {
      if (!image || seen.has(image.src)) return;
      seen.add(image.src);
      photos.push({ key, image, caption });
    };
    images.forEach((img, i) => push(`set-${img.id}-${i}`, img, product.name));
    components.forEach((c, i) => push(`piece-${c.slug}-${i}`, c.image, c.name));
    return photos;
  })();
  const selectPieceColor = async (i: number, slug: string, finish: string) => {
    const choice = await pieceColor.select(slug, finish);
    if (choice) setPieceChoices((previous) => ({ owner: product.slug, items: { ...(previous.owner === product.slug ? previous.items : {}), [i]: choice } }));
  };
  const showPiece = (i: number | null) => {
    const item = i !== null ? components[i] : undefined;
    if (item && !choices[i!]) void selectPieceColor(i!, item.slug, item.finish?.slug ?? item.finishes?.[0]?.slug ?? '');
    setShownPiece(i);
    setSignature(i === null);
    setMediaView("photos");
    bringGalleryIntoView();
  };
  // The shared 3D button converts the currently selected set or piece.
  const [mediaView, setMediaView] = useState<MediaView>("photos");
  const [mediaAttempt, setMediaAttempt] = useState(0);
  const show3d = () => {
    setMediaAttempt((attempt) => attempt + 1);
    setSignature(false);
    setMediaView("3d");
    bringGalleryIntoView();
  };
  function bringGalleryIntoView() {
    const gallery = galleryRef.current;
    if (!gallery) return;
    // Bring the large photo into view below the sticky header (it sits above the pieces).
    const header =
      document.querySelector("header")?.getBoundingClientRect().bottom ?? 0;
    const top = gallery.getBoundingClientRect().top - Math.max(header, 0) - 16;
    if (top < 0 || top > window.innerHeight * 0.4) {
      const reduce = window.matchMedia(
        "(prefers-reduced-motion: reduce)",
      ).matches;
      window.scrollTo({
        top: window.scrollY + top,
        behavior: reduce ? "auto" : "smooth",
      });
    }
  }
  const units = product.piece_count ?? components.reduce((n, c) => n + c.quantity, 0);
  const unitsText = counted(
    units,
    lang,
    ["قطعة", "قطعتان", "قطع", "قطعة"],
    ["piece", "pieces"],
  );
  const careImage = product.images.find((i) => i.id !== images[0]?.id) ?? null;

  return (
    <div className="set-detail set-reference container-k">
      <BackButton sticky fallback="/sets" label={tr("رجوع لكل الأطقم", "Back to all sets")} />
      <div className="set-detail-top">
        <nav
          aria-label={tr("مسار التصفح", "Breadcrumb")}
          className="k-breadcrumb"
        >
          <ol>
            <li>
              <Link to={lp(lang)}>{tr("الرئيسية", "Home")}</Link>
            </li>
            <li>
              <Link to={lp(lang, "/sets")}>
                {tr("الأطقم والمجموعات", "Sets & collections")}
              </Link>
            </li>
            <li aria-current="page">{title}</li>
          </ol>
        </nav>
      </div>

      <div className="set-detail-hero">
        <div className="set-detail-info">
          <h1>
            {lang === "ar" ? (
              <>
                طقم <span>{title}</span>
              </>
            ) : (
              <>
                <span>{title}</span> set
              </>
            )}
          </h1>
          <p className="set-reference-count">{unitsText}</p>
          <div className="set-detail-price">
            <div>
              <span>{tr("سعر الطقم فقط", "Set price")}</span>
              <Price value={product.price} note={false} className="is-large" />
            </div>
            <i aria-hidden="true" />
            <div>
              <Availability inStock={inStock} className="is-plain" />
              {product.stock_left != null && product.stock_left > 0 && (
                <span className="set-detail-stock">
                  {counted(
                    product.stock_left,
                    lang,
                    ["طقم", "طقمان", "أطقم", "طقمًا"],
                    ["set", "sets"],
                  )}
                </span>
              )}
            </div>
          </div>

          {(product.short_description || product.description) && <div className="set-reference-intro"><CatalogueSpecifications materials="" description={product.short_description || product.description} lang={lang} /></div>}
          {displayedColors.length > 0 && (
            <div className="set-detail-field" id="finish">
              <span className="set-detail-label">
                {shown ? tr('ألوان القطعة المعروضة', 'Displayed piece colours') : tr("الألوان المتاحة", "Available colours")}
              </span>
              <ul className="finish-tiles">
                {displayedColors.map((c) => <FinishTile
                  key={`${c.slug}:${c.finish.slug}`}
                  finish={c.finish}
                  selected={c.current && (shown ? c.finish.slug === shown.finish?.slug : c.finish.slug === finish)}
                  onSelect={() => {
                    if (shown && shownPiece !== null) {
                      setMediaView('photos');
                      void selectPieceColor(shownPiece, c.slug, c.finish.slug);
                      return;
                    }
                    pieceColor.reset(); setShownPiece(null); setSignature(false); setMediaView('photos');
                    setPicked(null); void setColor.select(c.slug, c.finish.slug);
                  }}
                />)}
              </ul>
              {displayedColorState.busy && <small role="status">{shown ? tr('جارٍ تحديث لون القطعة…', 'Updating piece color…') : tr('جارٍ تحديث لون الطقم…', 'Updating set color…')}</small>}
              {displayedColorState.error && <small role="alert">{tr('تعذر تحميل اللون، حاولي مرة أخرى.', 'Unable to load color. Please retry.')}</small>}
            </div>
          )}

          {configurations.length > 1 && (
            <details className="set-detail-field set-configuration-options" aria-busy={setColor.busy}>
              <summary>{tr('تجهيز الطقم', 'Set configuration')} · {unitsText}</summary>
              <div className="flex flex-wrap gap-2" role="group" aria-label={tr('تجهيز الطقم', 'Set configuration')}>
                {configurations.map(option => (
                  <button key={option.kind} type="button" className="k-btn k-btn-outline"
                    disabled={setColor.busy}
                    aria-pressed={SET_CONFIGURATIONS[product.slug]?.kind === option.kind}
                    onClick={() => {
                      pieceColor.reset(); setShownPiece(null); setSignature(false); setMediaView('photos'); setPicked(null);
                      void setColor.select(option.product.slug, option.product.finishes[0]?.slug ?? '');
                    }}>
                    {tr(...configurationLabels[option.kind])}
                    {' · '}{option.product.price === null ? tr('السعر عند الطلب', 'Price on request') : `${formatNumber(option.product.price, lang)} ${tr('ج.م', 'EGP')}`}
                    {option.changesColor && <small> ({option.product.finishes[0]?.name})</small>}
                  </button>
                ))}
              </div>
              <small>{tr('السعر والصورة والمحتويات حسب التجهيز واللون المختارين.', 'Price, photo and contents reflect the selected configuration and color.')}</small>
              {SET_CONFIGURATIONS[product.slug]?.kind === 'nameplate' && SET_CONFIGURATIONS[product.slug]?.color === 'brown' && (
                <div className="flex flex-wrap gap-2 mt-2" aria-label={tr('شكل لوحة الاسم', 'Nameplate shape')}>
                  {(allSets?.results ?? []).filter(item => ['leyenda-brown-oval-set', 'leyenda-brown-nameplate-set'].includes(item.slug)).map(item => (
                    <button key={item.slug} type="button" className="k-btn k-btn-outline" aria-pressed={product.slug === item.slug}
                      onClick={() => { pieceColor.reset(); setShownPiece(null); setSignature(false); setMediaView('photos'); setPicked(null); void setColor.select(item.slug, item.finishes[0]?.slug ?? ''); }}>
                      {item.slug === 'leyenda-brown-oval-set' ? tr('لوحة بيضاوية', 'Oval nameplate') : tr('لوحة مستطيلة', 'Rectangular nameplate')}
                    </button>
                  ))}
                </div>
              )}
            </details>
          )}

          {!configurations.length && product.related?.some((item) => item.is_full_set) && (
            <div className="set-detail-field">
              <span className="set-detail-label">{tr('اختيارات الطقم', 'Set options')}</span>
              <div className="flex flex-wrap gap-2">
                <span className="k-btn k-btn-outline" aria-current="true">{product.name}</span>
                {product.related.filter((item) => item.is_full_set).map((item) => (
                  <Link key={item.slug} className="k-btn k-btn-outline" to={lp(lang, `/products/${item.slug}`)}>
                    {item.name}
                  </Link>
                ))}
              </div>
            </div>
          )}

          {inStock && (
            <div className="set-detail-field is-row">
              <span className="set-detail-label">
                {tr("الكمية", "Quantity")}
              </span>
              <QtyStepper
                value={qty}
                onChange={setQty}
                max={product.stock_left ?? 20}
              />
            </div>
          )}

          <div className="set-detail-actions">
            {/* Priced items proceed to checkout; other available sets request price confirmation. */}
            <ActionGate group="sets" action="buy"><button
              type="button"
              className="k-btn k-btn-primary set-detail-buy"
              disabled={!inStock || setColor.busy}
              aria-describedby={line ? undefined : "set-buy-note"}
              onClick={() => {
                if (!inStock) return;
                buyNow(selectionCartLineFor(product, finish), Math.min(qty, product.stock_left ?? 20));
                navigate(lp(lang, "/checkout"));
              }}
            >
              <CreditCard size={18} strokeWidth={1.5} aria-hidden="true" />
              {tr("اشترِ الآن", "Buy now")}
            </button></ActionGate>
            <ActionGate group="sets" action="cart"><CartToggleButton
              inCart={heroCart.inCart}
              disabled={setColor.busy}
              onClick={() =>
                heroCart.toggle(Math.min(qty, product.stock_left ?? 20))
              }
              label={product.name}
            /></ActionGate>
            <div className="set-detail-extras">
              {/* Opens the design page for this set, with the chosen finish and quantity. */}
              {product.is_personalizable ? (
                <ActionGate group="sets" action="personalize"><Link className="k-btn k-btn-outline set-detail-personalize" to={personalizationUrl}>
                  <Pencil size={18} strokeWidth={1.5} aria-hidden="true" />
                  {tr("خصص طقمك", "Personalize your set")}
                </Link></ActionGate>
              ) : (
                <ActionGate group="sets" action="personalize"><button
                  type="button"
                  className="k-btn k-btn-outline set-detail-personalize"
                  disabled
                  title={tr("التخصيص غير متاح لهذا الطقم حاليًا", "Personalization is currently unavailable for this set")}
                >
                  <Pencil size={18} strokeWidth={1.5} aria-hidden="true" />
                  {tr("خصص طقمك", "Personalize your set")}
                </button></ActionGate>
              )}
              {/* Use the selected piece's model, or the full set when no piece is selected. */}
              <ActionGate group="sets" action="model_3d"><button
                type="button"
                className="k-btn k-btn-outline set-detail-3d"
                onClick={show3d}
                aria-pressed={mediaView === "3d" && !signature}
                disabled={!displayedProduct.model_3d}
                title={
                  displayedProduct.model_3d
                    ? undefined
                    : tr(
                        "النموذج ثلاثي الأبعاد للعنصر المعروض قريبًا",
                        "The 3D model for the displayed item is coming soon",
                      )
                }
              >
                <Box size={18} strokeWidth={1.5} aria-hidden="true" />
                {tr("مشاهدة 3D", "View in 3D")}
              </button></ActionGate>

            </div>
            {!line && (
              <p id="set-buy-note" className="set-detail-buy-note">
                {inStock
                  ? tr("يمكنك إرسال طلب الشراء الآن؛ نؤكد السعر والتوصيل معك قبل التنفيذ. لتسجيل النقش اختاري «خصّص طقمك» أولًا.", "You can submit a purchase request now; we will confirm price and delivery before production. Choose ‘Personalize your set’ first to add engraving.")
                  : tr("هذا الطقم غير متوفر حاليًا.", "This set is currently out of stock.")}
              </p>
            )}
          </div>
          <ConsumerProtection compact />
        </div>
        <div className="set-detail-gallery" ref={galleryRef}>
          {(album.length > 0 || shown || signature) && (
            <div className="set-detail-showing">
              {album.length > 0 ? (
                <button
                  type="button"
                  className="set-detail-album"
                  onClick={() => setAlbumOpen(true)}
                  aria-haspopup="dialog"
                >
                  <Images size={16} strokeWidth={1.5} aria-hidden="true" />
                  {tr("مجموعة الصور:", "Photo album:")}{" "}
                  <strong className="num">
                    {counted(
                      album.length,
                      lang,
                      ["صورة", "صورتان", "صور", "صورة"],
                      ["photo", "photos"],
                    )}
                  </strong>
                </button>
              ) : (
                <span />
              )}
              {signature && (
                <span className="set-detail-shown" role="status">
                  <span className="sr-only">
                    {tr("معروض الآن: لوحة الاسم", "Now showing: the nameplate")}
                  </span>
                  <Link
                    className="set-detail-signature-link"
                    to={personalizationUrl}
                  >
                    {tr("صمّم لوحة الاسم", "Design the nameplate")}
                  </Link>
                  <button type="button" onClick={() => { setSignature(false); setMediaView("photos"); }}>
                    <X size={15} strokeWidth={1.6} aria-hidden="true" />
                    {tr("عرض الطقم كاملاً", "Show the full set")}
                  </button>
                </span>
              )}
              {shown && (
                <span className="set-detail-shown" role="status">
                  <span className="sr-only">
                    {tr("معروض الآن:", "Now showing:")} {shown.name}
                  </span>
                  {shown.is_available && <Link
                    className="set-detail-signature-link"
                    to={lp(lang, `/products/${shown.slug}${shown.finish ? `?finish=${encodeURIComponent(shown.finish.slug)}` : ''}`)}
                  >
                    {tr("تفاصيل القطعة وألوانها", "Piece details and colors")}
                  </Link>}
                  <button type="button" onClick={() => { pieceColor.reset(); setShownPiece(null); setMediaView("photos"); }}>
                    <X size={15} strokeWidth={1.6} aria-hidden="true" />
                    {tr("عرض الطقم كاملاً", "Show the full set")}
                  </button>
                </span>
              )}
            </div>
          )}
          {signature && nameplate?.image ? (
            <NameplatePhoto
              className="set-detail-signature"
              src={nameplate.image.renditions.large ?? nameplate.image.src}
              productPhoto
              name=""
            />
          ) : (
            <ProductMedia actionGroup="sets"
              showViewSwitch={false}
              key={mediaAttempt}
              product={displayedProduct}
              finish={shown ? shown.finish : product.finishes.find((f) => f.slug === finish) ?? null}
              images={galleryImages}
              view={mediaView}
              onViewChange={setMediaView}
              gallery={
                <ProductGallery
                  images={galleryImages}
                  busy={displayedColorState.busy}
                  showThumbnails={false}
                  name={shown?.name ?? product.name}
                />
              }
            />
          )}
          <div hidden={mediaView !== '3d' || signature}>
            <ActionGate group="sets" action="model_3d"><TryOnDeskButton
              product={product}
              showUnavailable
              finish={product.finishes.find((f) => f.slug === finish) ?? null}
              className="k-btn k-btn-outline set-detail-desk-preview"
            /></ActionGate>
          </div>
          <div className="set-reference-thumbnails" aria-label={tr('صور الطقم وقطعه', 'Set and piece photos')}>
            {images[0] && <button type="button" aria-label={tr('عرض الطقم كاملًا', 'Show the full set')} aria-pressed={!shown && !signature} onClick={() => { pieceColor.reset(); setShownPiece(null); setSignature(false); setMediaView('photos'); }}>
              <CatalogImage src={studioImageUrl(images[0].renditions.card ?? images[0].src)} alt={product.name} />
            </button>}
            {components.map((piece, index) => ({ piece, index })).filter(({piece}) => piece.image).slice(0, 3).map(({piece,index}) => <button type="button" key={`${piece.slug}-${index}`} aria-label={tr(`عرض ${piece.name}`, `Show ${piece.name}`)} aria-pressed={shownPiece === index} onClick={() => showPiece(index)}>
              <CatalogImage src={studioImageUrl(piece.image!.renditions.card ?? piece.image!.src)} alt={piece.name} />
            </button>)}
          </div>
          {shown && <section className="mt-4 rounded-lg border border-line bg-surface p-4" aria-label={tr('القطعة المختارة', 'Selected piece')} aria-busy={pieceColor.busy}>
            <h3>{shown.name}</h3>
            <div className="my-3 flex flex-wrap gap-2" role="group" aria-label={tr('ألوان القطعة', 'Piece colors')}>
              {displayedColors.map((variant) => <button
                type="button" key={`${variant.slug}:${variant.finish.slug}`} className="k-btn k-btn-outline"
                aria-pressed={variant.slug === shown.slug && variant.finish.slug === shown.finish?.slug}
                onClick={() => { setMediaView('photos'); void selectPieceColor(shownPiece!, variant.slug, variant.finish.slug) }}
              ><SwatchDot finish={variant.finish} size={18} />{variant.finish.name}</button>)}
            </div>
            {pieceColor.busy && <small role="status">{tr('جارٍ تحديث لون القطعة…', 'Updating piece color…')}</small>}
            {pieceColor.error && <small role="alert">{tr('تعذر تحميل اللون. اختاريه مرة أخرى للمحاولة.', 'Unable to load this color. Select it again to retry.')}</small>}
            <p>{shown.price === null ? tr('السعر عند الطلب', 'Price on request') : `${formatNumber(shown.price, lang)} ${tr('ج.م', 'EGP')}`}</p>
            <CartToggleButton inCart={selectedPieceCart.inCart} disabled={!pieceLine || pieceColor.busy} onClick={() => selectedPieceCart.toggle()} label={shown.name} />
          </section>}
        </div>
      </div>

      {components.length > 0 && (
        <>
          <section
            className="set-detail-section"
            aria-labelledby="set-pieces-title"
          >
            <div className="set-reference-heading">
              <h2 id="set-pieces-title">{tr('محتويات الطقم', 'Set contents')}</h2>
              <span>{unitsText}</span>
            </div>
            <div className="piece-grid">
              {components.map((c, i) => (
                <PieceCard
                  key={`${c.product_type}-${i}`}
                  piece={c}
                  set={product}
                  busy={pieceColor.busy}
                  shown={shownPiece === i}
                  onShow={() => showPiece(i)}
                  onColor={(slug, finish) => { void selectPieceColor(i, slug, finish) }}
                />
              ))}
            </div>
            {pieceColor.busy && <small role="status">{tr('جارٍ تحديث لون القطعة…', 'Updating piece color…')}</small>}
            {pieceColor.error && <small role="alert">{tr('تعذر تحميل اللون، حاولي مرة أخرى.', 'Unable to load color. Please retry.')}</small>}
          </section>
        </>
      )}

      <div className="set-accordions">
        {(product.materials || product.short_description || product.description) && <AccordionItem title={tr('وصف الطقم وتفاصيله', 'Set description and details')}>
          <CatalogueSpecifications materials={product.materials} description={product.description || product.short_description} lang={lang} />
        </AccordionItem>}
        <AccordionItem title={tr("الألوان", "Colors")}>
          <ul className="set-accordion-list">
            {colors.map((c) => (
              <li key={`${c.slug}-${c.finish.slug}`}>{c.finish.name}</li>
            ))}
          </ul>
        </AccordionItem>
        <AccordionItem title={tr("التخصيص", "Personalization")}>
          <p>
            {tr(
              "أضف اسمك ومسمّاك الوظيفي إلى لوحة الاسم.",
              "Add your name and job title to the nameplate.",
            )}{" "}
            <Link
              to={personalizationUrl}
              className="link-underline"
            >
              {tr("صمّم لوحة الاسم", "Design the nameplate")}
            </Link>
          </p>
        </AccordionItem>
        {(product.materials || product.care) && <AccordionItem
          title={tr("الخامات", "Materials")}
        >
          <div className="set-care">
            {careImage && (
              <CatalogImage
                {...backdropAttributes(careImage)}
                src={studioImageUrl(careImage.renditions.card ?? careImage.src)}
                alt=""
                loading="lazy"
              />
            )}
            <div>
              <h3>{tr("الخامات", "Materials")}</h3>
              {product.materials && <p>
                <Layers size={22} strokeWidth={1.3} aria-hidden="true" />
                <span>
                  <strong>{tr("الخامات:", "Materials:")}</strong>{" "}
                  <span style={{ whiteSpace: "pre-line" }}>{product.materials.split(/\r?\n/).filter(Boolean).map(line => `\u2022 ${line}`).join("\n")}</span>
                </span>
              </p>}
              {product.care && <p>
                <HandHeart size={22} strokeWidth={1.3} aria-hidden="true" />
                <span>
                  <strong>{tr("العناية:", "Care:")}</strong>{" "}
                  {product.care}
                </span>
              </p>}
            </div>
          </div>
        </AccordionItem>}
        <AccordionItem title={tr("الشحن والتوصيل", "Shipping & delivery")}>
          <p>{t("product.shippingBody")}</p>
        </AccordionItem>
      </div>

      <SetAlbum
        open={albumOpen}
        onClose={() => setAlbumOpen(false)}
        title={title}
        photos={album}
      />
    </div>
  );
}
