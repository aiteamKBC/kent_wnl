(() => {
  function setup() {
    const input = document.querySelector('#id_show_download[data-save-url]');
    if (!input || input.dataset.autoSaveReady) return;
    input.dataset.autoSaveReady = 'true';
    const form = input.closest('form');
    const status = document.createElement('div');
    status.setAttribute('role', 'status');
    status.style.cssText = 'margin-top:8px;font-size:13px';
    input.parentElement.parentElement.append(status);
    const ar = document.documentElement.lang.startsWith('ar');
    let saved = input.checked;
    let saving = false;
    form.addEventListener('submit', event => {
      if (saving) event.preventDefault();
    });
    input.addEventListener('change', async () => {
      const selected = input.checked;
      saving = true;
      input.disabled = true;
      status.textContent = ar ? 'جارٍ حفظ ظهور الزر…' : 'Saving button visibility…';
      try {
        const response = await fetch(input.dataset.saveUrl, {
          method: 'POST',
          credentials: 'same-origin',
          headers: {
            'X-CSRFToken': form.querySelector('[name=csrfmiddlewaretoken]').value,
            'Content-Type': 'application/x-www-form-urlencoded',
          },
          body: new URLSearchParams({ show_download: String(selected) }),
        });
        if (!response.ok) throw new Error('Save failed');
        const data = await response.json();
        saved = data.show_download;
        input.checked = saved;
        input.defaultChecked = saved;
        status.textContent = ar
          ? (saved ? 'تم الحفظ — زر التحميل ظاهر' : 'تم الحفظ — زر التحميل مخفي')
          : (saved ? 'Saved — download button visible' : 'Saved — download button hidden');
      } catch {
        input.checked = saved;
        status.textContent = ar ? 'تعذّر الحفظ، حاولي مرة أخرى.' : 'Could not save. Please try again.';
      } finally {
        saving = false;
        input.disabled = false;
      }
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setup);
  else setup();
})();
