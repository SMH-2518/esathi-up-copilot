// Small adapter for browser speech. Only one prompt may own the speaker at a time.
function createGuidePlayer(engine, Utterance, notify) {
  const languages = {
    en: ["en-IN", "en"], hi: ["hi-IN", "hi"], ur: ["ur-IN", "ur"],
    bho: ["bho-IN", "bho", "hi-IN", "hi"], awa: ["awa-IN", "awa", "hi-IN", "hi"]
  };
  let active = null, startTimer;
  function stop() {
    const speaking = active !== null;
    active = null;
    clearTimeout(startTimer);
    if (speaking) {
      try { engine.cancel(); } catch { /* engine was disconnected */ }
    }
    notify("idle");
  }
  function play(text, language) {
    stop();
    if (!text) return;
    if (!engine || !Utterance) { notify("unavailable", text); return; }
    const locales = languages[language] || languages.en;
    const chunks = text.trim().match(/.{1,180}(?:\s+|$)|.{1,180}/gu) || [];
    function next() {
      if (!chunks.length) { active = null; notify("idle"); return; }
      try {
        const utterance = new Utterance(chunks.shift().trim());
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
        if (voices.length && !utterance.voice) { active = null; notify("unavailable", text); return; }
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
          clearTimeout(startTimer);
          active = null;
          notify("unavailable", text);
        };
        startTimer = setTimeout(() => {
          if (active !== utterance) return;
          stop();
          notify("unavailable", text);
        }, 5000);
        if (engine.paused) engine.resume();
        engine.speak(utterance);
      } catch {
        stop();
        notify("unavailable", text);
      }
    }
    next();
  }
  return {play, stop};
}
