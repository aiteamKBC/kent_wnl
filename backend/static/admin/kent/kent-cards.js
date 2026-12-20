/* Changelist cards view toggle (20261208).
   Adds a (table / cards) switch to changelists, reflowing #result_list into cards
   via kent-cards.css. Table is the default; the choice is remembered per model.
   No-ops on pages without a changelist table, so it is safe to load everywhere. */
(function () {
  "use strict";

  // Which columns get a "label: value" prefix in card mode, per model.
  var LABELLED = {
    piece: ["collection_display", "product_type", "code"],
    collection: ["slug", "piece_count_display", "products_count", "is_featured", "is_active"],
    crystalproduct: ["color", "price", "stock_display", "photo_count"],
    page: ["slug", "updated_at"],
    truststat: ["label", "value"],
  };

  function text(el) {
    return (el && el.textContent || "").replace(/\s+/g, " ").trim();
  }

  // Column-header label without the sort-icon glyphs Unfold adds to sortable headers.
  function headText(th) {
    var clone = th.cloneNode(true);
    [].forEach.call(clone.querySelectorAll(".material-symbols-outlined"), function (i) {
      i.remove();
    });
    return text(clone);
  }

  function init() {
    var cl = document.getElementById("changelist");
    var table = document.getElementById("result_list");
    if (!cl || !table) return;

    var ar = (document.documentElement.getAttribute("lang") || "ar").indexOf("ar") === 0;
    var model = (document.body.className.match(/\bmodel-([a-z0-9_]+)/) || [])[1] || "x";
    var key = "kentView:" + model;
    var labelled = LABELLED[model] || [];

    if (model === "piece" || model === "deskset" || model === "collection") {
      var pageMeta = document.querySelector('meta[name="kent-list-page"]');
      var sizeMeta = document.querySelector('meta[name="kent-list-size"]');
      var pageNumber = pageMeta ? Number(pageMeta.content) : 1;
      var pageSize = sizeMeta ? Number(sizeMeta.content) : 0;
      var offset = new URLSearchParams(location.search).has("all") ? 0 : Math.max(0, pageNumber - 1) * pageSize;
      window.kentAdminRowOffset = offset;
      [].forEach.call(table.querySelectorAll("tbody tr.data-row"), function (tr, i) {
        var name = tr.querySelector(model === "collection" ? ".field-name a" : ".field-name_display .kent-name");
        if (!name) return;
        var badge = document.createElement("span");
        badge.className = "kent-row-number";
        badge.dataset.globalNumber = String(offset + i + 1);
        badge.textContent = String(offset + i + 1).padStart(2, "0");
        name.insertBefore(badge, name.firstChild);
      });
      if (model === "collection") {
        // Unfold moves existing rows when ordering; number their visible sequence.
        new MutationObserver(function () {
          [].forEach.call(table.querySelectorAll("tbody tr.data-row"), function (tr, i) {
            var badge = tr.querySelector(".kent-row-number");
            var number = String(offset + i + 1).padStart(2, "0");
            if (badge && badge.textContent !== number) badge.textContent = number;
          });
        }).observe(table, { childList: true, subtree: true });
      }
    }

    var heads = [].map.call(table.querySelectorAll("thead th"), headText);

    [].forEach.call(table.querySelectorAll("tbody tr"), function (tr) {
      [].forEach.call(tr.children, function (td, i) {
        var label = heads[i];
        if (label) td.setAttribute("data-label", label);
        var f = (td.className.match(/\bfield-([a-z0-9_]+)/) || [])[1];
        if (f && labelled.indexOf(f) !== -1) td.classList.add("kent-labelled");
      });
    });

    // Build the toggle control.
    var row = document.createElement("div");
    row.className = "kent-view-toggle-row";
    var wrap = document.createElement("div");
    wrap.className = "kent-view-toggle";
    function makeBtn(mode, icon, label) {
      var b = document.createElement("button");
      b.type = "button";
      b.dataset.mode = mode;
      b.innerHTML =
        '<span class="material-symbols-outlined" aria-hidden="true">' + icon + "</span>" + label;
      b.addEventListener("click", function () {
        setMode(mode);
      });
      return b;
    }
    var bTable = makeBtn("table", "table_rows", ar ? "جدول" : "Table");
    var bCards = makeBtn("cards", "grid_view", ar ? "كروت" : "Cards");
    wrap.appendChild(bTable);
    wrap.appendChild(bCards);
    row.appendChild(wrap);

    function setMode(mode) {
      var cards = mode === "cards";
      cl.classList.toggle("kent-cards-mode", cards);
      bCards.classList.toggle("is-active", cards);
      bTable.classList.toggle("is-active", !cards);
      try {
        localStorage.setItem(key, mode);
      } catch (e) {}
    }

    var toolbar = document.getElementById("toolbar");
    if (toolbar && toolbar.parentNode) {
      toolbar.parentNode.insertBefore(row, toolbar);
    } else {
      cl.insertBefore(row, cl.firstChild);
    }

    // Pages and trust stats read best as cards, so they open that way by default.
    var DEFAULTS = { page: "cards", truststat: "cards", collection: "cards", finish: "cards" };
    var saved = DEFAULTS[model] || "table";
    try {
      var stored = localStorage.getItem(key);
      if (stored) saved = stored;
    } catch (e) {}
    setMode(saved);
  }

  if (document.readyState !== "loading") init();
  else document.addEventListener("DOMContentLoaded", init);
})();
