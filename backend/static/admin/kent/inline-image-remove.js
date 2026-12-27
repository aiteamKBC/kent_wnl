// Delegate to the admin formset so deletion, undo and form counts stay native.
document.addEventListener('click', (event) => {
  const button = event.target.closest('[data-remove-inline-image]');
  if (!button) return;
  const group = button.closest('.form-group');
  if (!group || group.classList.contains('empty-form')) return;
  const checkbox = group.querySelector('input[type="checkbox"][name$="-DELETE"]');
  const removeNew = group.querySelector('.delete-template');
  event.preventDefault();
  if (checkbox && !checkbox.disabled) {
    if (!checkbox.checked) checkbox.click();
  } else if (removeNew) {
    removeNew.click();
  }
});
