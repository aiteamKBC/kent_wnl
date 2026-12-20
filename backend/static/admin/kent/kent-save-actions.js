/* Move the original controls; retain each button's form owner and submit name. */
(function () {
  'use strict';
  function placeSaveActions() {
    const target = document.getElementById('kent-save-actions');
    if (!target) return; // Popup forms retain their own controls.
    const seen = new Set();
    const selector = ['_save', '_continue', '_addanother', '_saveasnew']
      .map(name => `button[name="${name}"],input[type="submit"][name="${name}"]`).join(',');
    document.querySelectorAll(`#main ${selector.split(',').join(',#main ')}`).forEach(button => {
      const form = button.form;
      if (!form || button.closest('template,.empty-form')) return;
      if (!form.id) form.id = 'kent-save-form';
      const key = [form.id, button.name, button.value, button.getAttribute('formaction') || ''].join('|');
      if (seen.has(key)) {
        button.hidden = true;
        button.classList.add('kent-duplicate-save');
        return;
      }
      seen.add(key);
      button.setAttribute('form', form.id);
      target.appendChild(button);
    });
    target.hidden = !target.children.length;
    document.querySelectorAll('#submit-row').forEach(row => {
      if (!row.querySelector('a,button:not(.kent-duplicate-save),input[type="submit"]:not(.kent-duplicate-save)')) row.hidden = true;
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', placeSaveActions, { once: true });
  else placeSaveActions();
})();
