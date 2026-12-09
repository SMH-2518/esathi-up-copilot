// Speech is rendered separately from the visible wording. Break at sentence or
// word boundaries, including danda and Urdu punctuation. Never lose a number.
function guideChunks(text) {
  const chunks = [];
  let part = "";
  for (const word of text.trim().split(/\s+/u)) {
    if (part && (part.length + word.length + 1 > 180 ||
        (part.length >= 72 && /[.?!।؟۔]$/u.test(part)))) {
      chunks.push(part);
      part = "";
    }
    if (word.length > 180) {
      for (const point of word) {
        if (part.length + point.length > 180) { chunks.push(part); part = ""; }
        part += point;
      }
    } else part += (part ? " " : "") + word;
  }
  if (part) chunks.push(part);
  return chunks;
}

function spokenGuideText(text, lang) {
  const speech = {
    en:["rupees","O T P","direct bank transfer","or less","or more","and"],
    hi:["रुपये","ओ टी पी","सीधे बैंक में भुगतान","या कम","या अधिक","और"],
    bho:["रुपया","ओ टी पी","सीधा बैंक में भुगतान","भा कम","भा जादे","आ"],
    awa:["रुपया","ओ टी पी","सीधे बैंक मा भुगतान","या कम","या जियादा","अउर"],
    ur:["روپے","او ٹی پی","بینک میں براہ راست ادائیگی","یا کم","یا زیادہ","اور"]
  };
  const [currency,otp,dbt,below,above,and] = speech[lang] || speech.en;
  return text.replace(/https?:\/\/\S+/gu," ").replace(/\bOTP\b/gi,otp).replace(/\bDBT\b/gi,dbt)
    .replace(/(<=|>=|≤|≥)?\s*₹\s*([\p{N},،]+(?:\.\p{N}+)?)/gu,
      (_,sign,n)=>" "+n.replace(/[,،]/g,"")+" "+currency+(sign ? " "+(["<=","≤"].includes(sign)?below:above) : "")+" ")
    .replace(/\s*&\s*/g," "+and+" ").replace(/[•·]| -> /g,". ").replace(/\s+/gu," ").trim();
}

// Small adapter for browser speech. Only one prompt may own the speaker at a time.
// Decode speech from our own server only if the browser cannot speak the language.
// Reuse the audio context unlocked by a tap. Never cache prompt text or recordings.
function createServerVoice() {
  let context;
  return function speak(text, lang, started, ended, failed, rate = 1) {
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
      source.playbackRate.value = rate;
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

function createGuidePlayer(engine, Utterance, notify, serverVoice = null, onChunk = () => {}) {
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
  function play(text, language, speed = 1) {
    stop();
    if (!text) return;
    const locales = languages[language] || languages.en;
    const chunks = guideChunks(text);
    const total = chunks.length;
    const pace = Math.max(0.75, Math.min(1.25, Number(speed) || 1));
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
          () => { if (active === token) next(); }, fail, pace);
      } catch { fail(); }
    }
    function next() {
      if (!chunks.length) { active = null; notify("idle"); return; }
      const part=chunks.shift().trim();
      onChunk(part, total - chunks.length, total);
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
          const quality = item => (item.localService ? 4 : 0) +
            (/neural|natural|premium|enhanced/i.test(item.name || "") ? 2 : 0) + (item.default ? 1 : 0);
          const voice = matches.sort((a,b)=>quality(b)-quality(a))[0];
          if (voice) { utterance.voice = voice; break; }
        }
        // With an initially empty list, allow the browser to resolve its voices asynchronously.
        if (voices.length && !utterance.voice) { fallback(part); return; }
        utterance.lang = utterance.voice?.lang || (["bho","awa"].includes(language) ? "hi-IN" : locales[0]);
        utterance.rate = 0.96 * pace;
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
