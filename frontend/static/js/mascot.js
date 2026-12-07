/* ==========================================================================
   Mitra (ಮಿತ್ರ) - animated SVG robot mascot
   --------------------------------------------------------------------------
   One requestAnimationFrame loop drives everything that CSS can't express:
     - blinking, eye saccades, pointer-following gaze
     - eyebrow / head-tilt expressions per affective state
     - real-time lip-sync: the mouth shape follows the *audio* (RMS loudness for
       openness, spectral balance for width) when an AnalyserNode is attached,
       or a natural syllable-rhythm generator when only text-to-speech is
       available (browser voice fallback)
   CSS (style.css) handles floating, breathing, thruster flicker, rings, sparkles.

   States:  idle | listening | thinking | speaking | happy
   API:     Mitra.setState(s)  Mitra.attachAnalyser(an)  Mitra.startPseudoSpeech()
            Mitra.stopSpeech()  Mitra.wave(ms)  Mitra.flash('happy', ms)
   ========================================================================== */
(function () {
  'use strict';
  const svg = document.getElementById('mitra');
  if (!svg) return;

  const $ = (s) => svg.querySelector(s);
  const mouth = $('#mitra-mouth');
  const eyeL = $('.eye-l'), eyeR = $('.eye-r');
  const browL = $('.brow-l'), browR = $('.brow-r');
  const head = $('.m-head');
  const eq = Array.from(svg.querySelectorAll('.eqb'));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;

  const EYE = { L: [161, 172], R: [239, 172] };
  const BROW = { L: [161, 136], R: [239, 136] };

  // ---- per-state targets --------------------------------------------------
  const POSE = {
    idle:      { eyeS: 1.0,  tilt: 0,  browY: 0,  browR: 0,   smile: 7,  width: 32, open: 0 },
    listening: { eyeS: 1.14, tilt: -7, browY: -6, browR: 0,   smile: 1,  width: 24, open: 0.1 },
    thinking:  { eyeS: 0.82, tilt: 6,  browY: -2, browR: 10,  smile: -1, width: 22, open: 0 },
    speaking:  { eyeS: 1.0,  tilt: 0,  browY: -1, browR: 0,   smile: 3,  width: 32, open: 0 },
    happy:     { eyeS: 1.0,  tilt: 0,  browY: -4, browR: 0,   smile: 15, width: 44, open: 0.42 },
  };

  const S = {
    state: 'idle',
    t0: performance.now(),
    // blink
    nextBlink: 1800, blinkStart: -1,
    // gaze
    gx: 0, gy: 0, tgx: 0, tgy: 0, nextGaze: 0,
    ptr: { x: 0, y: 0, t: -1e9 },
    // expression (smoothed)
    cur: { eyeS: 1, tilt: 0, browY: 0, browR: 0, smile: 7, width: 32, open: 0 },
    // speech
    src: null,                // {type:'analyser', an, td, fd} | {type:'pseudo', t0}
    amp: 0, wide: 0.5,
    flashTimer: 0, prevState: 'idle',
  };

  // ---- public API ---------------------------------------------------------
  function setState(s) {
    if (!POSE[s]) return;
    S.state = s;
    svg.dataset.state = s;
    if (s !== 'speaking') { S.amp = 0; }
  }

  function attachAnalyser(analyser) {
    S.src = {
      type: 'analyser', an: analyser,
      td: new Uint8Array(analyser.fftSize),
      fd: new Uint8Array(analyser.frequencyBinCount),
    };
    setState('speaking');
  }

  function startPseudoSpeech() {
    S.src = { type: 'pseudo', t0: performance.now(), seed: Math.random() * 10 };
    setState('speaking');
  }

  function stopSpeech() {
    S.src = null;
    S.amp = 0;
    if (S.state === 'speaking') setState('idle');
  }

  function wave(ms = 2400) {
    svg.classList.add('waving');
    setTimeout(() => svg.classList.remove('waving'), ms);
  }

  function flash(state, ms = 2200) {
    clearTimeout(S.flashTimer);
    if (S.state !== state) S.prevState = S.state === 'happy' ? 'idle' : S.state;
    setState(state);
    S.flashTimer = setTimeout(() => setState(S.prevState === 'speaking' ? 'idle' : S.prevState), ms);
  }

  // ---- pointer gaze ---------------------------------------------------------
  window.addEventListener('pointermove', (e) => {
    S.ptr.x = e.clientX; S.ptr.y = e.clientY; S.ptr.t = performance.now();
  }, { passive: true });

  // ---- mouth geometry -------------------------------------------------------
  function drawMouth(open, width, smile) {
    const cx = 200, y = 216;
    const x0 = cx - width / 2, x1 = cx + width / 2;
    const upper = y + smile - open * 3;
    const lower = y + smile + open * 26 + 1;
    mouth.setAttribute('d', `M${x0} ${y} Q${cx} ${upper} ${x1} ${y} Q${cx} ${lower} ${x0} ${y}Z`);
    mouth.setAttribute('fill', open > 0.06 ? '#06122b' : 'none');
  }

  // ---- speech amplitude -----------------------------------------------------
  function readAmp(now) {
    const src = S.src;
    if (!src) return { a: 0, w: 0.5 };
    if (src.type === 'analyser') {
      const { an, td, fd } = src;
      an.getByteTimeDomainData(td);
      let sum = 0;
      for (let i = 0; i < td.length; i++) { const v = (td[i] - 128) / 128; sum += v * v; }
      const rms = Math.sqrt(sum / td.length);
      const a = clamp((rms - 0.012) * 7.5, 0, 1);
      an.getByteFrequencyData(fd);
      const binHz = an.context.sampleRate / an.fftSize;
      const bin = (hz) => Math.max(1, Math.round(hz / binHz));
      let lo = 0, hi = 0;
      for (let i = bin(150); i < bin(900); i++) lo += fd[i];
      for (let i = bin(1800); i < bin(4500) && i < fd.length; i++) hi += fd[i];
      const w = hi / (lo + hi + 1);       // 0 = "oo/aa" (round), 1 = "ee/ss" (wide)
      return { a, w };
    }
    // pseudo speech: syllable rhythm with phrase-level breathing
    const t = (now - src.t0) / 1000;
    const syl = Math.abs(Math.sin(t * Math.PI * 4.4 + Math.sin(t * 1.7 + src.seed) * 1.4));
    const phrase = 0.55 + 0.45 * Math.sin(t * 1.1 + src.seed);
    const pause = Math.sin(t * 0.55 + src.seed * 2) > 0.93 ? 0.05 : 1;
    return { a: clamp(syl * phrase * pause * 1.05, 0, 1), w: 0.5 + 0.4 * Math.sin(t * 5.3) };
  }

  // ---- main loop --------------------------------------------------------------
  function frame(now) {
    const t = now - S.t0;
    const pose = POSE[S.state];
    const k = 0.14;                          // expression smoothing

    // expression targets
    const cur = S.cur;
    for (const key of ['eyeS', 'tilt', 'browY', 'browR', 'smile', 'width']) {
      cur[key] = lerp(cur[key], pose[key], k);
    }

    // blink
    if (S.blinkStart < 0 && t > S.nextBlink && S.state !== 'happy') {
      S.blinkStart = t;
      S.nextBlink = t + 2200 + Math.random() * 3600;
      if (Math.random() < 0.18) S.nextBlink = t + 260;          // double blink
    }
    let blink = 0;
    if (S.blinkStart >= 0) {
      const p = (t - S.blinkStart) / 160;
      if (p >= 1) S.blinkStart = -1;
      else blink = Math.sin(p * Math.PI);
    }

    // gaze
    if (t > S.nextGaze) {
      S.nextGaze = t + 1400 + Math.random() * 2600;
      if (S.state === 'thinking') { S.tgx = (Math.random() < 0.5 ? -1 : 1) * 7; S.tgy = -6; S.nextGaze = t + 850; }
      else if (S.state === 'listening') { S.tgx = 0; S.tgy = 1; }
      else { S.tgx = (Math.random() - 0.5) * 9; S.tgy = (Math.random() - 0.5) * 5; }
    }
    if (now - S.ptr.t < 4000 && S.state !== 'thinking') {
      const r = svg.getBoundingClientRect();
      const dx = S.ptr.x - (r.left + r.width / 2), dy = S.ptr.y - (r.top + r.height * 0.34);
      S.tgx = clamp(dx / (r.width * 0.5), -1, 1) * 8;
      S.tgy = clamp(dy / (r.height * 0.5), -1, 1) * 5;
    }
    S.gx = lerp(S.gx, S.tgx, 0.12);
    S.gy = lerp(S.gy, S.tgy, 0.12);

    const sy = cur.eyeS * (1 - 0.93 * blink);
    const sx = 1 + (cur.eyeS - 1) * 0.5;
    const eyeT = ([cx, cy]) =>
      `translate(${S.gx.toFixed(2)} ${S.gy.toFixed(2)}) translate(${cx} ${cy}) scale(${sx.toFixed(3)} ${sy.toFixed(3)}) translate(${-cx} ${-cy})`;
    eyeL.setAttribute('transform', eyeT(EYE.L));
    eyeR.setAttribute('transform', eyeT(EYE.R));

    // brows (one rises more while thinking)
    const bl = cur.browY - (S.state === 'thinking' ? 4 : 0);
    const br = cur.browY + (S.state === 'thinking' ? -2 : 0);
    browL.setAttribute('transform', `translate(${S.gx * 0.4} ${bl.toFixed(2)}) rotate(${(-cur.browR * 0.6).toFixed(2)} ${BROW.L[0]} ${BROW.L[1]})`);
    browR.setAttribute('transform', `translate(${S.gx * 0.4} ${br.toFixed(2)}) rotate(${cur.browR.toFixed(2)} ${BROW.R[0]} ${BROW.R[1]})`);

    // speech / lip-sync
    let targetOpen = pose.open, wide = 0.5;
    if (S.state === 'speaking' && S.src) {
      const { a, w } = readAmp(now);
      const rate = a > S.amp ? 0.6 : 0.28;          // fast attack, slower release
      S.amp = lerp(S.amp, a, rate);
      S.wide = lerp(S.wide, w, 0.25);
      targetOpen = S.amp;
      wide = S.wide;
    } else {
      S.amp = lerp(S.amp, 0, 0.3);
    }
    if (S.state === 'happy') targetOpen = pose.open + 0.08 * Math.sin(t / 140);
    S.cur.open = lerp(S.cur.open, targetOpen, S.state === 'speaking' ? 0.9 : 0.2);

    const w = cur.width + (S.state === 'speaking' ? (wide - 0.5) * 20 - S.cur.open * 8 : 0);
    drawMouth(clamp(S.cur.open, 0, 1), w, cur.smile - (S.state === 'speaking' ? S.cur.open * 4 : 0));

    // head: tilt + speech bob
    const bob = S.state === 'speaking' ? S.amp * 3.2 : 0;
    const nod = S.state === 'speaking' ? Math.sin(t / 260) * 1.2 * S.amp : 0;
    head.style.transform = `translateY(${bob.toFixed(2)}px) rotate(${(cur.tilt + nod).toFixed(2)}deg)`;

    // chest equaliser
    if (S.state === 'speaking') {
      eq.forEach((b, i) => {
        const h = 6 + 34 * S.amp * (0.45 + 0.55 * Math.abs(Math.sin(t / 120 + i * 1.3)));
        b.setAttribute('height', h.toFixed(1));
        b.setAttribute('y', (349 - h / 2).toFixed(1));
      });
    }

    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  window.Mitra = { setState, attachAnalyser, startPseudoSpeech, stopSpeech, wave, flash, get state() { return S.state; } };
})();
