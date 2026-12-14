/* Every navigation link stays visible; fit the complete sidebar to the viewport. */
(() => {
  const init = () => {
    const sidebar = document.getElementById('nav-sidebar');
    const inner = document.getElementById('nav-sidebar-inner');
    if (!sidebar || !inner) return;
    let frame;
    const fit = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        inner.style.zoom = '1';
        inner.style.width = '100%';
        inner.style.minHeight = '0';
        const natural = inner.scrollHeight;
        const available = window.innerHeight - 2;
        const scale = Math.min(1, available / natural);
        inner.style.zoom = String(scale);
        inner.style.width = `${100 / scale}%`;
        inner.style.minHeight = `${available / scale}px`;
      });
    };
    window.addEventListener('resize', fit, { passive: true });
    document.fonts?.ready.then(fit);
    inner.querySelectorAll('img').forEach(img => img.addEventListener('load', fit));
    fit();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
