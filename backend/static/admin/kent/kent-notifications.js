(() => {
  const init = () => {
    const button = document.querySelector('.kent-notify-toggle');
    const panel = document.getElementById('kent-notify-panel');
    if (!button || !panel) return;
    document.body.append(panel);
    const badge = button.querySelector('.kent-notify-count');
    const content = panel.querySelector('.kent-notify-content');
    const ar = document.documentElement.lang.startsWith('ar');
    let opened = false, busy = false;
    const place = () => {
      if (!opened) return;
      const box = button.getBoundingClientRect();
      const width = Math.min(320, innerWidth - 24);
      panel.style.width = `${width}px`;
      panel.style.left = `${Math.max(12, Math.min(innerWidth - width - 12, box.left + box.width / 2 - width / 2))}px`;
      panel.style.top = `${Math.max(12, Math.min(box.bottom + 8, innerHeight - panel.offsetHeight - 12))}px`;
    };
    const count = n => { badge.textContent = String(n); badge.hidden = !n; button.setAttribute('aria-label', `${ar ? 'الإشعارات' : 'Notifications'}: ${n}`); };
    const render = data => {
      count(data.unread);
      content.replaceChildren();
      if (!data.items.length) { content.textContent = ar ? 'لا توجد إشعارات جديدة.' : 'No new notifications.'; return; }
      const list = document.createElement('ul');
      for (const item of data.items) {
        const li = document.createElement('li'), a = document.createElement('a'), label = document.createElement('span'), time = document.createElement('time');
        a.href = item.url; a.className = item.unread ? 'is-unread' : '';
        label.textContent = item.label;
        time.dateTime = item.created_at;
        time.textContent = new Date(item.created_at).toLocaleString(ar ? 'ar-EG' : 'en-GB', { month:'short',day:'numeric',hour:'2-digit',minute:'2-digit' });
        a.append(label, time); li.append(a); list.append(li);
      }
      content.append(list); place();
    };
    const refresh = async () => {
      if (busy) return;
      busy = true;
      try {
        const response = await fetch(button.dataset.notificationsUrl, { cache:'no-store', credentials:'same-origin' });
        if (!response.ok) throw new Error('inbox');
        const data = await response.json(); render(data);
        if (opened && data.through) {
          const csrf = document.querySelector('[name=csrfmiddlewaretoken]')?.value;
          const seen = await fetch(button.dataset.notificationsUrl, { method:'POST', credentials:'same-origin', headers:{'Content-Type':'application/json','X-CSRFToken':csrf || ''}, body:JSON.stringify({through:data.through}) });
          if (!seen.ok) throw new Error('seen');
          const updated = await seen.json(); count(updated.unread);
        }
      } catch { if (opened) content.textContent = ar ? 'تعذر تحديث الإشعارات. أغلقي الجرس وافتحيه للمحاولة.' : 'Unable to refresh. Close and reopen to retry.'; }
      finally { busy = false; place(); }
    };
    const close = () => { opened = false; panel.hidden = true; button.setAttribute('aria-expanded','false'); };
    button.addEventListener('click', () => {
      if (opened) { close(); return; }
      opened = true; panel.hidden = false; button.setAttribute('aria-expanded','true');
      place(); void refresh();
    });
    document.addEventListener('click', e => { if (opened && !panel.contains(e.target) && !button.contains(e.target)) close(); });
    document.addEventListener('keydown', e => { if (opened && e.key === 'Escape') {close();button.focus();} });
    window.addEventListener('resize',place);
    document.addEventListener('visibilitychange',()=>{if(!document.hidden) void refresh();});
    setInterval(()=>{if(!document.hidden) void refresh();},15000);
    void refresh();
  };
  if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',init);else init();
})();
