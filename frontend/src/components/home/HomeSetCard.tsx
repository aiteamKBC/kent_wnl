import { stageAttributes } from '@/lib/productPresentation'
import { studioImage } from '@/lib/studioImages'
import { HomeStudioImage } from './HomeStudioImage'
import { Link } from "react-router-dom";
import { useSetCardSelection } from "@/lib/useSetCardSelection";
import { setTitle } from "@/lib/shop";
import type { ProductTile } from "@/lib/types";
import { lp, useLang } from "@/lib/useLang";
import { Availability, Price } from "./ShopBits";

/**
 * A set in the home grid (home reference): a wide photo, then the Latin name and price,
 * availability, in-place colour previews and one “set details” action.
 *
 * The whole photo is one link to the set's page, opened at its top: hovering (or focusing) it
 * darkens it with “view the set details”, and a click or tap anywhere on it opens the set.
 * Nothing is fetched on hover; the card never changes height.
 */
export function HomeSetCard({ product }: { product: ProductTile }) {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const selection = useSetCardSelection(product);
  const { active, source, colors } = selection;
  const to = lp(lang, selection.to);
  const image = studioImage(source);
  const title = setTitle(active, lang);
  const inStock = active.in_stock !== false;

  return (
    <article className="kh-set">
      <Link
        to={to}
        className="kh-set-media"
        {...stageAttributes(active, source)}
        aria-label={tr(
          `${title}: عرض تفاصيل الطقم`,
          `${title}: view the set details`,
        )}
      >
        {image && (
          <HomeStudioImage
            source={source?.renditions.card ?? source?.src}
            src={image.renditions.card ?? image.src}
            srcSet={image.srcset || undefined}
            sizes="(min-width: 1100px) 430px, (min-width: 640px) 46vw, 92vw"
            alt=""
            loading="lazy"
            width={1000}
            height={700}
          />
        )}
        {!inStock && (
          <span className="kh-soldout">{tr("نفد المخزون", "Sold out")}</span>
        )}
      </Link>

      <div className="kh-set-body">
        <div className="kh-set-row">
          <h3 className="kh-set-title">
            <Link to={to} className="kh-latin">
              {title}
            </Link>
            <span className="sr-only"> — {active.name}</span>
          </h3>
          <Price value={active.price} note={false} />
        </div>
        <div className="kh-set-row">
          <Availability inStock={inStock} stockLeft={active.stock_left} />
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
                return (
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
                );
              })}
            </div>
          )}
        </div>
        <div className="kh-set-actions">
          <Link to={to} className="kh-button kh-champagne">
            {tr("تفاصيل الطقم", "Set details")}
          </Link>
        </div>
      </div>
    </article>
  );
}
