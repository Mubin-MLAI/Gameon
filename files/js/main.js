/* GameOn: global logic. Loaded on every page after GSAP, ScrollTrigger and Lenis. */
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const WHATSAPP = '919573392748';

  /* ---------- Shared components ---------- */
  const links = [['/', 'Home'], ['about.html', 'About'], ['pricing.html', 'Book & Pricing'], ['gallery.html', 'Gallery & Events'], ['contactus.html', 'Contact Us']];
  const here = location.pathname;

  const navbar = `
  <header id="nav" class="fixed inset-x-0 top-0 z-50 transition-all duration-300">
    <nav class="container-x flex h-20 items-center justify-between" aria-label="Main">
      <a href="/" class="flex items-center" aria-label="GameOn home"><img src="/static/img/gameon-logo.jpeg" alt="GameOn — Let's begin" class="h-16 w-16 rounded-full object-cover"></a>
      <ul class="hidden items-center gap-8 lg:flex">
        ${links.map(([h, t]) => `<li><a href="${h}" class="text-sm font-medium transition-colors hover:text-turf ${h === here ? 'text-turf' : 'text-white/80'}">${t}</a></li>`).join('')}
      </ul>
      <a href="/portal/" class="btn btn-primary magnetic hidden lg:inline-flex">Book a Slot</a>
      <button id="menu-btn" class="lg:hidden" aria-label="Open menu" aria-expanded="false">
        <span class="block h-0.5 w-7 bg-white"></span><span class="mt-1.5 block h-0.5 w-7 bg-white"></span><span class="mt-1.5 block h-0.5 w-5 bg-turf"></span>
      </button>
    </nav>
    <div id="mobile-menu" class="hidden border-t border-white/10 bg-night/95 backdrop-blur-xl lg:hidden">
      <ul class="container-x flex flex-col gap-1 py-4">
        ${links.map(([h, t]) => `<li><a href="${h}" class="block py-3 text-lg font-medium ${h === here ? 'text-turf' : ''}">${t}</a></li>`).join('')}
      </ul>
    </div>
  </header>`;

  const footer = `
  <footer class="relative border-t border-white/10 bg-panel pt-16 pb-8">
    <div class="container-x grid gap-10 md:grid-cols-4">
      <div class="md:col-span-2">
        <a href="/" class="inline-flex items-center" aria-label="GameOn home"><img src="/static/img/gameon-logo.jpeg" alt="GameOn — Let's begin" class="h-24 w-24 rounded-full object-cover"></a>
        <p class="mt-4 max-w-sm text-white/60">Floodlit cricket, football and tennis turf. Book a slot, bring your team, play hard.</p>
        <form id="newsletter" class="mt-6 flex max-w-sm gap-2">
          <label for="nl-email" class="sr-only">Email address</label>
          <input id="nl-email" type="email" required placeholder="Your email" class="w-full rounded-full border border-white/15 bg-white/5 px-5 py-3 text-sm placeholder:text-white/40 focus:border-turf focus:outline-none">
          <button class="btn btn-primary shrink-0 !px-5 !py-3 text-sm">Subscribe</button>
        </form>
        <p id="nl-msg" class="mt-2 h-5 text-sm text-turf" role="status"></p>
      </div>
      <div><h2 class="font-display text-xl tracking-wide">Quick links</h2>
        <ul class="mt-4 space-y-2 text-white/60">${links.map(([h, t]) => `<li><a class="hover:text-turf" href="${h}">${t}</a></li>`).join('')}</ul></div>
      <div><h2 class="font-display text-xl tracking-wide">Follow us</h2>
        <ul class="mt-4 space-y-2 text-white/60"><li><a class="hover:text-turf" href="https://www.instagram.com/gameon.letsbegin/" target="_blank" rel="noopener noreferrer">Instagram</a></li><li><a class="hover:text-turf" href="#">Facebook</a></li><li><a class="hover:text-turf" href="#">YouTube</a></li></ul></div>
    </div>
    <p class="container-x mt-12 text-sm text-white/40">&copy; ${new Date().getFullYear()} GameOn Sports Turf. All rights reserved.</p>
  </footer>`;

  const extras = `
  <style>
    @media (max-width: 1023px) {
      #nav{background:rgba(57,46,31,.54);-webkit-backdrop-filter:blur(20px);backdrop-filter:blur(20px)}
      #mobile-menu{background:rgba(57,46,31,.46);-webkit-backdrop-filter:blur(24px);backdrop-filter:blur(24px)}
    }
    #back-to-top{position:fixed;right:1.25rem;bottom:5.75rem;z-index:49;display:grid;width:3.25rem;height:3.25rem;place-items:center;border:1px solid rgba(217,170,82,.55);border-radius:50%;background:rgba(23,21,18,.92);color:#e8bd68;box-shadow:0 6px 20px rgba(0,0,0,.35);backdrop-filter:blur(10px);cursor:pointer;transition:transform .2s ease,background-color .2s ease,border-color .2s ease,box-shadow .2s ease}
    #back-to-top:hover{transform:translateY(-3px);border-color:#e8bd68;background:#d9aa52;color:#171512;box-shadow:0 0 24px rgba(217,170,82,.32)}
    #back-to-top:focus-visible{outline:2px solid #e8bd68;outline-offset:4px}
    #back-to-top svg{width:1.25rem;height:1.25rem}
    #back-to-top[hidden]{display:none}
  </style>
  <div id="preloader" class="fixed inset-0 z-[100] flex flex-col items-center justify-center bg-night">
    <div id="pl-ball" class="ball-cricket h-10 w-10 rounded-full"></div>
    <div id="pl-shadow" class="mt-2 h-1.5 w-10 rounded-full bg-turf/40 blur-sm"></div>
    <img id="pl-logo" src="/static/img/gameon-logo.jpeg" alt="GameOn — Let's Begin" class="mt-8 h-48 w-48 rounded-full object-cover opacity-0">
  </div>
  <div id="sweep" class="pointer-events-none fixed inset-0 z-[90] -translate-x-full bg-turf"></div>
  <div id="progress" class="fixed left-0 top-0 z-[80] h-1 w-full origin-left scale-x-0 bg-turf shadow-glow"></div>
  <div id="cursor" class="pointer-events-none fixed left-0 top-0 z-[95] hidden h-8 w-8 rounded-full border border-turf mix-blend-difference md:block"></div>
  <a href="https://wa.me/${WHATSAPP}?text=Hi%20GameOn%2C%20I%27d%20like%20to%20book%20a%20slot" target="_blank" rel="noopener" aria-label="Chat on WhatsApp"
     class="fixed bottom-5 right-5 z-50 flex h-14 w-14 items-center justify-center rounded-full bg-[#25D366] shadow-glow transition-transform hover:scale-110">
    <svg viewBox="0 0 24 24" class="h-7 w-7 fill-white" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15L2 22l5.2-1.4A10 10 0 1 0 12 2Zm5.800 14.200c-.2.700-1.400 1.300-1.900 1.400-.5.100-1.100.100-1.800-.1a14 14 0 0 1-4.800-2.900 10.700 10.700 0 0 1-2-2.700c-.5-1-.2-1.900.3-2.500.3-.3.600-.4.800-.4h.6c.2 0 .4 0 .6.500l.8 1.900c.1.200.1.400 0 .6l-.4.500c-.2.200-.3.400-.1.700.6 1 1.400 1.800 2.400 2.300.3.200.5.100.7-.1l.7-.9c.2-.3.400-.2.700-.1l1.800.9c.3.100.5.200.5.400 0 .300 0 .900-.2 1.600Z"/></svg>
  </a>`;
  const backToTop = document.createElement('button');
  backToTop.id = 'back-to-top';
  backToTop.type = 'button';
  backToTop.setAttribute('aria-label', 'Back to top');
  backToTop.hidden = true;
  backToTop.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg>';

  document.getElementById('site-header').innerHTML = navbar;
  document.getElementById('site-footer').innerHTML = footer;
  document.body.insertAdjacentHTML('beforeend', extras);
  document.body.appendChild(backToTop);

  gsap.registerPlugin(ScrollTrigger);

  /* ---------- Smooth scroll (Lenis) wired to the GSAP ticker ---------- */
  let lenis = null;
  if (!reduce && window.Lenis) {
    lenis = new Lenis({ lerp: 0.1 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add((t) => lenis.raf(t * 1000));
    gsap.ticker.lagSmoothing(0);
  }

  /* ---------- Navbar: transparent at top, blurred after scrolling ---------- */
  const nav = document.getElementById('nav');
  const onScroll = () => {
    const s = scrollY > 40;
    nav.classList.toggle('bg-night/70', s);
    nav.classList.toggle('backdrop-blur-xl', s);
    backToTop.hidden = scrollY <= 300;
  };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  backToTop.addEventListener('click', () => {
    if (lenis) lenis.scrollTo(0);
    else if (reduce) window.scrollTo(0, 0);
    else window.scrollTo({ top: 0, behavior: 'smooth' });
  });
  const mb = document.getElementById('menu-btn'), mm = document.getElementById('mobile-menu');
  mb.addEventListener('click', () => {
    const open = mm.classList.toggle('hidden');
    mb.setAttribute('aria-expanded', String(!open));
  });

  /* ---------- Scroll progress bar ---------- */
  gsap.to('#progress', { scaleX: 1, ease: 'none', scrollTrigger: { scrub: 0.2, start: 0, end: 'max' } });

  /* ---------- Preloader: bouncing ball, then logo reveal ---------- */
  const pl = document.getElementById('preloader');
  const finishPreload = () => { pl.remove(); document.dispatchEvent(new Event('gameon:ready')); };
  const preloaderPlayed = sessionStorage.getItem('gameon:preloader-played') === 'true';
  if (reduce || preloaderPlayed) finishPreload();
  else {
    sessionStorage.setItem('gameon:preloader-played', 'true');
    gsap.timeline({ onComplete: finishPreload })
      .to('#pl-ball', { y: -90, duration: 0.45, ease: 'power2.out', repeat: 3, yoyo: true })
      .to('#pl-shadow', { scaleX: 0.5, duration: 0.45, repeat: 3, yoyo: true }, 0)
      .to('#pl-ball', { scale: 0, duration: 0.25 })
      .to('#pl-logo', { opacity: 1, letterSpacing: '0.2em', duration: 0.6, ease: 'power3.out' }, '<')
      .to(pl, { yPercent: -100, duration: 0.7, ease: 'power4.inOut', delay: 0.3 });
  }

  /* ---------- Page transitions: gold sweep on link click, then navigate ---------- */
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href]');
    if (!a || a.target === '_blank' || e.metaKey || e.ctrlKey) return;
    if (/^(mailto|tel):/.test(a.getAttribute('href'))) return;
    const url = new URL(a.href, location.href);
    if (url.origin !== location.origin || (url.pathname === location.pathname && url.hash)) return;
    e.preventDefault();
    if (reduce) return (location.href = a.href);
    gsap.to('#sweep', { xPercent: 100, duration: 0.55, ease: 'power3.inOut', onComplete: () => (location.href = a.href) });
  });
  // Reset the sweep if the page is restored from the back/forward cache
  addEventListener('pageshow', (e) => e.persisted && gsap.set('#sweep', { xPercent: -100 }));

  /* ---------- Custom cursor (fine pointers only) ---------- */
  const cur = document.getElementById('cursor');
  if (!reduce && matchMedia('(pointer: fine)').matches) {
    document.body.classList.add('has-cursor');
    const qx = gsap.quickTo(cur, 'x', { duration: 0.2 }), qy = gsap.quickTo(cur, 'y', { duration: 0.2 });
    addEventListener('mousemove', (e) => { qx(e.clientX - 16); qy(e.clientY - 16); });
    document.addEventListener('mouseover', (e) =>
      gsap.to(cur, { scale: e.target.closest('a,button,input,select,textarea') ? 1.8 : 1, duration: 0.25 }));
  } else cur.remove();

  /* ---------- Magnetic buttons ---------- */
  document.addEventListener('pointermove', (e) => {
    if (reduce) return;
    document.querySelectorAll('.magnetic').forEach((el) => {
      const r = el.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
      const near = Math.hypot(dx, dy) < Math.max(r.width, 90);
      gsap.to(el, { x: near ? dx * 0.25 : 0, y: near ? dy * 0.25 : 0, duration: 0.35, ease: 'power2.out' });
    });
  });

  /* ---------- Ripple on any .btn ---------- */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.btn'); if (!b) return;
    const r = b.getBoundingClientRect(), d = Math.max(r.width, r.height) / 4, s = document.createElement('span');
    s.className = 'ripple-dot';
    s.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    b.appendChild(s); setTimeout(() => s.remove(), 650);
  });

  /* ---------- Newsletter (placeholder: wire to your email provider) ---------- */
  document.getElementById('newsletter').addEventListener('submit', (e) => {
    e.preventDefault();
    document.getElementById('nl-msg').textContent = 'You\u2019re in. See you on the turf.';
    e.target.reset();
  });

  /* ---------- Shared helpers for page scripts ---------- */
  window.gameon = {
    reduce, lenis, WHATSAPP,
    // Wrap each word so it can slide up from behind a mask
    splitWords(el) {
      el.innerHTML = el.textContent.trim().split(/\s+/)
        .map((w) => `<span class="inline-block overflow-hidden align-bottom"><span class="word inline-block">${w}</span></span>`).join(' ');
      return el.querySelectorAll('.word');
    },
  };
})();
