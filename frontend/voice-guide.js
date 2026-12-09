// Small adapter for browser speech. Only one prompt may own the speaker at a time.
// Decode speech from our own server only if the browser cannot speak the language.
// Reuse the audio context unlocked by a tap. Never cache prompt text or recordings.
function createServerVoice() {
  let context;
  return function speak(text, lang, started, ended, failed) {
    const controller = new AbortController();
    let source;
    const deadline = setTimeout(() => { controller.abort(); failed(); }, 12000);
    async function load() {
      const Audio = window.AudioContext || window.webkitAudioContext;
      context ??= new Audio();
      if (context.state !== "running") await context.resume();
      if (controller.signal.aborted) return;
      const response = await fetch("/api/copilot/guide-audio", {
        method:"POST", headers:{"Content-Type":"application/json"}, cache:"no-store",
        credentials:"omit", body:JSON.stringify({text,lang}), signal:controller.signal
      });
      if (!response.ok) throw new Error("Guide unavailable");
      const buffer = await context.decodeAudioData(await response.arrayBuffer());
      if (controller.signal.aborted) return;
      source = context.createBufferSource();
      source.buffer = buffer;
      source.connect(context.destination);
      source.onended = () => { source.disconnect(); if (!controller.signal.aborted) ended(); };
      source.start();
      clearTimeout(deadline);
      started();
    }
    load().catch(() => {
      clearTimeout(deadline);
      if (!controller.signal.aborted) failed();
    });
    return () => {
      controller.abort();
      clearTimeout(deadline);
      if (source) { source.onended=null; source.stop(); source.disconnect(); }
    };
  };
}

function createGuidePlayer(engine, Utterance, notify, serverVoice = null) {
  const languages = {
    en: ["en-IN", "en"], hi: ["hi-IN", "hi"], ur: ["ur-IN", "ur"],
    bho: ["bho-IN", "bho", "hi-IN", "hi"], awa: ["awa-IN", "awa", "hi-IN", "hi"]
  };
  let active = null, startTimer;
  function stop() {
    const previous = active;
    active = null;
    clearTimeout(startTimer);
    if (previous?.cancel) previous.cancel();
    else if (previous) {
      try { engine.cancel(); } catch { /* engine was disconnected */ }
    }
    notify("idle");
  }
  function play(text, language) {
    stop();
    if (!text) return;
    const locales = languages[language] || languages.en;
    const chunks = text.trim().match(/.{1,180}(?:\s+|$)|.{1,180}/gu) || [];
    let useServer = !engine || !Utterance;
    function fallback(part) {
      clearTimeout(startTimer);
      active = null;
      if (!serverVoice) { notify("unavailable", text); return; }
      useServer = true;
      const token = {};
      active = token;
      notify("loading");
      const fail = () => {
        if (active === token) { active=null; notify("unavailable", text); }
      };
      try {
        token.cancel = serverVoice(part, language,
          () => { if (active === token) notify("speaking"); },
          () => { if (active === token) next(); }, fail);
      } catch { fail(); }
    }
    function next() {
      if (!chunks.length) { active = null; notify("idle"); return; }
      const part=chunks.shift().trim();
      if (useServer) { fallback(part); return; }
      try {
        const utterance = new Utterance(part);
        active = utterance;
        const voices = engine.getVoices();
        for (const locale of locales) {
          const matches = voices.filter(voice => {
            const tag = voice.lang.replaceAll("_", "-").toLowerCase();
            return tag === locale.toLowerCase() || tag.startsWith(locale.toLowerCase() + "-");
          });
          const voice = matches.find(item => item.localService) || matches[0];
          if (voice) { utterance.voice = voice; break; }
        }
        // With an initially empty list, allow the browser to resolve its voices asynchronously.
        if (voices.length && !utterance.voice) { fallback(part); return; }
        utterance.lang = utterance.voice?.lang || (["bho","awa"].includes(language) ? "hi-IN" : locales[0]);
        utterance.rate = 0.96;
        utterance.onstart = () => {
          if (active !== utterance) return;
          clearTimeout(startTimer);
          notify("speaking");
        };
        utterance.onend = () => {
          if (active !== utterance) return;
          clearTimeout(startTimer);
          next();
        };
        utterance.onerror = () => {
          if (active !== utterance) return;
          fallback(part);
        };
        startTimer = setTimeout(() => {
          if (active !== utterance) return;
          stop();
          fallback(part);
        }, 5000);
        if (engine.paused) engine.resume();
        engine.speak(utterance);
      } catch {
        stop();
        fallback(part);
      }
    }
    next();
  }
  return {play, stop};
}
