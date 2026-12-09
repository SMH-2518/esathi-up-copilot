// Run with node --test tests/voice-guide.test.js. No microphone or network needed.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const source = fs.readFileSync(path.join(__dirname, "../frontend/voice-guide.js"), "utf8");

function fixture(languages, supported = true, serverVoice = null) {
  const events = [], queue = [];
  let timer = null;
  const create = vm.runInNewContext(source + "\ncreateGuidePlayer", {
    setTimeout(fn) { timer = fn; return fn; },
    clearTimeout(fn) { if (fn === timer) timer = null; }
  });
  class Utterance { constructor(text) { this.text = text; } }
  const engine = {
    getVoices: () => languages.map(lang => ({lang})),
    speak: utterance => queue.push(utterance),
    resume() { this.paused = false; },
    cancel() { queue.at(-1)?.onerror(); }
  };
  const player = create(supported ? engine : null, Utterance, (...args) => events.push(args), serverVoice);
  return {player, engine, events, queue, timeout: () => timer?.()};
}

test("prefers regional voices and falls back to Hindi for Awadhi and Bhojpuri", () => {
  const {player, queue} = fixture(["en-US", "en-IN", "hi_IN", "ur-PK", "bho-IN"]);
  for (const [lang, expected] of Object.entries({en:"en-IN", hi:"hi_IN", ur:"ur-PK", bho:"bho-IN", awa:"hi_IN"})) {
    player.play("test", lang);
    assert.equal(queue.at(-1).voice.lang, expected);
  }
  const {player: fallback, queue: local} = fixture(["hi-IN"]);
  fallback.play("नमस्ते", "bho");
  assert.equal(local[0].lang, "hi-IN");
});

test("replay replaces a prompt, and late events after stop cannot restart speech", () => {
  const {player, engine, events, queue, timeout} = fixture(["en-US"]);
  engine.paused = true;
  player.play("a long prompt ".repeat(35), "en");
  assert.equal(engine.paused, false);
  queue[0].onstart();
  player.play("replay", "en");
  queue[1].onstart();
  queue[0].onend();
  queue[0].onerror();
  assert.deepEqual(events.at(-1), ["speaking"]);
  player.stop();
  queue[1].onstart();
  queue[1].onend();
  timeout();
  assert.equal(queue.length, 2);
  assert.deepEqual(events.at(-1), ["idle"]);
  assert.ok(!events.some(([phase]) => phase === "unavailable"));
});

test("long instructions are read in order without clipping or overlap", () => {
  const {player, events, queue, timeout} = fixture([]);
  const prompt = "Enter your Family ID, then select Send OTP. ".repeat(13).trim();
  player.play(prompt, "en");
  assert.equal(queue.length, 1);
  for (const part of queue) {
    assert.equal(part.lang, "en-IN");
    assert.ok(part.text.length <= 180);
    part.onstart();
    timeout();
    assert.deepEqual(events.at(-1), ["speaking"]);
    part.onend();
  }
  assert.equal(queue.map(u => u.text).join(" "), prompt);
  assert.deepEqual(events.at(-1), ["idle"]);
});

test("missing speech engine or incompatible language gives a readable fallback", () => {
  for (const f of [fixture([], false), fixture(["en-US"])]) {
    f.player.play("नमस्ते", "hi");
    assert.equal(f.queue.length, 0);
    assert.deepEqual(f.events.at(-1), ["unavailable", "नमस्ते"]);
  }
});

test("blocked playback, delayed starts and engine errors recover on replay", () => {
  for (const failure of ["timeout", "error", "throw"]) {
    const {engine, player, queue, events, timeout} = fixture(["en-IN"]);
    const original = engine.speak;
    if (failure === "throw") engine.speak = () => { throw Error("blocked"); };
    player.play("guide", "en");
    if (failure === "timeout") timeout();
    if (failure === "error") queue[0].onerror();
    queue[0]?.onstart();
    assert.deepEqual(events.at(-1), ["unavailable", "guide"]);
    engine.speak = original;
    player.play("guide", "en");
    queue.at(-1).onstart();
    assert.deepEqual(events.at(-1), ["speaking"]);
  }
});

test("fallback readout respects language, cancellation and stale callbacks", () => {
  const jobs=[];
  const {player,events}=fixture(["en-US"],true,(part,lang,start,end,fail)=>{
    const job={part,lang,start,end,fail};
    jobs.push(job);
    return ()=>{job.cancelled=true;};
  });
  player.play("पहला वाक्य", "bho");
  assert.equal(jobs[0].lang,"bho");
  player.play("اگلا قدم", "ur");
  assert.ok(jobs[0].cancelled);
  jobs[0].start(); jobs[0].end();
  assert.equal(events.at(-1)[0],"loading");
  jobs[1].start();
  assert.equal(events.at(-1)[0],"speaking");
  player.stop();
  jobs[1].fail();
  assert.equal(events.at(-1)[0],"idle");
  assert.ok(jobs[1].cancelled);
});

test("native playback errors hand off exactly once, with text if both engines fail",()=>{
  const jobs=[];
  const {player,queue,events}=fixture(["hi-IN"],true,(text,code,start,end,fail)=>{
    jobs.push({text,code,fail}); return ()=>{};
  });
  player.play("अपनी भाषा चुनें।","hi");
  queue[0].onerror(); queue[0].onend();
  assert.equal(jobs.length,1);
  jobs[0].fail();
  assert.equal(events.at(-1)[0],"unavailable");
});

test("spoken amounts, sentence boundaries and speed work on both voice paths", () => {
  const {spokenGuideText,guideChunks}=vm.runInNewContext(source+"\n({spokenGuideText,guideChunks})");
  for (const lang of ["en","hi","bho","awa","ur"]) {
    const text=spokenGuideText("OTP · DBT <=₹46,080",lang);
    assert.match(text,/46080/);
    assert.doesNotMatch(text,/₹|<=|\bDBT\b/);
  }
  const text="अगला कदम। ".repeat(21).trim();
  const chunks=guideChunks(text);
  assert.equal(chunks.join(" "),text);
  assert.ok(chunks.every(p=>p.length<=180 && p.endsWith("।")));
  const native=fixture(["en-IN"]);
  native.player.play("sample","en",0.8);
  assert.ok(native.queue[0].rate < 0.9);
  let speed;
  const backup=fixture([],false,(...args)=>{speed=args[5];});
  backup.player.play("sample","ur",1.15);
  assert.equal(speed,1.15);
});
