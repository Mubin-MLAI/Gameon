/* Gallery category filters. */
(() => {
  const filters = document.querySelectorAll('.gallery-filter');
  const cards = document.querySelectorAll('.gallery-card');
  const count = document.getElementById('gallery-count');

  filters.forEach((button) => {
    button.addEventListener('click', () => {
      const selected = button.dataset.filter;
      let visible = 0;

      filters.forEach((filter) => {
        const active = filter === button;
        filter.setAttribute('aria-pressed', String(active));
        filter.classList.toggle('btn-primary', active);
        filter.classList.toggle('btn-ghost', !active);
      });

      cards.forEach((card) => {
        const show = selected === 'all' || card.dataset.category === selected;
        card.classList.toggle('hidden', !show);
        if (show) visible += 1;
      });

      count.textContent = selected === 'all'
        ? `Showing all ${visible} moments`
        : `Showing ${visible} ${selected} ${visible === 1 ? 'moment' : 'moments'}`;
    });
  });
})();
