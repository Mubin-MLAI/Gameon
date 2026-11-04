/* Scroll-scrubbed sport scenes: cricket shot, football kick, tennis rally.
   One pinned section; scrolling drives a single GSAP timeline (scrub). */
(() => {
  const { reduce } = window.gameon;
  const scenes = ['#sc-cricket', '#sc-football', '#sc-tennis'];
  const caps = ['#cap-cricket', '#cap-football', '#cap-tennis'];

  /* Reduced motion: no pin, no scrub. Show every scene stacked in its resting pose. */
  if (reduce) {
    document.querySelector('#play-pin').style.height = 'auto';
    document.querySelector('#play-stage').style.aspectRatio = 'auto';
    scenes.forEach((s) => Object.assign(document.querySelector(s).style, { position: 'relative', aspectRatio: '2/1', height: 'auto', marginBottom: '1rem' }));
    document.querySelector('#play-caps').style.height = 'auto';
    caps.forEach((c) => (document.querySelector(c).style.position = 'relative'));
    return;
  }

  /* Starting poses. Pivots (svgOrigin) are shoulder / hip joints, set once and reused by later tweens. */
  gsap.set([...scenes.slice(1), ...caps.slice(1)], { opacity: 0 });
  gsap.set('#c-arm', { rotation: -150, svgOrigin: '420 185' });
  gsap.set('#c-ball', { x: 40, y: 120 });
  gsap.set('#f-leg', { rotation: 55, svgOrigin: '300 245' });
  gsap.set('#f-arm', { rotation: -40, svgOrigin: '300 190' });
  gsap.set('#f-ball', { x: 365, y: 316 });
  gsap.set('#t-arm', { rotation: -100, svgOrigin: '250 190' });
  gsap.set('#t-ball', { x: 770, y: 120 });

  const tl = gsap.timeline({
    defaults: { ease: 'none' },
    scrollTrigger: { trigger: '#play', start: 'top top', end: '+=300%', pin: true, scrub: 1, anticipatePin: 1 },
  });

  const flash = (id, origin, at) =>
    tl.fromTo(id, { opacity: 1, scale: 0.3, svgOrigin: origin }, { opacity: 0, scale: 1.6, duration: 0.2 }, at);

  /* ---- Scene 1: cricket. Ball bounces in, bat swings, ball is driven away ---- */
  let b = 0;
  tl.to('#c-arm', { rotation: 0, ease: 'power2.in', duration: 0.5 }, b)
    .to('#c-arm', { rotation: 40, ease: 'power2.out', duration: 0.15 }, b + 0.5)
    .to('#c-ball', { x: 340, duration: 0.5 }, b)
    .to('#c-ball', { y: 316, ease: 'power2.in', duration: 0.3 }, b)
    .to('#c-ball', { y: 292, ease: 'power2.out', duration: 0.2 }, b + 0.3);
  flash('#c-hit', '340 296', b + 0.5);
  tl.to('#c-ball', { x: 90, ease: 'power1.out', duration: 0.5 }, b + 0.5)
    .to('#c-ball', { y: 40, ease: 'power2.out', duration: 0.5 }, b + 0.5);

  /* ---- Scene 2: football. Backswing, strike, ball arcs into the net ---- */
  b = 1.4;
  tl.to('#f-leg', { rotation: -50, ease: 'power2.in', duration: 0.5 }, b)
    .to('#f-leg', { rotation: -75, ease: 'power2.out', duration: 0.15 }, b + 0.5)
    .to('#f-arm', { rotation: 40, ease: 'power1.inOut', duration: 0.6 }, b);
  flash('#f-hit', '362 310', b + 0.5);
  tl.to('#f-ball', { x: 710, duration: 0.5 }, b + 0.5)
    .to('#f-ball', { y: 160, ease: 'power2.out', duration: 0.25 }, b + 0.5)
    .to('#f-ball', { y: 300, ease: 'power2.in', duration: 0.25 }, b + 0.75)
    .to('#f-net', { scaleX: 1.1, svgOrigin: '650 275', duration: 0.08 }, b + 0.97)
    .to('#f-net', { scaleX: 1, duration: 0.06 }, b + 1.05);

  /* ---- Scene 3: tennis. Ball bounces in, forehand returns it over the net ---- */
  b = 2.8;
  tl.to('#t-arm', { rotation: 0, ease: 'power2.in', duration: 0.5 }, b)
    .to('#t-arm', { rotation: 35, ease: 'power2.out', duration: 0.15 }, b + 0.5)
    .to('#t-ball', { x: 325, duration: 0.5 }, b)
    .to('#t-ball', { y: 316, ease: 'power2.in', duration: 0.19 }, b)
    .to('#t-ball', { y: 158, ease: 'power2.out', duration: 0.31 }, b + 0.19);
  flash('#t-hit', '325 158', b + 0.5);
  tl.to('#t-ball', { x: 720, duration: 0.5 }, b + 0.5)
    .to('#t-ball', { y: 95, ease: 'power2.out', duration: 0.2 }, b + 0.5)
    .to('#t-ball', { y: 316, ease: 'power2.in', duration: 0.3 }, b + 0.7);

  /* ---- Crossfades between scenes (scene + caption), progress bar, hint ---- */
  [0, 1].forEach((i) => {
    const t = i * 1.4 + 1;
    tl.to([scenes[i], caps[i]], { opacity: 0, duration: 0.2 }, t)
      .to([scenes[i + 1], caps[i + 1]], { opacity: 1, duration: 0.2 }, t + 0.2);
  });
  tl.to('#play-bar', { scaleX: 1, duration: 4 }, 0)
    .to('#play-hint', { opacity: 0, duration: 0.15 }, 0)
    .to({}, { duration: 0.2 }, 3.8);
})();
