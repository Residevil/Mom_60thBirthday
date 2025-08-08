document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss flash messages
  const flashes = document.querySelectorAll('.flash');
  setTimeout(() => {
    flashes.forEach(el => el.remove());
  }, 4000);
});