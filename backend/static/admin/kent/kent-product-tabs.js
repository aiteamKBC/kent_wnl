/* Product-type tab switcher on Crystal / Set / Piece add & change forms. */
(function () {
  "use strict";

  var ADMIN_CATALOG = "/admin/catalog/";
  var TABS = [
    { model: "crystalproduct", ar: "كريستال", en: "Crystal", icon: "diamond" },
    { model: "deskset", ar: "طقم", en: "Set", icon: "layers" },
    { model: "piece", ar: "قطعة", en: "Piece", icon: "deployed_code" },
  ];
  var TAB_MODELS = TABS.map(function (t) { return t.model; });

  function init() {
    var model = (document.body.className.match(/\bmodel-([a-z0-9_]+)/) || [])[1];
    if (!model || TAB_MODELS.indexOf(model) === -1) return;
    // Only on change forms, not changelists
    if (document.getElementById("changelist")) return;
    var form = document.querySelector("#content form");
    if (!form) return;

    var ar = (document.documentElement.getAttribute("lang") || "ar").indexOf("ar") === 0;

    var wrap = document.createElement("div");
    wrap.className = "kent-product-type-tabs";

    var label = document.createElement("span");
    label.className = "kent-product-type-label";
    label.textContent = ar ? "نوع المنتج" : "Product type";
    wrap.appendChild(label);

    var bar = document.createElement("div");
    bar.className = "kent-product-type-bar";
    TABS.forEach(function (t) {
      var active = t.model === model;
      var el = document.createElement(active ? "span" : "a");
      if (!active) el.href = ADMIN_CATALOG + t.model + "/add/";
      el.className = "kent-product-type-tab" + (active ? " is-active" : "");
      el.innerHTML =
        '<span class="material-symbols-outlined" aria-hidden="true">' +
        t.icon + "</span>" + (ar ? t.ar : t.en);
      bar.appendChild(el);
    });
    wrap.appendChild(bar);

    // Insert before the first content block inside the form
    var anchor = form.querySelector("fieldset, .flex, div");
    if (anchor) anchor.parentNode.insertBefore(wrap, anchor);
    else form.insertBefore(wrap, form.firstChild);
  }

  if (document.readyState !== "loading") init();
  else document.addEventListener("DOMContentLoaded", init);
})();
