/* Reuse Django's bundled Select2 for native dropdowns, including added inlines.
 * Existing autocomplete widgets retain their own AJAX configuration. */
(() => {
  const config = document.currentScript.dataset;
  const load = src => new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
  async function init() {
    const previousJQuery = window.jQuery;
    const previousDollar = window.$;
    try {
      if (!window.django?.jQuery) {
        await load(config.jquery);
        window.django = { ...window.django, jQuery: window.jQuery };
      }
      const $ = window.django.jQuery;
      if (!$.fn.select2) {
        window.jQuery = $;
        await load(config.select2);
      }
      const enhance = () => {
        document.querySelectorAll('select').forEach(select => {
          if (select.matches('.select2-hidden-accessible,[data-ajax--url],.unfold-filter-autocomplete,.selectfilter,.selectfilterstacked') ||
              select.closest('.empty-form,.selector') || select.id.includes('__prefix__') || select.size > 1) return;
          $(select).select2({
            width: '100%',
            dir: select.closest('[dir]')?.dir || document.documentElement.dir || 'ltr',
            minimumResultsForSearch: 8,
            dropdownParent: $(select.closest('[role="dialog"],#filter-form') || document.body),
          });
          // Select2 emits a jQuery change, while horizontal filters listen for
          // a bubbling native input event. Keep their existing submit behavior.
          $(select).on('change.kentDropdown', event => {
            if (!event.originalEvent) {
              select.dispatchEvent(new Event('input', { bubbles: true }));
              select.dispatchEvent(new Event('change', { bubbles: true }));
            }
          });
        });
      };
      enhance();
      // A wrapping <label> otherwise forwards the click to the hidden native
      // select after Select2 opens, stealing focus and invoking the OS picker.
      document.addEventListener('click', event => {
        if (event.target.closest?.('.select2-container')?.closest('label')) {
          event.preventDefault();
        }
      });
      document.addEventListener('formset:added', () => setTimeout(enhance, 0));
      document.addEventListener('htmx:afterSwap', enhance);
      // Inline forms and dynamically replaced filters need the same dropdown.
      // Ignore Select2's own menu/option rendering to avoid an observer loop.
      new MutationObserver(records => {
        if (records.some(record => Array.from(record.addedNodes).some(node =>
          node.nodeType === 1 && (node.matches('select') || node.querySelector('select'))
        ))) enhance();
      }).observe(document.body, { childList: true, subtree: true });
      document.addEventListener('reset', event => {
        setTimeout(() => $(event.target).find('select.select2-hidden-accessible').trigger('change.select2'), 0);
      });
    } catch (error) {
      // Native selects remain functional if a local dependency cannot load.
      console.warn('Kent dropdown enhancement unavailable', error);
    } finally {
      window.jQuery = previousJQuery;
      window.$ = previousDollar;
    }
  }
  // Do not wait for product photos or other slow assets before styling controls.
  if (document.readyState !== 'loading') init();
  else document.addEventListener('DOMContentLoaded', init, { once: true });
})();
