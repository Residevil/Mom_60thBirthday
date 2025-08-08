document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.timeline-item').forEach(item => {
    const content = item.querySelector('.timeline-content');
    content.style.maxHeight = 'none';
    content.style.transition = 'max-height 0.3s ease';

    item.addEventListener('click', () => {
      if (content.dataset.open === 'true') {
        content.style.maxHeight = '0px';
        content.dataset.open = 'false';
      } else {
        content.style.maxHeight = content.scrollHeight + 'px';
        content.dataset.open = 'true';
      }
    });

    // Start collapsed
    content.dataset.open = 'false';
    content.style.overflow = 'hidden';
    content.style.maxHeight = '0px';
  });
});