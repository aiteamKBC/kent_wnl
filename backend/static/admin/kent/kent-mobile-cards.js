/* Reuse the server-rendered fields: no cloned controls or replacement forms. */
(function () {
  'use strict';
  function labelGallery() {
    document.querySelectorAll('.kent-crystal-gallery table, body.model-cataloguepage .formset-wrapper table').forEach(function (table) {
      var labels = Array.from(table.querySelectorAll('thead th')).map(function (h) { return h.textContent.trim().replace(/\s+/g, ' '); });
      table.querySelectorAll('tr.form-row').forEach(function (row) {
        Array.from(row.children).forEach(function (cell, i) { cell.dataset.mobileLabel = labels[i] || ''; });
      });
    });
  }
  function init() {
    labelGallery();
    var table = document.querySelector('.warehouse-table-scroll table') || document.getElementById('result_list');
    if (!table) return;
    var model = (document.body.className.match(/\bmodel-(\w+)/) || [])[1];
    // These pages already have dedicated mobile editors/cards.
    if (['homepage', 'page', 'truststat'].indexOf(model) !== -1) return;
    var warehouse = !!table.closest('.warehouse-table-scroll');
    var headers = Array.from(table.querySelectorAll('thead th'));
    if (!warehouse && headers.length < 3) return;
    if (table.dataset.mobileCardsReady) return;
    var ar = document.documentElement.lang.indexOf('ar') === 0;
    var media = window.matchMedia('(max-width: 1023px)');
    var cl = document.getElementById('changelist'), previousMode = null;
    function responsive() {
      document.body.classList.toggle('kent-mobile-card-page', media.matches);
      if (!cl) return;
      if (media.matches) {
        var active = cl.querySelector('.kent-view-toggle .is-active');
        previousMode = active ? active.dataset.mode : 'table';
        var cards = cl.querySelector('[data-mode="cards"]');
        var key = 'kentView:' + model, saved = null;
        try { saved = localStorage.getItem(key); } catch (e) {}
        if (cards) cards.click();
        try { if (saved === null) localStorage.removeItem(key); else localStorage.setItem(key, saved); } catch (e) {}
      } else if (previousMode) {
        var original = cl.querySelector('[data-mode="' + previousMode + '"]');
        if (original) original.click();
        previousMode = null;
      }
    }
    if (media.matches) responsive();
    var rows = Array.from(table.querySelectorAll('tbody tr')).filter(function (r) { return r.children.length > 1; });
    if (!rows.length) {
      media.addEventListener('change', function retry() { if (media.matches) { media.removeEventListener('change', retry); init(); } });
      return;
    }
    table.dataset.mobileCardsReady = 'true';
    table.classList.add('km-table');
    var headings = headers.map(function (h) {
      var copy = h.cloneNode(true);
      copy.querySelectorAll('.material-symbols-outlined').forEach(function (e) { e.remove(); });
      return copy.textContent.trim().replace(/\s+/g, ' ');
    });
    rows.forEach(function (row, index) {
      row.classList.add('km-card');
      var cells = Array.from(row.children), extra = [], titleFound = false;
      cells.forEach(function (cell, i) {
        var field = (cell.className.match(/\bfield-(\w+)/) || [])[1] || '';
        cell.classList.add('km-cell');
        cell.dataset.mobileLabel = headings[i] || '';
        var kind = 'extra';
        if (warehouse) {
          kind = ({0:'title',4:'stock',6:'price',7:'status',9:'edit'})[i] || 'extra';
        } else if (cell.matches('.action-checkbox')) kind = 'selection';
        else if (/^(primary_image|preview|cover_preview|image_preview)$/.test(field)) kind = 'image';
        else if (/^(name_display|name_ar|name|title|order_number|reference)$/.test(field) || (!titleFound && cell.tagName === 'TH')) kind = 'title';
        else if (/^(price|price_egp|price_display|total|total_display)$/.test(field)) kind = 'price';
        else if (/^(stock_quantity|stock_display|stock_badge)$/.test(field) && !(field === 'stock_badge' && row.querySelector('.field-stock_quantity'))) kind = 'stock';
        else if (/^(is_active|status|status_display)$/.test(field)) kind = 'status';
        else if (/^(edit_images|edit_button)$/.test(field)) kind = 'edit';
        else if (cell.matches('.field-actions_holder') || field === 'number') kind = 'extra';
        if (kind === 'title') titleFound = true;
        cell.classList.add('km-' + kind);
        if (kind === 'extra') {
          cell.id = cell.id || 'km-extra-' + index + '-' + i;
          extra.push(cell);
        }
      });
      if (!titleFound) {
        var first = cells.find(function (c) { return !c.matches('.km-selection,.km-image'); });
        if (first) { first.classList.remove('km-extra'); first.classList.add('km-title'); extra = extra.filter(function (c) { return c !== first; }); }
      }
      // Keep validation errors and any later invalid field reachable.
      function reveal() { row.classList.add('km-expanded'); button.setAttribute('aria-expanded', 'true'); button.textContent = ar ? 'تفاصيل أقل' : 'Less details'; }
      var action = document.createElement('td'); action.className = 'km-more';
      var button = document.createElement('button'); button.type = 'button';
      button.textContent = ar ? 'تفاصيل أكتر' : 'More details';
      button.setAttribute('aria-expanded', 'false');
      button.setAttribute('aria-controls', extra.map(function (c) { return c.id; }).join(' '));
      button.addEventListener('click', function () {
        if (!row.classList.contains('km-expanded')) reveal();
        else { row.classList.remove('km-expanded'); button.setAttribute('aria-expanded', 'false'); button.textContent = ar ? 'تفاصيل أكتر' : 'More details'; }
      });
      action.appendChild(button);
      if (extra.length) row.appendChild(action);
      row.addEventListener('invalid', reveal, true);
      if (row.querySelector('.errorlist,.errors')) reveal();
    });
    media.addEventListener('change', responsive);

  }
  function start() { setTimeout(function () { setTimeout(init, 0); }, 0); }
  document.addEventListener('formset:added', labelGallery);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
