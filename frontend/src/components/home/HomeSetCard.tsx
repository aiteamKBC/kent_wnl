import { stageAttributes } from '@/lib/productPresentation'
import { contactShadow } from '@/lib/productContactShadows'
import { studioImage } from '@/lib/studioImages'
import { Palette, Search } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useSetColors } from "@/lib/setColors";
import { setImage, setTitle } from "@/lib/shop";
import type { ProductTile } from "@/lib/types";
import { lp, useLang } from "@/lib/useLang";
import { Availability, Price } from "./ShopBits";

// Bounds of the full set in the current source photos (including a small shadow margin).
// The original filename guard keeps a future admin-uploaded replacement uncropped.
const homePhotoFrames: Record<
  string,
  { file: string; width: number; height: number; viewBox: string }
> = {
  "trust-set": {
    file: "reviewed-460852.png",
    width: 800,
    height: 800,
    viewBox: "17 242 764 353",
  },
  "brown-walnut-set": {
    file: "reviewed-271453.png",
    width: 709,
    height: 341,
    viewBox: "19 22 646 319",
  },
  "linora-set": {
    file: "reviewed-391906.png",
    width: 800,
    height: 800,
    viewBox: "59 223 674 340",
  },
};

/**
 * A set in the home grid (home reference): a wide photo, then the Latin name and price,
 * availability and finishes, and “choose the finish” / “set details”.
 *
 * The whole photo is one link to the set's page, opened at its top: hovering (or focusing) it
 * darkens it with “view the set details”, and a click or tap anywhere on it opens the set.
 * Nothing is fetched on hover; the card never changes height.
 */
export function HomeSetCard({ product }: { product: ProductTile }) {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const to = lp(lang, `/products/${product.slug}`);
  const image = studioImage(setImage(product));
  const frame = homePhotoFrames[product.slug];
  const normalizedFrame =
    frame && image?.original?.endsWith("/" + frame.file) ? frame : null;
  const title = setTitle(product, lang);
  const inStock = product.in_stock !== false;
  const [finish, setFinish] = useState(
    product.default_finish ?? product.finishes[0]?.slug ?? null,
  );
  const colors = useSetColors(product);

  const chosen = product.finishes.find((f) => f.slug === finish);
  // The set page opens at its top with this finish already chosen.
  const finishLink = `${to}${chosen ? `?finish=${encodeURIComponent(chosen.slug)}` : ""}`;

  return (
    <article className="kh-set">
      <Link
        to={to}
        className="kh-set-media"
        {...stageAttributes(product, setImage(product))}
        aria-label={tr(
          `${title}: عرض تفاصيل الطقم`,
          `${title}: view the set details`,
        )}
      >
        {image &&
          (normalizedFrame ? (
            <svg
              className="kh-set-normalized"
              viewBox={normalizedFrame.viewBox}
              preserveAspectRatio="xMidYMax meet"
              aria-hidden="true"
              focusable="false"
            >
              {contactShadow(image.renditions.card ?? image.src) && (
                <image
                  href={contactShadow(image.renditions.card ?? image.src)}
                  width={normalizedFrame.width}
                  height={normalizedFrame.height}
                />
              )}
              <image
                href={image.renditions.card ?? image.src}
                width={normalizedFrame.width}
                height={normalizedFrame.height}
              />
            </svg>
          ) : (
            <img
              src={image.renditions.card ?? image.src}
              srcSet={image.srcset || undefined}
              sizes="(min-width: 1100px) 430px, (min-width: 640px) 46vw, 92vw"
              alt=""
              loading="lazy"
              width={1000}
              height={400}
            />
          ))}
        {!inStock && (
          <span className="kh-soldout">{tr("نفد المخزون", "Sold out")}</span>
        )}
        <span className="kh-set-reveal" aria-hidden="true">
          <span className="kh-set-reveal-label">
            <Search size={18} strokeWidth={1.5} />
            {tr("عرض تفاصيل الطقم", "View the set details")}
          </span>
        </span>
      </Link>

      <div className="kh-set-body">
        <div className="kh-set-row">
          <h3 className="kh-set-title">
            <Link to={to} className="kh-latin">
              {title}
            </Link>
            <span className="sr-only"> — {product.name}</span>
          </h3>
          <Price value={product.price} note={false} />
        </div>
        <div className="kh-set-row">
          <Availability inStock={inStock} stockLeft={product.stock_left} />
          {colors.length > 0 && (
            <div
              className="kh-swatches"
              role="group"
              aria-label={tr(
                `الألوان المتاحة لـ ${title}`,
                `${title}: available colours`,
              )}
            >
              {colors.slice(0, 5).map((c) => {
                const background = c.finish.swatch_image
                  ? `center / cover url(${c.finish.swatch_image})`
                  : c.finish.swatch_hex;
                // This set's own finishes pick the finish; another colour opens that colour's set.
                return c.current ? (
                  <button
                    key={c.finish.slug}
                    type="button"
                    aria-pressed={finish === c.finish.slug}
                    aria-label={c.finish.name}
                    title={c.finish.name}
                    className="kh-swatch"
                    style={{ background }}
                    onClick={() => setFinish(c.finish.slug)}
                  />
                ) : (
                  <Link
                    key={c.slug}
                    to={lp(lang, `/products/${c.slug}`)}
                    aria-label={c.finish.name}
                    title={c.finish.name}
                    className="kh-swatch"
                    style={{ background }}
                  />
                );
              })}
            </div>
          )}
        </div>
        <div className="kh-set-actions">
          {inStock ? (
            <Link to={finishLink} className="kh-button kh-champagne">
              <Palette size={17} strokeWidth={1.5} aria-hidden="true" />
              {tr("اختر التشطيب", "Choose the finish")}
            </Link>
          ) : (
            <span className="kh-button kh-disabled" aria-disabled="true">
              {tr("غير متاح", "Unavailable")}
            </span>
          )}
          <Link to={to} className="kh-button kh-outline">
            {tr("تفاصيل الطقم", "Set details")}
          </Link>
        </div>
      </div>
    </article>
  );
}
