import { BackButton } from "@/components/layout/BackButton";
import { Select } from "@/components/ui/Select";
import { Building2, ChevronLeft, ChevronRight, Search } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { SetRowCard } from "@/components/product/SetRowCard";
import { ErrorState } from "@/components/ui/States";
import { useCollections, useFinishes, useProducts } from "@/lib/queries";
import { SETS_TYPE } from "@/lib/sets";
import { collectionTitle } from "@/lib/shop";
import { lp, useLang } from "@/lib/useLang";
import "@/styles/sets-rows.css";

/** All desk sets (approved design 2026-12-07): search, collection, finish and sort controls above the cards. */
export default function SetsPage() {
  const lang = useLang();
  const tr = (ar: string, en: string) => (lang === "ar" ? ar : en);
  const [params, setParams] = useSearchParams();
  const { data: collections } = useCollections();
  const { data: finishes } = useFinishes();
  const collection = params.get("collection") ?? "";
  const requestedPage = Number(params.get("page") || 1);
  const page =
    Number.isSafeInteger(requestedPage) && requestedPage > 0
      ? requestedPage
      : 1;
  const pageSize = 6;
  const sets = useProducts({
    type: SETS_TYPE,
    collection: collection || undefined,
    finish: params.get("finish") || undefined,
    // Default = the order the sets are dragged into in the admin.
    sort: params.get("sort") || "position",
    q: params.get("q") || undefined,
    page,
    pageSize,
  });
  const results = sets.data?.results ?? [];
  const total = sets.data?.count ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const Previous = lang === "ar" ? ChevronRight : ChevronLeft;
  const Next = lang === "ar" ? ChevronLeft : ChevronRight;

  function goToPage(nextPage: number) {
    if (nextPage < 1 || nextPage > pageCount || sets.isFetching) return;
    const next = new URLSearchParams(params);
    if (nextPage === 1) next.delete("page");
    else next.set("page", String(nextPage));
    setParams(next, { preventScrollReset: true });
  }
  const filtered = Boolean(
    collection || params.get("finish") || params.get("q"),
  );

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    next.delete("page");
    setParams(next, { replace: true, preventScrollReset: true });
  }

  const Crumb = lang === "ar" ? ChevronLeft : ChevronRight;

  return (
    <div className="sets-page kset-page container-k">
      <div className="kset-top">
        <div className="kset-nav">
          <BackButton />
          <nav
            className="kset-crumb"
            aria-label={tr("مسار التصفح", "Breadcrumb")}
          >
            <Link to={lp(lang)}>{tr("الرئيسية", "Home")}</Link>
            <Crumb size={14} strokeWidth={1.5} aria-hidden="true" />
            <span aria-current="page">
              {tr("جميع الأطقم المكتبية", "All desk sets")}
            </span>
          </nav>
        </div>
        <div className="kset-heading">
          <h1>{tr("جميع الأطقم المكتبية", "All desk sets")}</h1>
          <p>
            {tr(
              "اختر الطقم الذي يلبي ذوقكم واحتياجات مكتبكم.",
              "Choose the set that suits your taste and your office.",
            )}
          </p>
        </div>
      </div>

      <div className="kset-filters">
        <form
          className="kset-search"
          role="search"
          key={params.get("q") ?? ""}
          onSubmit={(event) => {
            event.preventDefault();
            update(
              "q",
              String(new FormData(event.currentTarget).get("q") ?? "").trim(),
            );
          }}
        >
          <input
            name="q"
            type="search"
            aria-label={tr(
              "ابحث باسم الطقم أو المجموعة",
              "Search by set or collection",
            )}
            placeholder={tr(
              "ابحث باسم الطقم أو المجموعة",
              "Search by set or collection",
            )}
            defaultValue={params.get("q") ?? ""}
            maxLength={120}
          />
          <button type="submit" aria-label={tr("بحث", "Search")}>
            <Search size={20} strokeWidth={1.5} aria-hidden="true" />
          </button>
        </form>
        <label className="kset-select">
          <span className="sr-only">
            {tr("الطقم أو المجموعة", "Set or collection")}
          </span>
          <Select
            aria-label={tr("الطقم أو المجموعة", "Set or collection")}
            value={collection}
            onChange={(e) => update("collection", e.target.value)}
          >
            <option value="">{tr("كل الأطقم", "All sets")}</option>
            {collections?.map((c) => (
              <option key={c.slug} value={c.slug}>
                {collectionTitle(c, lang)}
              </option>
            ))}
          </Select>
        </label>
        <label className="kset-select">
          <span className="sr-only">{tr("التشطيب", "Finish")}</span>
          <Select
            value={params.get("finish") ?? ""}
            onChange={(e) => update("finish", e.target.value)}
          >
            <option value="">{tr("كل التشطيبات", "All finishes")}</option>
            {finishes?.map((f) => (
              <option key={f.slug} value={f.slug}>
                {f.name}
              </option>
            ))}
          </Select>
        </label>
        <label className="kset-select">
          <span className="sr-only">{tr("ترتيب العرض", "Sort")}</span>
          <Select
            value={params.get("sort") ?? ""}
            onChange={(e) => update("sort", e.target.value)}
          >
            <option value="">{tr("الترتيب الافتراضي", "Default order")}</option>
            <option value="name">{tr("الاسم", "Name")}</option>
            <option value="newest">{tr("الأحدث", "Newest")}</option>
          </Select>
        </label>
      </div>

      {sets.isError ? (
        <ErrorState onRetry={() => sets.refetch()} />
      ) : (
        <div
          className="kset-grid"
          aria-live="polite"
          aria-busy={sets.isFetching}
        >
          {results.map((p) => (
            <SetRowCard key={p.slug} product={p} />
          ))}
          {Array.from({ length: pageSize - results.length }, (_, i) => (
            <span
              key={`slot-${i}`}
              className={`kset-card kset-slot ${!sets.data ? "is-loading" : "is-empty"}`}
              aria-hidden="true"
            />
          ))}
        </div>
      )}
      {sets.data && results.length === 0 && (
        <div className="sets-empty">
          <p>
            {tr("لا توجد أطقم تطابق اختياركم.", "No sets match your choice.")}{" "}
            {filtered && (
              <button
                type="button"
                className="link-underline"
                onClick={() => setParams({})}
              >
                {tr("عرض كل الأطقم", "Show all sets")}
              </button>
            )}
          </p>
        </div>
      )}

      <nav
        className="kset-pagination"
        aria-label={tr("صفحات الأطقم", "Set pages")}
      >
        <button
          type="button"
          onClick={() => goToPage(page - 1)}
          disabled={page <= 1 || sets.isFetching}
        >
          <Previous size={18} aria-hidden="true" />
          {tr("السابق", "Previous")}
        </button>
        <span className="kset-page-status" role="status">
          {tr(
            `صفحة ${page} من ${pageCount} · ${total} طقم`,
            `Page ${page} of ${pageCount} · ${total} sets`,
          )}
        </span>
        <button
          type="button"
          onClick={() => goToPage(page + 1)}
          disabled={page >= pageCount || sets.isFetching}
        >
          {tr("التالي", "Next")}
          <Next size={18} aria-hidden="true" />
        </button>
      </nav>

      <aside className="kset-corporate" aria-labelledby="sets-corporate-title">
        <Building2 size={36} strokeWidth={1.1} aria-hidden="true" />
        <h2 id="sets-corporate-title">
          {tr("تجهيز خاص لجهتكم", "A fit-out for your organization")}
        </h2>
        <p>
          {tr(
            "نوفر ترتيبات مخصصة لكميات المكاتب، مع إمكانية تخصيص الاسم أو الشعار على مكونات الطقم.",
            "Tailored arrangements for multiple offices, with your name or logo on the set’s pieces.",
          )}
        </p>
        <Link className="kset-corporate-btn" to={lp(lang, "/corporate")}>
          {tr("طلب مؤسسي", "Corporate request")}
        </Link>
      </aside>
    </div>
  );
}
