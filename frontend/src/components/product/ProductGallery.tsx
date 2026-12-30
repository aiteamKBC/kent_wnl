import { CatalogImage } from '@/components/product/CatalogImage'
import { backdropAttributes } from '@/lib/productPresentation'
import { studioImageUrl } from '@/lib/studioImages'
import { ZoomIn } from "lucide-react";
import { useCallback, useState } from "react";
import { useTranslation } from "react-i18next";
import { Modal } from "@/components/ui/Modal";
import { cx } from "@/lib/format";
import type { ProductImage } from "@/lib/types";
import { TileImage } from "./TileImage";

/**
 * Large tile + thumbnails; click to open a full-screen zoom (spec §9.4).
 * Give it a `key` per finish so a new gallery starts at its first image.
 */
export function ProductGallery({
  images,
  name,
  showThumbnails = true,
  busy = false,
}: {
  images: ProductImage[];
  name: string;
  showThumbnails?: boolean;
  busy?: boolean;
}) {
  const { t } = useTranslation();
  const [index, setIndex] = useState(0);
  const [zoom, setZoom] = useState(false);
  const [zoomed, setZoomed] = useState(false);
  const closeZoom = useCallback(() => {
    setZoom(false);
    setZoomed(false);
  }, []);

  const current = images[Math.min(index, images.length - 1)];
  if (!current) return <div className="tile aspect-square" />;

  return (
    <div className="relative" aria-busy={busy}>
      {busy && <span role="status" className="absolute start-3 top-3 z-10 rounded border border-line bg-surface px-3 py-2 text-sm">{t('common.loading', { defaultValue: '…' })}</span>}
      <button
        type="button"
        onClick={() => setZoom(true)}
        className="group relative block w-full cursor-zoom-in"
        aria-label={`${t("product.zoom")}: ${current.alt || name}`}
      >
        <TileImage
          image={current}
          sizes="(min-width: 1024px) 56vw, 100vw"
          priority
          className="aspect-square"
        />
        <span className="absolute bottom-4 end-4 grid h-10 w-10 place-items-center rounded-full border border-[#1A1714]/20 text-[#1A1714]/70 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
          <ZoomIn size={18} strokeWidth={1.25} aria-hidden="true" />
        </span>
      </button>

      {showThumbnails && images.length > 1 && (
        <ul
          className="mt-4 grid grid-cols-5 gap-3"
          aria-label={t("product.gallery")}
        >
          {images.map((img, i) => (
            <li key={img.id}>
              <button
                type="button"
                onClick={() => setIndex(i)}
                aria-label={t("product.image", { n: i + 1 })}
                aria-current={i === index || undefined}
                className={cx(
                  "block w-full rounded-tile border transition-colors",
                  i === index
                    ? "border-gold"
                    : "border-transparent hover:border-line-strong",
                )}
              >
                <TileImage
                  image={img}
                  sizes="120px"
                  alt=""
                  className="aspect-square"
                />
              </button>
            </li>
          ))}
        </ul>
      )}

      <Modal
        open={zoom}
        onClose={closeZoom}
        title={current.alt || name}
        size="full"
        bare
      >
        <div className="h-full overflow-auto bg-tile [touch-action:pinch-zoom]" {...backdropAttributes(current)}>
          <button
            type="button"
            onClick={() => setZoomed((z) => !z)}
            className={cx(
              "mx-auto block",
              zoomed
                ? "w-[200%] max-w-none cursor-zoom-out"
                : "h-full w-full cursor-zoom-in",
            )}
            aria-label={t("product.zoom")}
          >
            <CatalogImage
              src={studioImageUrl(current.renditions.zoom ?? current.src)}
              alt={current.alt || name}
              className={cx(
                "mix-blend-multiply",
                zoomed ? "w-full" : "h-full w-full object-contain p-[6%]",
              )}
            />
          </button>
        </div>
      </Modal>
    </div>
  );
}
