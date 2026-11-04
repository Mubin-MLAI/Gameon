/* Home page animations. Runs after main.js (needs window.gameon). */
(() => {
  const { reduce, splitWords } = window.gameon;

  /* ---------- Hero: split-text headline reveal (waits for preloader) ---------- */
  const words = splitWords(document.getElementById('hero-title'));
  const heroIn = () => {
    if (reduce) return;
    gsap.timeline({ defaults: { ease: 'power4.out' } })
      .from(words, { yPercent: 110, rotate: 4, duration: 1, stagger: 0.08 })
      .from('.hero-fade', { y: 24, opacity: 0, duration: 0.7, stagger: 0.12 }, '-=0.5')
      .from('.hero-ball', { scale: 0, opacity: 0, duration: 0.9, stagger: 0.15, ease: 'back.out(2)' }, '-=0.8');
  };
  document.addEventListener('gameon:ready', heroIn, { once: true });

  if (!reduce) {
    /* Parallax: each ball drifts at its own speed while scrolling and follows the mouse slightly */
    gsap.utils.toArray('.hero-ball').forEach((b) => {
      const depth = parseFloat(b.dataset.depth || 1);
      gsap.to(b, { yPercent: -60 * depth, ease: 'none', scrollTrigger: { trigger: '#hero', start: 'top top', end: 'bottom top', scrub: true } });
    });
    const qs = gsap.utils.toArray('.hero-ball-inner').map((el) => [gsap.quickTo(el, 'x', { duration: 0.8 }), gsap.quickTo(el, 'y', { duration: 0.8 }), parseFloat(el.dataset.depth || 1)]);
    addEventListener('mousemove', (e) => {
      const nx = e.clientX / innerWidth - 0.5, ny = e.clientY / innerHeight - 0.5;
      qs.forEach(([x, y, d]) => { x(nx * 60 * d); y(ny * 60 * d); });
    });

    /* Scroll reveals */
    gsap.utils.toArray('[data-reveal]').forEach((el) =>
      gsap.from(el, { y: 50, opacity: 0, duration: 0.9, ease: 'power3.out', scrollTrigger: { trigger: el, start: 'top 85%' } }));
    gsap.utils.toArray('[data-stagger]').forEach((wrap) =>
      gsap.from(wrap.children, { y: 60, opacity: 0, duration: 0.8, stagger: 0.12, ease: 'power3.out', scrollTrigger: { trigger: wrap, start: 'top 80%' } }));

    /* Hover tilt + glow follow on sport cards */
    document.querySelectorAll('.tilt').forEach((card) => {
      const glow = card.querySelector('.tilt-glow');
      card.addEventListener('pointermove', (e) => {
        const r = card.getBoundingClientRect(), px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
        gsap.to(card, { rotateY: (px - 0.5) * 14, rotateX: (0.5 - py) * 14, transformPerspective: 800, duration: 0.4 });
        if (glow) glow.style.background = `radial-gradient(400px circle at ${px * 100}% ${py * 100}%, rgba(217,170,82,.25), transparent 60%)`;
      });
      card.addEventListener('pointerleave', () => gsap.to(card, { rotateX: 0, rotateY: 0, duration: 0.6 }));
    });
  }

  /* ---------- Stat counters ---------- */
  document.querySelectorAll('[data-count]').forEach((el) => {
    const end = parseFloat(el.dataset.count), dec = el.dataset.count.includes('.') ? 1 : 0, suffix = el.dataset.suffix || '';
    const set = (v) => (el.textContent = v.toLocaleString('en-IN', { minimumFractionDigits: dec, maximumFractionDigits: dec }) + suffix);
    if (reduce) return set(end);
    const o = { v: 0 };
    ScrollTrigger.create({ trigger: el, start: 'top 90%', once: true,
      onEnter: () => gsap.to(o, { v: end, duration: 2, ease: 'power2.out', onUpdate: () => set(o.v) }) });
  });

  /* ---------- Testimonials carousel (autoplay, dots, pause on hover) ---------- */
  const track = document.getElementById('t-track'), dots = document.querySelectorAll('.t-dot');
  const box = document.getElementById('t-box');
  if (track && box && dots.length) {
    let i = 0, timer;
    const go = (n) => {
      i = (n + dots.length) % dots.length;
      gsap.to(track, { xPercent: -100 * i, duration: reduce ? 0 : 0.7, ease: 'power3.inOut' });
      dots.forEach((d, k) => { d.classList.toggle('bg-turf', k === i); d.classList.toggle('bg-white/25', k !== i); d.setAttribute('aria-current', k === i); });
    };
    const play = () => { if (!reduce) timer = setInterval(() => go(i + 1), 5000); };
    dots.forEach((d, k) => d.addEventListener('click', () => { clearInterval(timer); go(k); play(); }));
    box.addEventListener('mouseenter', () => clearInterval(timer));
    box.addEventListener('mouseleave', play);
    go(0); play();
  }
})();
