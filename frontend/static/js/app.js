/* ==========================================================================
   CampusVoice kiosk controller
   standby -> language -> greeting -> listen -> think -> answer + speak + map
   ========================================================================== */
(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));

  /* ---------------- UI strings ---------------- */
  const I18N = {
    en: {
      college: 'SMVITM · Bantakal, Udupi', tagline: 'I am Mitra, your friendly campus guide. Choose your language to begin.',
      try_title: 'Try asking', helpful: 'Was this helpful?', map_title: 'Campus Map', lg_here: 'You are here', lg_acad: 'Academic',
      lg_fac: 'Facilities', lg_res: 'Residence', route_empty: 'Ask “Where is the library?” and I will light up the way.',
      destination: 'Destination', m: 'm', min: 'min walk', tap: 'Tap the microphone and ask me anything.',
      listening: 'Listening…', thinking: 'Let me think…', speaking: 'Speaking…', ready: 'Ready', nothing: "I didn't hear anything. Tap the mic and try again.",
      micerr: 'Microphone not available. Please use the cards below.', offline_stt: 'Offline mode: using on-device speech recognition.',
      vosk_missing: 'Offline speech model not installed. Please tap a card below.', answer: 'Answer', placeholder: 'Type your question…',
      idle: 'Tap anywhere to start', offline_note: 'Works without internet · ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದೆಯೂ ಕೆಲಸ ಮಾಡುತ್ತದೆ',
      online: 'Online', offline: 'Offline mode',
      q: { admissions: 'Admissions', fees: 'Fees', departments: 'Departments', hod: 'Find HOD', library: 'Library', hostel: 'Hostel', canteen: 'Canteen', placements: 'Placements' },
      ex: ['What are the fees?', 'Where is the library?', 'Who is the HOD of CSE?', 'How can I get admission?', 'Which courses do you offer?', 'Where is the canteen?'],
    },
    kn: {
      college: 'ಎಸ್‌ಎಂವಿಐಟಿಎಂ · ಬಂಟಕಲ್, ಉಡುಪಿ', tagline: 'ನಾನು ಮಿತ್ರ, ನಿಮ್ಮ ಕ್ಯಾಂಪಸ್ ಮಾರ್ಗದರ್ಶಿ. ಪ್ರಾರಂಭಿಸಲು ಭಾಷೆ ಆಯ್ಕೆಮಾಡಿ.',
      try_title: 'ಹೀಗೆ ಕೇಳಿ', helpful: 'ಇದು ಸಹಾಯಕವಾಗಿತ್ತೇ?', map_title: 'ಕ್ಯಾಂಪಸ್ ನಕ್ಷೆ', lg_here: 'ನೀವಿರುವ ಸ್ಥಳ', lg_acad: 'ಶೈಕ್ಷಣಿಕ',
      lg_fac: 'ಸೌಲಭ್ಯ', lg_res: 'ವಸತಿ', route_empty: '“ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ?” ಎಂದು ಕೇಳಿ, ನಾನು ದಾರಿ ತೋರಿಸುತ್ತೇನೆ.',
      destination: 'ಗುರಿ', m: 'ಮೀ', min: 'ನಿಮಿಷ ನಡಿಗೆ', tap: 'ಮೈಕ್ ಒತ್ತಿ ಏನು ಬೇಕಾದರೂ ಕೇಳಿ.',
      listening: 'ಕೇಳುತ್ತಿದ್ದೇನೆ…', thinking: 'ಯೋಚಿಸುತ್ತಿದ್ದೇನೆ…', speaking: 'ಹೇಳುತ್ತಿದ್ದೇನೆ…', ready: 'ಸಿದ್ಧ', nothing: 'ನನಗೆ ಏನೂ ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಮೈಕ್ ಒತ್ತಿ.',
      micerr: 'ಮೈಕ್ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗಿನ ಕಾರ್ಡ್‌ಗಳನ್ನು ಬಳಸಿ.', offline_stt: 'ಆಫ್‌ಲೈನ್ ಮೋಡ್: ಸಾಧನದೊಳಗಿನ ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ.',
      vosk_missing: 'ಆಫ್‌ಲೈನ್ ಧ್ವನಿ ಮಾದರಿ ಇಲ್ಲ. ಕೆಳಗಿನ ಕಾರ್ಡ್ ಒತ್ತಿ.', answer: 'ಉತ್ತರ', placeholder: 'ನಿಮ್ಮ ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಾಡಿ…',
      idle: 'ಪ್ರಾರಂಭಿಸಲು ಎಲ್ಲಿಯಾದರೂ ಒತ್ತಿ', offline_note: 'Works without internet · ಇಂಟರ್ನೆಟ್ ಇಲ್ಲದೆಯೂ ಕೆಲಸ ಮಾಡುತ್ತದೆ',
      online: 'ಆನ್‌ಲೈನ್', offline: 'ಆಫ್‌ಲೈನ್ ಮೋಡ್',
      q: { admissions: 'ಪ್ರವೇಶ', fees: 'ಶುಲ್ಕ', departments: 'ವಿಭಾಗಗಳು', hod: 'ಎಚ್ಒಡಿ', library: 'ಗ್ರಂಥಾಲಯ', hostel: 'ಹಾಸ್ಟೆಲ್', canteen: 'ಕ್ಯಾಂಟೀನ್', placements: 'ಉದ್ಯೋಗ' },
      ex: ['ಶುಲ್ಕ ಎಷ್ಟು?', 'ಗ್ರಂಥಾಲಯ ಎಲ್ಲಿದೆ?', 'ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಯಾರು?', 'ಪ್ರವೇಶ ಹೇಗೆ ಪಡೆಯುವುದು?', 'ಯಾವ ಕೋರ್ಸ್ ಇದೆ?', 'ಕ್ಯಾಂಟೀನ್ ಎಲ್ಲಿದೆ?'],
    },
    tu: {
      college: 'ಎಸ್‌ಎಂವಿಐಟಿಎಂ · ಬಂಟಕಲ್, ಉಡುಪಿ', tagline: 'ಯಾನ್ ಮಿತ್ರ, ನಿಕ್ಕ್ ಕ್ಯಾಂಪಸ್ ದಾರಿ ತೋಜಾವುನಾಯೆ. ಸುರು ಮಲ್ಪುಲೆ ಭಾಷೆ ಆಯ್ಕೆ ಮಲ್ಪುಲೆ.',
      try_title: 'ಈ ರೀತಿ ಕೇಣ್ಲೆ', helpful: 'ಇಂದ್ ಸಹಾಯ ಆಂಡಾ?', map_title: 'ಕ್ಯಾಂಪಸ್ ನಕ್ಷೆ', lg_here: 'ಈರ್ ಉಪ್ಪುನ ಜಾಗೆ', lg_acad: 'ಶೈಕ್ಷಣಿಕ',
      lg_fac: 'ಸೌಲಭ್ಯ', lg_res: 'ವಸತಿ', route_empty: '“ಗ್ರಂಥಾಲಯ ಓಲು ಉಂಡು?” ಪಂಡ್ ಕೇಣ್ಲೆ, ಯಾನ್ ದಾರಿ ತೋಜಾವುವೆ.',
      destination: 'ಗುರಿ', m: 'ಮೀ', min: 'ನಿಮಿಷ ನಡಿಗೆ', tap: 'ಮೈಕ್ ಒತ್ತ್ ದ್ ಎಂಚಾಂಡಲಾ ಕೇಣ್ಲೆ.',
      listening: 'ಕೇನೊಂದುಲ್ಲೆ…', thinking: 'ಯೋಚನೆ ಮಲ್ಪುವೆ…', speaking: 'ಪಣ್ಪುವೆ…', ready: 'ತಯಾರ್', nothing: 'ಎನಕ್ ಏನ್ ಕೇಣುಜ್ಜಿ. ಇನ್ನೊಂಜಿ ಸರೆ ಮೈಕ್ ಒತ್ತ್ಲೆ.',
      micerr: 'ಮೈಕ್ ಇಜ್ಜಿ. ತಿರ್ತ್‌ದ ಕಾರ್ಡ್ ಬಳಸ್‌ಲೆ.', offline_stt: 'ಆಫ್‌ಲೈನ್ ಮೋಡ್: ಸಾಧನದ ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ.',
      vosk_missing: 'ಆಫ್‌ಲೈನ್ ಧ್ವನಿ ಮಾದರಿ ಇಜ್ಜಿ. ತಿರ್ತ್‌ದ ಕಾರ್ಡ್ ಒತ್ತ್ಲೆ.', answer: 'ಉತ್ತರ', placeholder: 'ಈರೆ ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಲ್ಪುಲೆ…',
      idle: 'ಸುರು ಮಲ್ಪೆರೆ ಎಲ್ಲಿಯಾಂಡಲಾ ಒತ್ತ್ಲೆ', offline_note: 'Works without internet · ಇಂಟರ್ನೆಟ್ ಇಜ್ಜಂಡಲಾ ಕೆಲಸ ಮಲ್ಪುಂಡು',
      online: 'ಆನ್‌ಲೈನ್', offline: 'ಆಫ್‌ಲೈನ್ ಮೋಡ್',
      q: { admissions: 'ಪ್ರವೇಶ', fees: 'ಫೀಸ್', departments: 'ವಿಭಾಗೊಲು', hod: 'ಎಚ್ಒಡಿ', library: 'ಗ್ರಂಥಾಲಯ', hostel: 'ಹಾಸ್ಟೆಲ್', canteen: 'ಕ್ಯಾಂಟೀನ್', placements: 'ಉದ್ಯೋಗ' },
      ex: ['ಫೀಸ್ ಎತ್ತ್?', 'ಗ್ರಂಥಾಲಯ ಓಲು ಉಂಡು?', 'ಸಿಎಸ್ಇ ಎಚ್ಒಡಿ ಏರ್?', 'ಪ್ರವೇಶ ಎಂಚ ಆವುಂಡು?', 'ಏತ್ ವಿಭಾಗೊಲು ಉಂಡು?', 'ಕ್ಯಾಂಟೀನ್ ಓಲು ಉಂಡು?'],
    },
  };

  const ICONS = {
    admissions: '<path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c3 3 9 3 12 0v-5"/>',
    fees: '<path d="M6 3h12M6 8h12M6 13h4a4 4 0 0 0 0-8M10 13l8 8"/>',
    departments: '<path d="m12 2-10 5 10 5 10-5-10-5z"/><path d="m2 17 10 5 10-5M2 12l10 5 10-5"/>',
    hod: '<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    library: '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    hostel: '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    canteen: '<path d="M18 8h1a4 4 0 0 1 0 8h-1M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><path d="M6 1v3M10 1v3M14 1v3"/>',
    placements: '<path d="M20 7H4a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z"/><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"/>',
  };
  const QUICK = [
    { k: 'admissions', req: { intent: 'admissions' }, c: ['#7df9ff', '#3b82f6'] },
    { k: 'fees', req: { intent: 'fees' }, c: ['#ffd166', '#ff9f43'] },
    { k: 'departments', req: { intent: 'departments' }, c: ['#c4b5fd', '#8b5cf6'] },
    { k: 'hod', req: { intent: 'hod' }, c: ['#86efac', '#22c55e'] },
    { k: 'library', req: { intent: 'entity_info', entity: 'library' }, c: ['#5eead4', '#0d9488'] },
    { k: 'hostel', req: { intent: 'entity_info', entity: 'hostel' }, c: ['#fdba74', '#f97316'] },
    { k: 'canteen', req: { intent: 'entity_info', entity: 'canteen' }, c: ['#fda4af', '#f43f5e'] },
    { k: 'placements', req: { intent: 'placements' }, c: ['#93c5fd', '#6366f1'] },
  ];

  /* ---------------- state ---------------- */
  let lang = 'en', token = 0, lastReq = null, lastQid = null, busy = false, listening = false;
  let context = null;          // topic of the last answer, for follow-up questions
  let idleTimer = 0, hintTimer = 0, waveTimer = 0;
  const T = () => I18N[lang];
  const IDLE_MS = 75000;

  /* ---------------- helpers ---------------- */
  function setSt(st) {
    document.body.dataset.st = st;
    Mitra.setState(st === 'ready' ? 'idle' : st);
    const labels = { idle: T().ready, listening: T().listening, thinking: T().thinking, speaking: T().speaking, happy: T().ready };
    $('#state-text').textContent = labels[st] || T().ready;
  }
  const status = (msg) => { $('#bubble-status').textContent = msg; };
  const heard = (msg) => { $('#bubble-you').textContent = msg || ''; };

  function setLang(l) {
    lang = l;
    document.body.dataset.lang = l;
    document.documentElement.lang = l === 'en' ? 'en' : 'kn';
    $$('.lang-btn').forEach(b => b.classList.toggle('on', b.dataset.lang === l));
    $$('[data-i18n]').forEach(n => { const v = T()[n.dataset.i18n]; if (v) n.textContent = v; });
    $('#type-input').placeholder = T().placeholder;
    $('#standby-note').textContent = T().offline_note;
    buildQuick(); buildExamples();
    CampusMap.setLang(l);
    if (!busy && !listening) status(T().tap);
    try { localStorage.setItem('cv-lang', l); } catch (e) {}
  }

  function buildQuick() {
    $('#quick').innerHTML = QUICK.map(q => `
      <button class="q-card" data-k="${q.k}" style="--c1:${q.c[0]};--c2:${q.c[1]}">
        <span class="ic"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">${ICONS[q.k]}</svg></span>
        <b>${T().q[q.k]}</b></button>`).join('');
    $$('.q-card').forEach(b => b.addEventListener('click', () => {
      const q = QUICK.find(x => x.k === b.dataset.k); ask(q.req);
    }));
  }
  function buildExamples() {
    $('#examples').innerHTML = T().ex.map(t => `<li>${t}</li>`).join('');
    $$('#examples li').forEach(li => li.addEventListener('click', () => ask({ text: li.textContent })));
  }

  /* ---------------- ask the backend ---------------- */
  async function ask(req) {
    const my = ++token;
    busy = true; lastReq = req; resetIdle();
    Voice.stopSpeaking(); CampusMap.clear();
    heard(req.text || ''); setSt('thinking'); status(T().thinking);
    let ans;
    try {
      const [r] = await Promise.all([
        fetch('/api/query', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ...req, lang, context }) }),
        new Promise(res => setTimeout(res, 450)),               // let the "thinking" pose be seen
      ]);
      ans = await r.json();
    } catch (e) {
      busy = false; setSt('idle'); status('Server not reachable'); return;
    }
    if (my !== token) return;
    if (ans.lang && ans.lang !== lang && !req.intent) { /* script-switched answer: keep UI lang, but speak in answer lang */ }
    lastQid = ans.query_id;
    // remember the department across "who is the HOD?" / "and the faculty?"
    context = { intent: ans.intent, entity: ans.entity || (context && context.entity) || null };
    render(ans);
    await say(ans, my);
  }

  /* ---------------- render ---------------- */
  function chip(c) {
    const b = document.createElement('button');
    b.className = 'chip';
    b.innerHTML = (c.short ? `<small>${c.short}</small>` : '') + c.label;
    b.addEventListener('click', () => ask({ intent: c.intent, entity: c.entity }));
    return b;
  }

  function render(ans) {
    $('#answer-empty').hidden = true; $('#answer-body').hidden = false;
    $('#answer-title').textContent = ans.title;
    $('#answer-badge').textContent = (ans.confidence && ans.heard) ? `${ans.latency_ms} ms` : T().answer;
    $('#answer-text').textContent = '';
    const box = $('#answer-blocks'); box.innerHTML = '';
    (ans.blocks || []).forEach(b => {
      if (b.type === 'table') {
        const d = document.createElement('div'); d.className = 'blk-table';
        d.innerHTML = b.rows.map(r => `<div class="row"><span>${r.label}</span><b>${r.value}</b></div>`).join('') +
          (b.note ? `<div class="note">${b.note}</div>` : '');
        box.appendChild(d);
      } else if (b.type === 'kv') {
        const d = document.createElement('dl'); d.className = 'blk-kv';
        d.innerHTML = b.rows.map(r => `<dt>${r.k}</dt><dd>${r.v}</dd>`).join(''); box.appendChild(d);
      } else if (b.type === 'checklist') {
        const t = document.createElement('div'); t.className = 'blk-check-title'; t.textContent = b.title; box.appendChild(t);
        const u = document.createElement('ul'); u.className = 'blk-check';
        u.innerHTML = b.items.map(i => `<li>${i}</li>`).join(''); box.appendChild(u);
      } else if (b.type === 'list') {
        const u = document.createElement('ul'); u.className = 'blk-list';
        b.items.forEach(i => { const li = document.createElement('li'); li.textContent = i; u.appendChild(li); });
        box.appendChild(u);
      } else if (b.type === 'chips') {
        const d = document.createElement('div'); d.className = 'blk-chips';
        b.items.forEach(c => d.appendChild(chip(c))); box.appendChild(d);
      }
    });
    const sg = $('#suggestions'); sg.innerHTML = '';
    (ans.suggestions || []).forEach(c => sg.appendChild(chip(c)));
    $('#rate').hidden = true; $('#rate').classList.remove('done');
    // long answers (lists, scholarships) scroll instead of being cut off
    $('#answer').classList.toggle('long', ans.text.length > 220 || (ans.blocks || []).some(b => b.type === 'list'));
    $('#answer').scrollTop = 0;

    // map + route panel
    if (ans.map) {
      CampusMap.showRoute(ans.map);
      $('#route-empty').hidden = true; $('#route-body').hidden = false;
      const loc = CampusMap.data.locations.find(l => l.id === ans.map.target);
      $('#route-dest').textContent = loc ? (loc['name_' + ans.lang] || loc.name_en) : ans.title;
      $('#route-dist').textContent = ans.map.distance_m ? `${ans.map.distance_m} ${T().m}` : '';
      $('#route-dist').hidden = !ans.map.distance_m;
      $('#route-time').textContent = ans.map.minutes ? `${ans.map.minutes} ${T().min}` : '';
      $('#route-time').hidden = !ans.map.minutes;
      const ol = $('#route-steps'); ol.innerHTML = '';
      ans.map.steps.forEach((s, i) => { const li = document.createElement('li'); li.textContent = s; li.style.animationDelay = (i * 0.25 + 0.3) + 's'; ol.appendChild(li); });
    }
  }

  async function say(ans, my) {
    setSt('speaking'); status(T().speaking);
    const txt = ans.text, el = $('#answer-text');
    const progress = (p) => {
      if (my !== token) return;
      const n = Math.ceil(txt.length * p);
      el.innerHTML = '';
      el.append(txt.slice(0, n));
      if (p < 1) { const c = document.createElement('span'); c.className = 'caret'; el.appendChild(c); }
    };
    progress(0);
    // show the full text; speak the shorter "speech" version
    await Voice.speak(ans.speech || txt, ans.lang, progress);
    if (my !== token) return;
    progress(1);
    busy = false;
    $('#rate').hidden = false;
    status(T().tap);
    if (ans.mood === 'happy') { setSt('happy'); Mitra.setState('happy'); setTimeout(() => { if (my === token) setSt('idle'); }, 2300); }
    else setSt('idle');
  }

  /* ---------------- microphone ---------------- */

async function toggleMic() {
    resetIdle();

    // Second click: stop recording and process question
    if (listening) {
        Voice.cancelListen();
        return;
    }

    if (busy) return;

    listening = true;
    busy = true;
    token++;

    Voice.stopSpeaking();
    CampusMap.clear();

    $('#mic').classList.add('live');
    setSt('listening');
    status(T().listening);
    heard('');

    let text = '';

    try {
        text = await Voice.listen(lang, {
            onInterim: (t) => heard(t),

            onLevel: (v) => $$('#meter i').forEach((b, i) => {
                b.style.height =
                    (0.4 + Math.max(0.05,
                    v * (0.6 + 0.5 * Math.sin(
                    i * 1.3 + performance.now() / 90))) * 2.2) + 'rem';

                b.style.opacity = 0.45 + v;
            }),

            onFallback: () => status(T().offline_stt),
        });

    } catch (e) {
        listening = false;
        busy = false;

        $('#mic').classList.remove('live');
        resetMeter();
        setSt('idle');

        status(e && e.error === 'vosk-unavailable'
            ? T().vosk_missing : T().micerr);

        return;
    }

    listening = false;
    busy = false;

    $('#mic').classList.remove('live');
    resetMeter();

    if (!text.trim()) {
        setSt('idle');
        heard('');
        status(T().nothing);
        return;
    }

    ask({ text: text.trim() });
}

  function resetMeter() { $$('#meter i').forEach(b => { b.style.height = ''; b.style.opacity = ''; }); }

  /* ---------------- standby <-> active ---------------- */
  function goStandby() {
    token++; Voice.stopSpeaking(); Voice.cancelListen(); CampusMap.clear();
    listening = false; busy = false; $('#mic').classList.remove('live');
    context = null;              // next visitor starts fresh
    document.body.classList.add('standby'); setSt('idle');
    $('#answer-body').hidden = true; $('#answer-empty').hidden = false;
    $('#route-body').hidden = true; $('#route-empty').hidden = false; heard('');
    clearTimeout(idleTimer); scheduleAttract();
  }
  function startKiosk(l) {
    setLang(l);
    document.body.classList.remove('standby');
    clearInterval(hintTimer); clearTimeout(waveTimer); $('#idle-hint').hidden = true;
    Mitra.wave(2400);
    resetIdle();
    ask({ intent: 'greeting' });
  }
  function resetIdle() {
    clearTimeout(idleTimer);
    if (!document.body.classList.contains('standby')) idleTimer = setTimeout(goStandby, IDLE_MS);
  }
  function scheduleAttract() {
    clearInterval(hintTimer); clearTimeout(waveTimer);
    const order = ['en', 'kn', 'tu']; let i = 0;
    const show = () => {
      if (!document.body.classList.contains('standby')) return;
      const h = $('#idle-hint'); h.hidden = false; h.textContent = I18N[order[i++ % 3]].idle;
      Mitra.wave(2400);
    };
    waveTimer = setTimeout(show, 4000);
    hintTimer = setInterval(show, 9000);
  }

  /* ---------------- status / clock ---------------- */
  function tick() {
    const d = new Date();
    $('#clock-time').textContent = d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    $('#clock-date').textContent = d.toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'short' });
  }
  async function pollStatus() {
    let online = navigator.onLine;
    try { const s = await (await fetch('/api/status')).json(); online = online && s.internet; } catch (e) { online = false; }
    $('#net').classList.toggle('off', !online);
    $('#net-text').textContent = online ? T().online : T().offline;
  }

  /* ---------------- wire up ---------------- */
  function init() {
    try { const s = localStorage.getItem('cv-lang'); if (s && I18N[s]) lang = s; } catch (e) {}
    $$('.lang-btn').forEach(b => b.addEventListener('click', () => {
      resetIdle(); setLang(b.dataset.lang);
      if (!document.body.classList.contains('standby') && lastReq && !listening) ask(lastReq);
    }));
    $$('.lang-card').forEach(b => b.addEventListener('click', () => startKiosk(b.dataset.start)));
    $('#mic').addEventListener('click', toggleMic);
    $('#kbd-toggle').addEventListener('click', () => { const f = $('#type-form'); f.hidden = !f.hidden; if (!f.hidden) $('#type-input').focus(); });
    $('#type-form').addEventListener('submit', (e) => { e.preventDefault(); const v = $('#type-input').value.trim(); if (v) { $('#type-input').value = ''; ask({ text: v }); } });
    $('#rate').addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      fetch('/api/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rating: +b.dataset.r, query_id: lastQid }) });
      $('#rate').classList.add('done');
    });
    document.addEventListener('pointerdown', resetIdle);
    document.addEventListener('keydown', (e) => {
      if (e.target.tagName === 'INPUT') return;
      if (e.code === 'Space' && !document.body.classList.contains('standby')) { e.preventDefault(); toggleMic(); }
      if (e.code === 'Escape') goStandby();
    });
    CampusMap.init($('#map'), (id) => ask({ intent: 'location', entity: id }));
    tick(); setInterval(tick, 15000); pollStatus(); setInterval(pollStatus, 15000);
    window.addEventListener('online', pollStatus); window.addEventListener('offline', pollStatus);
    setLang(lang); setSt('idle'); scheduleAttract();
    if (/[?&]start=(en|kn|tu)/.test(location.search)) startKiosk(location.search.match(/start=(en|kn|tu)/)[1]);  // dev shortcut
  }
  init();
  window.CV = { ask, setLang, goStandby };
})();
