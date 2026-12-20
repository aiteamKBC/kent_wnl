import { studioImage, studioImageUrl } from '@/lib/studioImages'
import { stageAttributes } from '@/lib/productPresentation'
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  ChevronLeft,
  ChevronRight,
  Download,
  ZoomIn,
} from "lucide-react";
import { Link } from "react-router-dom";
import { BackButton } from "@/components/layout/BackButton";
import { Select } from "@/components/ui/Select";
import { Price } from "@/components/home/ShopBits";
import { cx, formatNumber } from "@/lib/format";
import {
  useCatalogue,
  useProduct,
  useProductDetails,
  useProducts,
} from "@/lib/queries";
import { COLOR_FAMILIES } from "@/lib/setColors";
import { SETS_TYPE } from "@/lib/sets";
import { collectionTitle, setImage, setTitle } from "@/lib/shop";
import type { Finish, ProductTile } from "@/lib/types";
import { lp, useLang } from "@/lib/useLang";
import "@/styles/catalogue.css";

/**
 * Collections that are colours of one set show under a single tab (تراست) with a colour switch,
 * the way the house presents them. The list is shared with the rest of the site (lib/setColors).
 * A collection not listed there becomes its own family, so adding a set never breaks the page.
 */
const FAMILY_GROUPS = COLOR_FAMILIES;

type Family = {
  key: string;
  label: string;
  latin: string;
  members: ProductTile[];
};

function buildFamilies(sets: ProductTile[]): Family[] {
  const toKey = new Map<string, string>();
  for (const [key, colls] of Object.entries(FAMILY_GROUPS))
    for (const c of colls) toKey.set(c, key);
  const order: string[] = [];
  const byKey = new Map<string, ProductTile[]>();
  for (const set of sets) {
    const key = toKey.get(set.collection.slug) ?? set.collection.slug;
    if (!byKey.has(key)) {
      byKey.set(key, []);
      order.push(key);
    }
    byKey.get(key)!.push(set);
  }
  return order.map((key) => {
    const members = byKey.get(key)!;
    // Order a grouped family by the group list so the finishes read in a fixed order.
    const group = FAMILY_GROUPS[key];
    if (group) {
      members.sort(
        (a, b) =>
          group.indexOf(a.collection.slug) - group.indexOf(b.collection.slug),
      );
    }
    // The family's name comes from the member whose collection is the family key, else the first.
    const lead = members.find((m) => m.collection.slug === key) ?? members[0];
    return {
      key,
      label: lead.collection.name,
      latin: lead.collection.latin_name,
      members,
    };
  });
}

/** A short finish label for the chips: «زيتي + أسود» → «زيتي», «أسود لامع» → «أسود». */
function finishLabel(finish: Finish): string {
  return (
    finish.name
      .replace(/\s*\+\s*أسود\s*/u, "")
      .replace(/\s*لامع[ةه]?\s*/u, "")
      .trim() || finish.name
  );
}

/** The online Kent catalogue: pick a collection and finish, then explore the set and its pieces. */
export default function CatalogueBookPage() {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const { data: info } = useCatalogue();
  const sets = useProducts({ type: SETS_TYPE, sort: "position", pageSize: 48 });
  const results = useMemo(() => sets.data?.results ?? [], [sets.data]);
  const families = useMemo(() => buildFamilies(results), [results]);
  // Every set in catalogue order, finishes of one family kept together — the stepper walks this.
  const ordered = useMemo(() => families.flatMap((f) => f.members), [families]);

  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const current =
    ordered.find((s) => s.slug === selectedSlug) ?? ordered[0] ?? null;
  const family =
    families.find((f) => f.members.some((m) => m.slug === current?.slug)) ??
    null;
  const index = ordered.findIndex((s) => s.slug === current?.slug);

  const detail = useProduct(current?.slug);
  const components = detail.data?.components ?? [];
  // Every set's pieces load up front, so stepping shows the next set at once, and the grid keeps
  // room for the largest set: the card stays the same size whichever set is showing.
  const allDetails = useProductDetails(
    useMemo(() => ordered.map((s) => s.slug), [ordered]),
  );
  const slots = Math.max(
    6,
    components.length,
    ...allDetails.map((q) => q.data?.components?.length ?? 0),
  );
  // On wide screens the pieces sit in a fixed number of rows that fill the card's height; a set
  // with more pieces gets one more column instead of a taller card.
  const pieceCount = detail.isLoading
    ? (current?.piece_count ?? 12)
    : components.length;
  const gridRows = Math.max(4, Math.ceil(slots / 4));
  const gridCols = Math.max(3, Math.ceil(pieceCount / gridRows));
  const [shownPiece, setShownPiece] = useState<number | null>(null);
  // Reset the shown piece whenever the chosen set changes.
  const [shownSetSlug, setShownSetSlug] = useState(current?.slug);
  if (shownSetSlug !== current?.slug) {
    setShownSetSlug(current?.slug);
    setShownPiece(null);
  }

  /* ---- slide transition ---- */
  const slideRef = useRef<HTMLDivElement>(null);
  const viewportRef = useRef<HTMLDivElement>(null);
  const slidingRef = useRef(false);
  const reducedMotion = useRef(
    typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const navRef = useRef({ index, ordered, lang });
  useEffect(() => {
    navRef.current = { index, ordered, lang };
  }, [index, ordered, lang]);

  const slideTo = useCallback((targetIndex: number) => {
    const { index: idx, ordered: ord, lang: l } = navRef.current;
    if (slidingRef.current) return;
    const target = ord[targetIndex];
    if (!target || target.slug === ord[idx]?.slug) return;

    if (reducedMotion.current || !slideRef.current) {
      setSelectedSlug(target.slug);
      return;
    }

    // The card stays put; only its content fades to the next set, with a small nudge in the
    // direction of travel, like turning a page.
    const el = slideRef.current;
    const goingNext = targetIndex > idx;
    const rtlFactor = l === "ar" ? -1 : 1;
    const nudge = (goingNext ? -1 : 1) * rtlFactor * 14;

    slidingRef.current = true;
    el.style.transition = "transform 160ms ease, opacity 160ms ease";
    el.style.transform = `translateX(${nudge}px)`;
    el.style.opacity = "0";

    setTimeout(() => {
      setSelectedSlug(target.slug);
      el.style.transition = "none";
      el.style.transform = `translateX(${-nudge}px)`;

      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          el.style.transition = "transform 200ms ease, opacity 200ms ease";
          el.style.transform = "";
          el.style.opacity = "";
          setTimeout(() => {
            el.style.transition = "";
            slidingRef.current = false;
          }, 210);
        });
      });
    }, 170);
  }, []);

  const slideToRef = useRef(slideTo);
  useEffect(() => {
    slideToRef.current = slideTo;
  }, [slideTo]);

  /* ---- touch & mouse swipe ---- */
  useEffect(() => {
    const vp = viewportRef.current;
    if (!vp) return;
    let drag: {
      x: number;
      y: number;
      decided: boolean;
      horizontal: boolean;
    } | null = null;

    function onTouchStart(e: TouchEvent) {
      if (slidingRef.current) return;
      if (
        (e.target as HTMLElement).closest("button, a, input, select, textarea")
      )
        return;
      const t = e.touches[0];
      drag = { x: t.clientX, y: t.clientY, decided: false, horizontal: false };
    }
    function onTouchMove(e: TouchEvent) {
      if (!drag) return;
      const t = e.touches[0];
      const dx = t.clientX - drag.x;
      const dy = t.clientY - drag.y;
      if (!drag.decided && (Math.abs(dx) > 12 || Math.abs(dy) > 12)) {
        drag.decided = true;
        drag.horizontal = Math.abs(dx) > Math.abs(dy) * 1.2;
      }
      if (drag.decided && drag.horizontal) e.preventDefault();
      if (drag.decided && !drag.horizontal) drag = null;
    }
    function onTouchEnd(e: TouchEvent) {
      const d = drag;
      drag = null;
      if (!d || !d.horizontal) return;
      const t = e.changedTouches[0];
      const dx = t.clientX - d.x;
      if (Math.abs(dx) < 40) return;
      const { index: idx, ordered: ord, lang: l } = navRef.current;
      const isNext = l === "ar" ? dx > 0 : dx < 0;
      if (isNext && idx < ord.length - 1) slideToRef.current(idx + 1);
      else if (!isNext && idx > 0) slideToRef.current(idx - 1);
    }

    function onMouseDown(e: MouseEvent) {
      if (e.button !== 0 || slidingRef.current) return;
      if (
        (e.target as HTMLElement).closest("button, a, input, select, textarea")
      )
        return;
      drag = { x: e.clientX, y: e.clientY, decided: false, horizontal: false };
      e.preventDefault();
    }
    function onMouseMove(e: MouseEvent) {
      if (!drag) return;
      if (!drag.decided && Math.abs(e.clientX - drag.x) > 15) {
        drag.decided = true;
        drag.horizontal = true;
      }
    }
    function onMouseUp(e: MouseEvent) {
      const d = drag;
      drag = null;
      if (!d || !d.horizontal) return;
      const dx = e.clientX - d.x;
      if (Math.abs(dx) < 40) return;
      const { index: idx, ordered: ord, lang: l } = navRef.current;
      const isNext = l === "ar" ? dx > 0 : dx < 0;
      if (isNext && idx < ord.length - 1) slideToRef.current(idx + 1);
      else if (!isNext && idx > 0) slideToRef.current(idx - 1);
    }

    vp.addEventListener("touchstart", onTouchStart, { passive: true });
    vp.addEventListener("touchmove", onTouchMove, { passive: false });
    vp.addEventListener("touchend", onTouchEnd, { passive: true });
    vp.addEventListener("mousedown", onMouseDown);
    window.addEventListener("mousemove", onMouseMove);
    window.addEventListener("mouseup", onMouseUp);

    return () => {
      vp.removeEventListener("touchstart", onTouchStart);
      vp.removeEventListener("touchmove", onTouchMove);
      vp.removeEventListener("touchend", onTouchEnd);
      vp.removeEventListener("mousedown", onMouseDown);
      window.removeEventListener("mousemove", onMouseMove);
      window.removeEventListener("mouseup", onMouseUp);
    };
  }, []);

  /* ---- keyboard arrows ---- */
  const onStageKeyDown = useCallback((e: React.KeyboardEvent) => {
    if (
      e.target instanceof HTMLInputElement ||
      e.target instanceof HTMLTextAreaElement
    )
      return;
    if (e.target instanceof HTMLSelectElement) return;
    const { index: idx, ordered: ord, lang: l } = navRef.current;
    if (e.key === "ArrowLeft") {
      e.preventDefault();
      const ni = l === "ar" ? idx + 1 : idx - 1;
      if (ni >= 0 && ni < ord.length) slideToRef.current(ni);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      const ni = l === "ar" ? idx - 1 : idx + 1;
      if (ni >= 0 && ni < ord.length) slideToRef.current(ni);
    }
  }, []);

  const title = info?.title || tr("كتالوج أطقم كنت", "The Kent catalogue");
  const Arrow = lang === "ar" ? ArrowLeft : ArrowRight;
  const StepPrev = lang === "ar" ? ChevronRight : ChevronLeft;
  const StepNext = lang === "ar" ? ChevronLeft : ChevronRight;

  const name = current ? setTitle(current, lang) : "";
  const shown = shownPiece !== null ? components[shownPiece] : undefined;
  const heroImage = shown?.image ?? (current ? setImage(current) : null);

  return (
    <div className="kcat container-k">
      <div className="kcat-top">
        <BackButton fallback="/sets" />
        <nav
          className="kcat-crumb"
          aria-label={tr("مسار التصفح", "Breadcrumb")}
        >
          <Link to={lp(lang)}>{tr("الرئيسية", "Home")}</Link>
          <Arrow size={14} strokeWidth={1.6} aria-hidden="true" />
          <span aria-current="page">{tr("الكتالوج", "Catalogue")}</span>
        </nav>
      </div>

      <header className="kcat-head">
        <div className="kcat-head-text">
          <h1>{title}</h1>
          <p>
            {info?.tagline ||
              tr(
                "اكتشف المجموعة، ثم تفاصيل كل قطعة.",
                "Discover the collection, then every piece.",
              )}
          </p>
        </div>
        {info?.show_download && (
          <div className="kcat-download">
            {info.pdf ? (
              <a className="kcat-pdf" href={info.pdf} download>
                <Download size={18} strokeWidth={1.6} aria-hidden="true" />
                {info.download_label || tr("تحميل الكتالوج", "Download catalogue")}
              </a>
            ) : (
              <>
                <button className="kcat-pdf" type="button" disabled aria-describedby="catalogue-download-note">
                  <Download size={18} strokeWidth={1.6} aria-hidden="true" />
                  {info.download_label || tr("تحميل الكتالوج", "Download catalogue")}
                </button>
                <small id="catalogue-download-note">
                  {tr("ملف الكتالوج لم يُرفع بعد", "The catalogue file has not been uploaded yet")}
                </small>
              </>
            )}
          </div>
        )}
      </header>

      {sets.isError ? (
        <div className="kcat-note" role="status">
          <p>
            {tr("تعذّر تحميل الكتالوج.", "The catalogue could not be loaded.")}
          </p>
          <button
            className="kcat-link-btn"
            type="button"
            onClick={() => void sets.refetch()}
          >
            {tr("إعادة المحاولة", "Try again")}
          </button>
        </div>
      ) : results.length === 0 && sets.data ? (
        <div className="kcat-note">
          <p>
            {tr("الكتالوج قيد الإعداد.", "The catalogue is being prepared.")}
          </p>
          <Link className="kcat-link-btn" to={lp(lang, "/sets")}>
            {tr("عرض جميع الأطقم", "View all sets")}
          </Link>
        </div>
      ) : (
        <>
          {/* Collection + finish selectors */}
          <div className="kcat-selectors">
            <div className="kcat-select-row">
              <span className="kcat-select-label">
                {tr("المجموعة:", "Collection:")}
              </span>
              <div className="kcat-collection-dropdown">
                <Select
                  aria-label={tr("اختر الطقم", "Choose a set")}
                  value={current?.slug ?? ""}
                  disabled={!ordered.length}
                  onChange={(event) => setSelectedSlug(event.target.value)}
                >
                  {ordered.map((set, position) => (
                    <option key={set.slug} value={set.slug}>
                      {`${formatNumber(position + 1, lang)}. ${setTitle(set, lang)}`}
                    </option>
                  ))}
                </Select>
              </div>
            </div>

            {family && (
              <div className="kcat-select-row">
                <span className="kcat-select-label">
                  {tr("التشطيب:", "Finish:")}
                </span>
                <div
                  className="kcat-finishes"
                  role="radiogroup"
                  aria-label={tr("التشطيب", "Finish")}
                >
                  {family.members.map((m) => {
                    const f = m.finishes[0];
                    const active = m.slug === current?.slug;
                    return (
                      <button
                        key={m.slug}
                        type="button"
                        role="radio"
                        aria-checked={active}
                        className={cx("kcat-finish", active && "is-active")}
                        onClick={() => setSelectedSlug(m.slug)}
                      >
                        <span
                          className="kcat-finish-dot"
                          style={
                            f
                              ? {
                                  background: f.swatch_image
                                    ? `center/cover url(${f.swatch_image})`
                                    : `linear-gradient(135deg, ${f.swatch_hex} 0 55%, color-mix(in srgb, ${f.swatch_hex} 60%, #000) 55%)`,
                                }
                              : undefined
                          }
                        >
                          {active && (
                            <Check
                              size={12}
                              strokeWidth={2.6}
                              aria-hidden="true"
                            />
                          )}
                        </span>
                        {f ? finishLabel(f) : m.collection.name}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          {/* The stage: pieces on one side, the chosen set on the other */}
          <div className="kcat-stage">
            <div
              className="kcat-stage-viewport"
              ref={viewportRef}
              tabIndex={0}
              onKeyDown={onStageKeyDown}
            >
              <div className="kcat-stage-slide" ref={slideRef}>
                <section className="kcat-preview" aria-live="polite">
                  <p className="kcat-preview-eyebrow">
                    {current &&
                      tr(
                        `مجموعة ${collectionTitle(current.collection, lang)}`,
                        `${collectionTitle(current.collection, lang)} collection`,
                      )}
                  </p>
                  <h2 className="kcat-preview-title">
                    {tr(`طقم ${name}`, `The ${name} set`)}
                  </h2>
                  <p className="kcat-preview-line">
                    {current?.subtitle ||
                      tr("طقم مكتبي متكامل", "A complete desk set")}
                  </p>

                  <figure className="kcat-hero" {...(shown ? stageAttributes({is_full_set:false,product_type:shown.product_type}, heroImage) : current ? stageAttributes(current, heroImage) : {})}>
                    {heroImage ? (
                      <img
                        key={heroImage.src}
                        src={
                          studioImageUrl(heroImage.renditions.large ?? heroImage.renditions.card ?? heroImage.src)
                        }
                        srcSet={studioImage(heroImage)?.srcset || undefined}
                        sizes="(max-width: 900px) 100vw, 46vw"
                        alt={
                          shown ? shown.name : tr(`طقم ${name}`, `${name} set`)
                        }
                      />
                    ) : (
                      <span className="kcat-hero-ph" aria-hidden="true" />
                    )}
                  </figure>

                  {shown ? (
                    <div className="kcat-shown">
                      <div>
                        <strong>{shown.name}</strong>
                        {shown.dimensions && (
                          <span className="num"> · {tr("المقاس:", "Size:")} {shown.dimensions}</span>
                        )}
                      </div>
                      <button
                        type="button"
                        className="kcat-shown-reset"
                        onClick={() => setShownPiece(null)}
                      >
                        {tr("عرض الطقم كامل", "Show the full set")}
                      </button>
                    </div>
                  ) : (
                    <div className="kcat-preview-meta">
                      {current?.piece_count != null &&
                        current.piece_count > 0 && (
                          <span className="kcat-preview-count">
                            {tr(
                              `${formatNumber(current.piece_count, lang)} قطعة`,
                              `${current.piece_count} pieces`,
                            )}
                          </span>
                        )}
                      <i aria-hidden="true" />
                      {current?.price != null ? (
                        <Price
                          value={current.price}
                          note={false}
                          className="is-large"
                        />
                      ) : (
                        <span className="kcat-preview-quote">
                          {tr("السعر عند الطلب", "Price on request")}
                        </span>
                      )}
                    </div>
                  )}

                  {current && (
                    <Link
                      className="kcat-preview-cta"
                      to={lp(lang, `/products/${current.slug}`)}
                    >
                      {tr("تفاصيل الطقم", "See the full set")}
                    </Link>
                  )}
                  <p className="kcat-preview-hint">
                    {tr(
                      "تصفح التشطيبات واختر ما يناسب مكتبك.",
                      "Browse the finishes and choose what suits your desk.",
                    )}
                  </p>
                </section>

                <div className="kcat-divider" aria-hidden="true" />

                <section
                  className="kcat-pieces"
                  aria-label={tr("مكوّنات الطقم", "The set’s pieces")}
                >
                  <div className="kcat-pieces-head">
                    <h3>{tr("مكوّنات الطقم", "The set’s pieces")}</h3>
                    <p>
                      {tr(
                        "اضغط على القطعة لعرض التفاصيل",
                        "Tap a piece to see its details",
                      )}
                    </p>
                  </div>
                  <div
                    className="kcat-piece-grid"
                    style={
                      {
                        "--kcat-cols": gridCols,
                        "--kcat-rows": gridRows,
                      } as React.CSSProperties
                    }
                  >
                    {detail.isLoading &&
                      Array.from({ length: pieceCount }, (_, i) => (
                        <span
                          key={i}
                          className="kcat-piece is-loading"
                          aria-hidden="true"
                        >
                          <span className="kcat-piece-media" />
                          <span className="kcat-piece-name" />
                        </span>
                      ))}
                    {components.map((c, i) => (
                      <button
                        key={`${c.slug}-${i}`}
                        type="button"
                        className={cx(
                          "kcat-piece",
                          shownPiece === i && "is-shown",
                        )}
                        aria-pressed={shownPiece === i}
                        onClick={() =>
                          setShownPiece(shownPiece === i ? null : i)
                        }
                      >
                        <span className="kcat-piece-media" {...stageAttributes({is_full_set:false,product_type:c.product_type}, c.image)}>
                          {c.image ? (
                            <img
                              src={studioImageUrl(c.image.renditions.card ?? c.image.src)}
                              srcSet={studioImage(c.image)?.srcset || undefined}
                              sizes="150px"
                              alt=""
                              loading="lazy"
                            />
                          ) : null}
                          <span className="kcat-piece-zoom" aria-hidden="true">
                            <ZoomIn size={14} strokeWidth={1.8} />
                          </span>
                        </span>
                        <span className="kcat-piece-name" title={c.name}>
                          {c.name}
                        </span>
                      </button>
                    ))}
                    {/* Empty, invisible tiles hold the room of the largest set. */}
                    {!detail.isLoading &&
                      Array.from(
                        { length: slots - components.length },
                        (_, i) => (
                          <span
                            key={`ghost-${i}`}
                            className="kcat-piece is-ghost"
                            aria-hidden="true"
                          >
                            <span className="kcat-piece-media" />
                            <span className="kcat-piece-name" />
                          </span>
                        ),
                      )}
                  </div>
                </section>
              </div>
            </div>
            {ordered.length > 1 && (
              <nav
                className="kcat-pager"
                aria-label={tr("تصفّح الأطقم", "Browse the sets")}
              >
                <button
                  type="button"
                  className="kcat-pager-nav"
                  disabled={index <= 0}
                  onClick={() => slideTo(index - 1)}
                  aria-label={tr("الطقم السابق", "Previous set")}
                >
                  <StepPrev size={18} strokeWidth={1.8} aria-hidden="true" />
                  {tr("السابق", "Previous")}
                </button>
                <span className="kcat-pager-count" aria-live="polite">
                  {tr(
                    `${formatNumber(index + 1, lang)} من ${formatNumber(ordered.length, lang)}`,
                    `${index + 1} of ${ordered.length}`,
                  )}
                </span>
                <button
                  type="button"
                  className="kcat-pager-nav"
                  disabled={index >= ordered.length - 1}
                  onClick={() => slideTo(index + 1)}
                  aria-label={tr("الطقم التالي", "Next set")}
                >
                  {tr("التالي", "Next")}
                  <StepNext size={18} strokeWidth={1.8} aria-hidden="true" />
                </button>
              </nav>
            )}
          </div>
        </>
      )}

      <div className="kcat-foot">
        <Link className="kcat-foot-link" to={lp(lang, "/sets")}>
          <Arrow size={16} strokeWidth={1.7} aria-hidden="true" />
          {tr("عرض جميع الأطقم", "View all sets")}
        </Link>
      </div>
    </div>
  );
}
