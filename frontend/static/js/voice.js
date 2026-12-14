/* ==========================================================================
   Voice layer
   --------------------------------------------------------------------------
   OUTPUT  speak(text, lang)
             1. POST /api/tts  -> Sarvam AI / Edge neural / gTTS / pre-generated
                cache (server decides).  The audio is routed through a Web Audio
                AnalyserNode so Mitra's mouth follows the real voice.
             2. If the server answers 503 (no engine / no internet) -> the
                browser's own speech-synthesis voice, or silent subtitles with
                Mitra "talking" so the kiosk never looks broken.
   INPUT   listen(lang)
             1. Browser Web Speech API (en-IN / kn-IN; Tulu uses kn-IN)
             2. If unavailable or offline -> record 16 kHz WAV and POST to
                /api/stt (Vosk / Kaldi, fully offline)
   ========================================================================== */
(function () {
  'use strict';
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const SR_LANG = { en: 'en-IN', kn: 'kn-IN', tu: 'kn-IN' };
  const TTS_LANG = { en: 'en-IN', kn: 'kn-IN', tu: 'kn-IN' };

  let ctx = null, current = null, speakToken = 0;
  const audioCtx = () => (ctx || (ctx = new (window.AudioContext || window.webkitAudioContext)()));

  /* ------------------------------ OUTPUT ------------------------------ */
  function stopSpeaking() {
    speakToken++;
    if (current) { try { current.pause(); } catch (e) {} current = null; }
    if ('speechSynthesis' in window) speechSynthesis.cancel();
    window.Mitra && Mitra.stopSpeech();
  }

  async function fetchAudio(text, lang) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 9000);
    try {
      const r = await fetch('/api/tts', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, lang }), signal: ctl.signal,
      });
      if (!r.ok) return null;
      return { blob: await r.blob(), engine: r.headers.get('X-TTS-Engine') || 'server' };
    } catch (e) { return null; } finally { clearTimeout(timer); }
  }

  function pseudoSpeak(text, token, onProgress) {
    return new Promise((resolve) => {
      const dur = Math.max(1800, text.length * 62);
      const t0 = performance.now();
      Mitra.startPseudoSpeech();
      const tick = () => {
        if (token !== speakToken) return resolve('cancelled');
        const p = (performance.now() - t0) / dur;
        onProgress && onProgress(Math.min(1, p));
        if (p >= 1) return resolve('silent');
        requestAnimationFrame(tick);
      };
      tick();
    });
  }

  function browserSpeak(text, lang, token, onProgress) {
    return new Promise((resolve) => {
      const voices = speechSynthesis.getVoices();
      const want = TTS_LANG[lang].toLowerCase();
      const voice = voices.find(v => v.lang.toLowerCase() === want) ||
                    voices.find(v => v.lang.toLowerCase().startsWith(want.slice(0, 2)));
      if (!voice) return resolve(null);               // no usable voice (common for Kannada)
      const u = new SpeechSynthesisUtterance(text);
      u.voice = voice; u.lang = voice.lang; u.rate = 0.95; u.pitch = 1.05;
      const t0 = performance.now(), est = Math.max(1800, text.length * 65);
      Mitra.startPseudoSpeech();
      u.onboundary = () => onProgress && onProgress(Math.min(1, (performance.now() - t0) / est));
      u.onend = () => resolve('browser');
      u.onerror = () => resolve(null);
      speechSynthesis.speak(u);
    });
  }

  /** Speak `text`; resolves with the engine used. onProgress(0..1) drives the subtitles. */
  async function speak(text, lang, onProgress) {
    stopSpeaking();
    const token = speakToken;
    let engine = null;

    const got = await fetchAudio(text, lang);
    if (token !== speakToken) return 'cancelled';
    if (got) {
      try {
        const url = URL.createObjectURL(got.blob);
        const audio = new Audio(url);
        current = audio;
        const ac = audioCtx();
        if (ac.state === 'suspended') await ac.resume();
        const src = ac.createMediaElementSource(audio);
        const an = ac.createAnalyser();
        an.fftSize = 1024; an.smoothingTimeConstant = 0.35;
        src.connect(an); an.connect(ac.destination);
        await new Promise((resolve, reject) => {
          audio.onloadedmetadata = () => { };
          audio.ontimeupdate = () => {
            if (audio.duration) onProgress && onProgress(Math.min(1, audio.currentTime / audio.duration));
          };
          audio.onended = resolve;
          audio.onerror = () => reject(new Error('audio error'));
          audio.play().then(() => { if (token === speakToken) Mitra.attachAnalyser(an); }).catch(reject);
        });
        URL.revokeObjectURL(url);
        engine = got.engine;
      } catch (e) {
        if (token !== speakToken) return 'cancelled';
        engine = null;                      // autoplay blocked / decode failed -> fall through
      }
    }
    if (!engine && token === speakToken) {
      engine = await browserSpeak(text, lang, token, onProgress);
      if (!engine && token === speakToken) engine = await pseudoSpeak(text, token, onProgress);
    }
    if (token === speakToken) { onProgress && onProgress(1); current = null; Mitra.stopSpeech(); }
    return engine || 'cancelled';
  }

  /* ------------------------------ INPUT ------------------------------- */
  let stream = null, meterRaf = 0;
  let activeStop = null;

  async function openMic() {
    if (stream && stream.active) return stream;
    stream = await navigator.mediaDevices.getUserMedia({
    audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true
    }
});
    return stream;
  }
  function closeMic() {
    cancelAnimationFrame(meterRaf);
    if (stream) { stream.getTracks().forEach(t => t.stop()); stream = null; }
  }

  function startMeter(onLevel) {
    if (!stream || !onLevel) return;
    const ac = audioCtx();
    const an = ac.createAnalyser(); an.fftSize = 512;
    ac.createMediaStreamSource(stream).connect(an);
    const buf = new Uint8Array(an.fftSize);
    const loop = () => {
      an.getByteTimeDomainData(buf);
      let s = 0; for (const v of buf) { const x = (v - 128) / 128; s += x * x; }
      onLevel(Math.min(1, Math.sqrt(s / buf.length) * 6));
      meterRaf = requestAnimationFrame(loop);
    };
    loop();
  }


function webSpeech(lang, cb) {
    return new Promise((resolve, reject) => {
        const rec = new SR();

        rec.lang = SR_LANG[lang];
        rec.interimResults = true;
        rec.continuous = true;
        rec.maxAlternatives = 1;

        let finalText = '';
        let done = false;

        const finish = () => {
            if (done) return;
            done = true;
            activeStop = null;

            try { rec.stop(); } catch (e) {}

            resolve(finalText.trim());
        };

        activeStop = finish;

        rec.onresult = (ev) => {
            let interim = '';

            for (let i = ev.resultIndex; i < ev.results.length; i++) {
                const t = ev.results[i][0].transcript;

                if (ev.results[i].isFinal) {
                    finalText += t + ' ';
                } else {
                    interim += t;
                }
            }

            cb.onInterim &&
                cb.onInterim((finalText + interim).trim());
        };

        rec.onerror = (e) => {
            if (done) return;

            if (e.error === 'no-speech' || e.error === 'aborted') {
                finish();
                return;
            }

            done = true;
            activeStop = null;
            reject({ error: e.error });
        };

        rec.onend = () => {
            if (!done) {
                // Unexpected browser stop
                done = true;
                activeStop = null;
                resolve(finalText.trim());
            }
        };

        try {
            rec.start();
        } catch (e) {
            done = true;
            activeStop = null;
            reject({ error: 'start-failed' });
        }
    });
}


  /* --- offline path: record 16 kHz mono WAV, endpoint on silence, send to Vosk --- */
  function encodeWav(float32, rate) {
    const buf = new ArrayBuffer(44 + float32.length * 2), v = new DataView(buf);
    const w = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
    w(0, 'RIFF'); v.setUint32(4, 36 + float32.length * 2, true); w(8, 'WAVE'); w(12, 'fmt ');
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    w(36, 'data'); v.setUint32(40, float32.length * 2, true);
    for (let i = 0; i < float32.length; i++) {
      const s = Math.max(-1, Math.min(1, float32[i])); v.setInt16(44 + i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }
    return buf;
  }
  function downsample(data, from, to) {
    if (from === to) return data;
    const ratio = from / to, out = new Float32Array(Math.floor(data.length / ratio));
    for (let i = 0; i < out.length; i++) {
      const a = Math.floor(i * ratio), b = Math.min(data.length, Math.floor((i + 1) * ratio));
      let s = 0; for (let j = a; j < b; j++) s += data[j];
      out[i] = s / Math.max(1, b - a);
    }
    return out;
  }

  

function recordForVosk(lang, cb) {
    return new Promise(async (resolve, reject) => {
        const ac = audioCtx();

        try {
            if (ac.state === 'suspended') await ac.resume();

            const src = ac.createMediaStreamSource(stream);
            const proc = ac.createScriptProcessor(4096, 1, 1);
            const chunks = [];
            let finished = false;

            const finish = async () => {
                if (finished) return;
                finished = true;
                activeStop = null;

                proc.disconnect();
                src.disconnect();

                if (!chunks.length) {
                    return reject({ error: 'no-audio-captured' });
                }

                const all = new Float32Array(
                    chunks.reduce((n, c) => n + c.length, 0)
                );

                let offset = 0;
                chunks.forEach(c => {
                    all.set(c, offset);
                    offset += c.length;
                });

                const wav = encodeWav(
                    downsample(all, ac.sampleRate, 16000),
                    16000
                );

                try {
                    const response = await fetch(
                        '/api/stt?lang=' + lang,
                        { method: 'POST', body: wav }
                    );

                    const result = await response.json();

                    if (!response.ok) return reject(result);

                    resolve(result.text || '');
                } catch (error) {
                    reject(error);
                }
            };

            activeStop = finish;

            proc.onaudioprocess = (event) => {
                if (finished) return;

                chunks.push(
                    new Float32Array(event.inputBuffer.getChannelData(0))
                );

                if (cb.onInterim) cb.onInterim('Recording...');
            };

            src.connect(proc);
            proc.connect(ac.destination);

        } catch (error) {
            activeStop = null;
            reject(error);
        }
    });
}



  /** Listen once. Resolves with the transcript ('' if nothing was heard). */
  async function listen(lang, cb = {}) {
    console.log("LISTEN FUNCTION STARTED");
    stopSpeaking();
    try { await openMic(); startMeter(cb.onLevel); } catch (e) { /* no meter, Web Speech may still work */ }
    const forceVosk = /[?&]stt=vosk/.test(location.search);
    try {
      if (SR && navigator.onLine && !forceVosk) {
        try { return await webSpeech(lang, cb); }
        catch (e) {
          if (!['network', 'service-not-allowed', 'language-not-supported', 'start-failed'].includes(e.error)) throw e;
          cb.onFallback && cb.onFallback('offline');
        }
      } else if (cb.onFallback) cb.onFallback('offline');
      if (!stream) throw { error: 'not-allowed' };
      console.log("Starting Vosk recording...");
      return await recordForVosk(lang, cb);
    } finally { closeMic(); }
  }

 function cancelListen() {
    if (activeStop) activeStop();
}

  window.Voice = { speak, stopSpeaking, listen, cancelListen, hasWebSpeech: !!SR };
  if ('speechSynthesis' in window) speechSynthesis.getVoices();
})();
