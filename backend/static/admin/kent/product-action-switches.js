document.addEventListener('DOMContentLoaded', () => {
  const en = document.documentElement.lang.startsWith('en');
  const tr = (ar, english) => en ? english : ar;
  const switches = document.querySelectorAll('input[type="checkbox"][name*="_show_"]');
  const csrf = document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
  const base = window.location.pathname.match(/^(.*\/core\/sitesettings\/)/)?.[1];
  if (!csrf || !base) return;
  const description = switches[0]?.closest('fieldset')?.querySelector('.description');
  if (description) description.textContent = tr('كل مفتاح يتحفظ تلقائيًا. انتظري «تم الحفظ»؛ يصل التغيير للعميل خلال نحو ٥ ثوانٍ. الأطقم والقطع والكريستالات أقسام مستقلة.', 'Switches save automatically. Wait for confirmation. Active storefront pages update in about 5 seconds. Sets, pieces and crystals are independent.');
  let pending = 0;
  switches.forEach((input) => {
    if (!/^(sets|pieces|crystals)_show_/.test(input.name)) return;
    let saved = input.checked;
    let statusTimer;
    const status = document.createElement('span');
    status.setAttribute('role', 'status');
    status.style.cssText = 'display:block;font-size:12px;margin-top:6px';
    input.parentElement.appendChild(status);
    input.addEventListener('change', async () => {
      clearTimeout(statusTimer);
      const value = input.checked;
      input.disabled = true;
      pending++;
      status.textContent = tr('جارٍ الحفظ…', 'Saving…');
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15000);
      try {
        const response = await fetch(base + 'product-actions/', {
          method: 'POST', credentials: 'same-origin',
          signal: controller.signal,
          headers: { 'X-CSRFToken': csrf },
          body: new URLSearchParams({ field: input.name, value: String(value) }),
        });
        if (!response.ok) throw new Error('Save failed');
        const result = await response.json();
        if (result.value !== value) throw new Error('Unexpected response');
        saved = value;
        status.textContent = value ? tr('تم الحفظ — ظاهر للعميل', 'Saved — visible to customers') : tr('تم الحفظ — مخفي عن العميل', 'Saved — hidden from customers');
        statusTimer = setTimeout(() => { status.textContent = ''; }, 2000);
      } catch {
        input.checked = saved;
        input.dispatchEvent(new Event('input', { bubbles: true }));
        status.textContent = tr('تعذّر تأكيد الحفظ. حدّثي الصفحة للتحقق أو أعيدي المحاولة.', 'Could not confirm the save. Reload to verify or try again.');
      } finally {
        clearTimeout(timeout);
        input.disabled = false;
        pending--;
      }
    });
  });
  document.querySelector('form#sitesettings_form')?.addEventListener('submit', (event) => {
    if (pending) { event.preventDefault(); alert(tr('انتظري اكتمال حفظ الأزرار أولًا.', 'Please wait for the switches to finish saving.')); }
  });
  window.addEventListener('beforeunload', (event) => {
    if (pending) { event.preventDefault(); event.returnValue = ''; }
  });
});
