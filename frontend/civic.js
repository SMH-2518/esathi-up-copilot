/* Guided citizen workspace. All eligibility and document decisions come from the API. */
(() => {
  const $ = id => document.getElementById(id);
  const t = key => CIVIC_COPY[key]?.[CIVIC_LANGUAGES.indexOf(state.targetLang)] || UI_STRINGS[state.targetLang]?.[key] || CIVIC_COPY[key]?.[0] || key;
  const fresh = () => ({fid:"", family:null, member:null, preview:null, option:null,
    uploading:false, files:{}, replacedSlots:new Set(), result:null, links:null, turns:[], progress:0, action:"none", page:0, verified:false, workspace:false, dossier:null, selectedId:"", connectedId:"", manual:false});
  const preparedUploads=new WeakSet();
  let flow = fresh(), mode = "citizen", controller = new AbortController(), pending = false, recognition;
  let gateway = null, typing = false, challenge = null;
  const local = (...values) => values[CIVIC_LANGUAGES.indexOf(state.targetLang)] || values[0];
  const gatewayLabel = () => local("Open Secure Consent Gateway (OTP / DigiLocker)","सुरक्षित सहमति विंडो खोलें (ओटीपी / डिजिलॉकर)","सुरक्षित सहमति विंडो खोलीं","सुरक्षित सहमति विंडो खोलौ","محفوظ رضامندی ونڈو کھولیں");
  const checking = () => local("eSathi is checking…","ई-साथी जाँच कर रहा है…","ई-साथी जाँच करत बा…","ई-साथी जाँच करत अहै…","ای ساتھی جانچ کر رہا ہے…");

  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function button(label, click, cls = "civic-secondary") {
    const node = el("button", label, cls);
    node.type = "button";
    node.addEventListener("click", click);
    return node;
  }
  let statusText = null;
  function message(text = "", error = false) {
    statusText = typeof text === "function" ? text : null;
    if (statusText) text = statusText();
    const status=$(flow.workspace ? "civicStatus" : "gateStatus");
    status.textContent=text; status.classList.toggle("error",error);
    if (error) speakGuidedPrompt(text);
  }
  function citizenGuidePrompt() {
    if (flow.workspace) {
      if (flow.result) return outcomeSpeech();
      if (flow.uploading) return nextStepGuide();
      if (flow.member && flow.preview && !eligible().length) return t("noSchemeAction");
      const last = flow.turns.at(-1);
      if (last?.welcome) return nextStepGuide();
      if (!last || last.role === "user") return t("chooseMember");
      const view = turnView(last);
      if (view.original) return t("originalReply");
      return view.prompt || view.reply || [view.opening,...view.bullets].join(". ");
    }
    if (!flow.verified) return t(challenge ? "guideOtp" : "pickSample");
    if (flow.connectedId && flow.connectedId === flow.selectedId) return t("connectionOn") + ". " + t("guideContinue");
    if (flow.manual) return t("manual") + ". " + t("guideContinue");
    return t("guideVerified");
  }
  function card(title, description, prose = false) {
    const section = el("section", null, "bot-card");
    const head = el("div", null, "bot-heading");
    const h = el(prose ? "p" : "h3", title, prose ? "conversation-answer" : "");
    h.tabIndex = -1;
    const read = button("", () => speakGuidedPrompt(section.innerText, true), "icon-button read-card");
    read.append($("voiceGuideToggleBtn").querySelector("svg").cloneNode(true));
    read.title = t("read");
    read.setAttribute("aria-label", prose ? t("read") : t("read") + " · " + title);
    head.append(h, read);
    section.append(head);
    if (description) section.append(el("p", description));
    return section;
  }
  const eligible = () => [...(flow.preview?.track_a_fast_track || []), ...(flow.preview?.track_b_needs_upload || [])];
  const displayScheme = row => t(row.scheme_id) === row.scheme_id ? row.scheme_name : t(row.scheme_id);
  function remember(push = false) {
    const entry = {...history.state, civicVisit:{mode, fid:flow.verified ? flow.fid : "", workspace:flow.workspace,
      selected:flow.selectedId, manual:flow.manual, member:flow.member?.member_id, scheme:flow.option?.scheme_id,
      uploading:flow.uploading, audit:flow.result?.audit_id, chatId:flow.chatId}};
    if (push) history.pushState(entry, "");
    else history.replaceState(entry, "");
  }
  function clearContext(keep = {}, persist = true) {
    $("documentDialog").close(); $("folderCode").value="";
    closeGateway(); typing=false; challenge=null;
    $("shareChecklist").close(); hideRecovery();
    $("historyCode").value=""; $("historyKey").value=""; $("civicHistory").open=false;
    $("gateOtpForm").reset(); $("gateHint").textContent=""; $("gateStatus").textContent="";
    $("gateInline").replaceChildren(); $("gateMember").replaceChildren(); $("civicStatus").textContent="";
    controller.abort(); controller = new AbortController(); pending = false;
    $("civicThread").removeAttribute("aria-busy");
    if (recognition) { recognition.onresult = null; recognition.abort(); recognition = null; }
    $("civicMic").setAttribute("aria-pressed","false");
    stopGuidedSpeech();
    state.lastVoicePrompt = "";
    resetVerificationState();
    $("civicQuery").value = "";
    $("civicTraceBody").replaceChildren(); $("civicTraceDialog").close();
    flow = {...fresh(), ...keep};
    message();
    if (persist) remember();
  }
  // Retry only idempotent chat requests. Both attempts reuse the exact serialized
  // body and turn ID, so a lost response cannot append a second saved exchange.
  async function chatFetch(path, init) {
    for (let attempt=0; attempt<2; attempt++) {
      init.signal.throwIfAborted();
      const request = new AbortController();
      const abort = () => request.abort();
      init.signal.addEventListener("abort",abort,{once:true});
      const timeout = setTimeout(abort,28000);
      try {
        const res = await fetch(path,{...init,signal:request.signal});
        // Keep the timeout and cancellation active through the body as well as the headers.
        if (res.ok) return {res, data:await res.json()};
        if (![408,502,503,504].includes(res.status)) return {res};
        await res.body?.cancel();
      } catch (err) {
        init.signal.throwIfAborted();
        if (err.name!=="AbortError" && !(err instanceof TypeError) && !(err instanceof SyntaxError)) throw err;
      } finally {
        clearTimeout(timeout);
        init.signal.removeEventListener("abort",abort);
      }
      if (!attempt) await new Promise(resolve=>setTimeout(resolve,500));
    }
    const error = new Error(t("chatUnavailable"));
    error.translated=()=>t("chatUnavailable");
    throw error;
  }
  async function api(path, body, signal = controller.signal) {
    const init = { signal, credentials:"same-origin", cache:"no-store" };
    if (body instanceof FormData) { init.method = "POST"; init.body = body; }
    else if (body) { init.method = "POST"; init.headers = {"Content-Type":"application/json"}; init.body = JSON.stringify(body); }
    let res, data;
    const safeChat = path==="/api/copilot/translate-reply" || (path==="/api/copilot/message" && body.turn_id && !body.consent_token);
    try {
      if (safeChat) ({res, data} = await chatFetch(path, init));
      else res = await fetch(path, init);
    }
    catch (err) {
      if (!signal.aborted && path.startsWith("/api/auth/")) throw new Error(consentErrorMessage(0,"",state.targetLang));
      throw err;
    }
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      const detail = typeof body.detail === "string" ? body.detail : body.detail?.message;
      const error = new Error(path.startsWith("/api/auth/") ? consentErrorMessage(res.status, detail, state.targetLang)
        : detail || res.statusText);
      if (path.startsWith("/api/auth/")) error.translated=()=>consentErrorMessage(res.status, detail, state.targetLang);
      error.status=res.status; throw error;
    }
    if (!safeChat) data = await res.json();
    signal.throwIfAborted();
    return data;
  }
  function run(task) {
    if (pending) return;
    const signal = controller.signal;
    pending = true; message(typing ? "" : ()=>t("wait")); $("civicThread").setAttribute("aria-busy","true");
    paintGate();
    return Promise.resolve().then(() => task(signal)).then(focus => {
      if (!signal.aborted) { message(); remember(); render(focus==="reply" ? "reply" : true); return true; }
    }).catch(err => { if (!signal.aborted) { render(); message(err.translated || err.message, true); } })
      .finally(() => { if (!signal.aborted) { pending = false; $("civicThread").removeAttribute("aria-busy"); paintGate(); } });
  }
  function subject() { return {family_id:flow.fid, member_id:flow.member.member_id, consent_granted:true}; }
  function closeGateway() {
    if (gateway?.popup && !gateway.popup.closed) gateway.popup.close();
    gateway?.frame?.remove(); gateway=null;
    $("gateInline").replaceChildren();
  }
  function launchGateway(inline=false, fromGate=false) {
    const purpose=fromGate ? "digilocker" : flow.action;
    if (!["family_otp","digilocker"].includes(purpose)) return;
    closeGateway();
    const member=fromGate ? flow.selectedId : flow.member?.member_id || "";
    const displayName = flow.dossier?.members?.find(m=>m.member_id===member)?.name || flow.member?.name || "";
    gateway={...openConsentGateway({family_id:flow.fid, member_id:member, member_name:displayName, purpose, lang:state.targetLang},inline),
      member,purpose,fromGate};
    if (!gateway.popup) {
      gateway.frame=el("iframe",null,"copilot-consent-frame");
      gateway.frame.title=gatewayLabel(); gateway.frame.src=gateway.url;
      if (fromGate) $("gateInline").replaceChildren(gateway.frame); else render(true);
    } else {
      gateway.popup.focus();
      if (fromGate) $("gateInline").replaceChildren(button(t("inlineConsent"),()=>launchGateway(true,true),"gate-link"));
    }
  }
  window.addEventListener("message",event => {
    const data=event.data;
    if (!gateway || event.origin!==location.origin || event.source!==(gateway.popup || gateway.frame?.contentWindow) ||
        !data || data.request_id!==gateway.id || data.purpose!==gateway.purpose) return;
    const {purpose,fromGate,member}=gateway;
    if (data.type==="ESATHI_AUTH_DENIED") { closeGateway(); render(); message(()=>t("cancelled")); return; }
    if (data.type!=="ESATHI_AUTH_COMPLETE" || data.family_id!==flow.fid ||
        (data.member_id || "")!==member || typeof data.consent_token!=="string") return;
    closeGateway();
    if (fromGate) {
      run(async signal=>{
        const preview=await verifiedPreview(member,signal);
        if (preview.digilocker_layer.consented_docs.length) { flow.connectedId=member; flow.manual=false; announceCurrentStepVoice(); }
      });
    } else {
      if (purpose==="digilocker") { flow.connectedId=member; flow.selectedId=member; flow.manual=false; }
      sendTurn("",{event:"authorized",purpose,consent_token:data.consent_token});
    }
  });
  const verifiedPreview=(member,signal)=>api("/api/copilot/digilocker-preview",
    {family_id:flow.fid,member_id:member,verified_session:true},signal);
  function paintGate() {
    $("verificationGate").hidden=flow.workspace; $("verifiedWorkspace").hidden=!flow.workspace;
    $("historyControls").disabled=pending || !flow.member;
    $("newSavedChat").disabled=$("historySave").disabled=pending || !flow.member;
    $("chatContinue").disabled=pending || !flow.member;
    document.querySelectorAll(".suggested-questions button").forEach(choice=>{ choice.disabled=pending; });
    $("gateResume").disabled=pending;
    $("historySaved").hidden=!flow.recovery;
    $("historySave").hidden=!!flow.recovery;
    $("historyKey").value=flow.recovery || "";
    $("historyNotice").hidden=!flow.historyError;
    $("historyNotice").textContent=flow.historyError ? t("historyError") : "";
    $("civicNextSteps").disabled=pending;
    if ($("documentInputs")) $("documentInputs").disabled=pending;
    if (flow.workspace) return;
    const requested=state.schemesList.find(s=>s.scheme_id===flow.requestedScheme);
    $("gateScheme").hidden=!requested;
    $("gateScheme").textContent=requested ? displayScheme(requested) : "";
    $("useSample").hidden=!!challenge || flow.verified;
    $("useSample").disabled=pending;
    $("gateSend").disabled=pending || flow.verified;
    const stage=flow.verified ? 3 : challenge || $("gateFamilyId").value.trim() ? 2 : 1;
    $("verificationGate").dataset.stage=String(stage);
    document.querySelectorAll("#verificationGate .gate-step").forEach((step,i)=>{
      if (i+1===stage) step.setAttribute("aria-current","step");
      else step.removeAttribute("aria-current");
    });
    $("gateVerify").disabled=pending;
    $("gateIdentity").placeholder=t("redacted");
    if ($("gateIdentity").value) $("gateIdentity").value=t("redacted");
    $("gateHint").textContent=challenge ? t("demoCode")+" "+challenge.hint : "";
    $("gateOtpFields").hidden=!challenge || flow.verified;
    $("gateOtp").required=!!challenge && !flow.verified;
    $("gateVerified").hidden=!flow.verified;
    $("gateFamilyId").readOnly=flow.verified;
    $("gateMemberField").hidden=!flow.verified;
    $("gateMember").disabled=pending;
    const connected=!!flow.connectedId && flow.connectedId===flow.selectedId;
    $("gateConnected").hidden=!connected;
    $("gateConnect").hidden=connected;
    $("gateConnect").disabled=pending || !flow.verified;
    $("gateSkip").disabled=pending || !flow.verified;
    $("gateSkip").hidden=connected || flow.manual;
    $("gateContinue").disabled=pending || !flow.verified;
  }
  function directoryOptions(family,preferred) {
    const select=$("gateMember"); select.replaceChildren();
    for (const m of family.members) select.add(new Option(m.name,m.member_id));
    select.value=family.members.some(m=>m.member_id===preferred) ? preferred : family.members[0].member_id;
    flow.selectedId=select.value;
  }
  async function startOtp(signal) {
    const fid=$("gateFamilyId").value.trim().toUpperCase();
    if (!/^UP-FID-\d{4}-\d{6}$/.test(fid)) throw Object.assign(new Error(t("familyNotFoundMsg")), {translated:()=>t("familyNotFoundMsg")});
    flow.fid=fid; challenge=null; $("gateOtp").value="";
    $("gateIdentity").value=t("redacted");
    const verifier=pkceVerifier();
    const result=await api("/api/auth/sandbox-init",{family_id:fid,purpose:"family_otp",code_challenge:await pkceChallenge(verifier)},signal);
    challenge={state:result.state,nonce:result.challenge_nonce,verifier,hint:result.sandbox_otp_hint};
    paintGate(); $("gateOtp").focus();
    announceCurrentStepVoice();
  }
  async function verifyOtp(signal) {
    if (!challenge) return;
    const docs=["family_roster"];
    const code=await api("/api/auth/sandbox-init",{state:challenge.state,challenge_nonce:challenge.nonce,
      otp:$("gateOtp").value,consented_docs:docs},signal);
    await api("/api/auth/sandbox-exchange",{state:challenge.state,auth_code:code.auth_code,
      family_id:flow.fid,consented_docs:docs,code_verifier:challenge.verifier},signal);
    challenge=null; $("gateOtp").value=""; $("gateHint").textContent="";
    const family=await api("/api/family/"+encodeURIComponent(flow.fid),null,signal);
    flow.verified=true; flow.dossier=family.data; directoryOptions(family.data);
    announceCurrentStepVoice();
  }
  function openingTurn(preview) {
    const name=flow.dossier.members.find(m=>m.member_id===preview.member_id).name;
    const tracks=(rows)=>rows.map(displayScheme).join(", ") || t("noMatches");
    return {role:"assistant",opening:t("welcomeFamily").replace("{name}",flow.dossier.household_head),
      bullets:[civicDistrict(flow.dossier.district,state.targetLang)+" · "+flow.dossier.members.length+" "+t("householdMembers"),
        preview.track_a_fast_track.length ? name+" · "+t("readyTrack")+" — "+tracks(preview.track_a_fast_track) : "",
        preview.track_b_needs_upload.length ? name+" · "+t("uploadTrack")+" — "+tracks(preview.track_b_needs_upload) : ""].filter(Boolean),
      prompt:preview.track_a_fast_track.length || preview.track_b_needs_upload.length ? t("chooseMember") : t("noSchemeAction")};
  }
  // Keep the original facts, not the wording of the first language selected.
  function turnView(turn) {
    if (turn.welcome) return openingTurn(turn.welcome);
    if (turn.role === "user" || turn.language === state.targetLang) return turn;
    const translated = turn.translations?.[state.targetLang];
    if (translated) return {...turn, ...translated};
    if (!turn.signature || turn.failed.has(state.targetLang)) return {...turn, original:true};
    return {...turn, opening:t("translating"), bullets:[], prompt:"", translating:true};
  }

  // Only model-written prose needs a request. Do not replay a conversation or
  // submit a family, a user's question, consent or an upload to change language.
  async function translateReplies() {
    const language=state.targetLang, signal=controller.signal;
    for (const turn of [...flow.turns].reverse()) {
      if (signal.aborted || state.targetLang!==language || !flow.turns.includes(turn)) return;
      if (!turn.signature || turn.language===language || turn.translations[language] ||
          turn.pending.has(language) || turn.failed.has(language)) continue;
      turn.pending.add(language);
      try {
        const result=await api("/api/copilot/translate-reply", {
          text:turn.opening, signature:turn.signature, target_lang:language
        },signal);
        turn.translations[language]={opening:result.text, bullets:turn.translatedBullets?.[language] || turn.bullets, prompt:""};
      } catch {
        if (signal.aborted) return;
        turn.failed.add(language);
      } finally { turn.pending.delete(language); }
      if (state.targetLang!==language || !flow.turns.includes(turn) || !flow.workspace) return;
      render();
      if (turn===flow.turns.at(-1) && !turn.failed.has(language)) announceCurrentStepVoice();
    }
  }
  async function enterWorkspace(signal,visit=null) {
    let preview,household;
    try {
      [preview,household]=await Promise.all([verifiedPreview(flow.selectedId,signal),
        api("/api/family/"+encodeURIComponent(flow.fid),null,signal)]);
    } catch (err) {
      if (err.status===403) { clearContext(); render(); message(()=>t("expired"),true); return; }
      throw err;
    }
    if (visit && !visit.workspace) {
      flow.dossier=household.data; flow.verified=true;
      directoryOptions(flow.dossier,visit.selected);
      flow.connectedId=preview.digilocker_layer.consented_docs.length ? flow.selectedId : "";
      flow.manual=!flow.connectedId && Boolean(visit.manual);
      $("gateFamilyId").value=flow.fid; $("gateIdentity").value=t("redacted");
      return;
    }
    flow.dossier=household.data; flow.family=household.data; flow.verified=true;
    flow.connectedId=preview.digilocker_layer.consented_docs.length ? flow.selectedId : "";
    flow.member=flow.dossier.members.find(m=>m.member_id===preview.member_id);
    flow.preview=preview; flow.manual=!flow.connectedId; flow.workspace=true; flow.action="tracks";
    flow.turns=[{role:"assistant",welcome:preview}];
    await loadHistory(signal,visit?.chatId);
    const requested = visit?.scheme || flow.requestedScheme;
    if (flow.requestedScheme) flow.topicScheme=flow.requestedScheme;
    const saved=eligible().find(row=>row.scheme_id===requested);
    if (saved) {
      selectOption(saved);
      if (visit?.audit) {
        flow.result={...await api("/api/audit/resume",{audit_id:visit.audit},signal),audit_id:visit.audit};
        if (flow.result.audit_result.overall_status==="APPLICATION_READY") await getLinks(signal);
      }
    }
    // Only a successful Continue adds a page. Chat turns and reloads update it in place.
    if (!visit) {
      delete flow.resume;
      remember(true);
    }
    render();
    if (matchMedia("(max-width:780px)").matches) {
      $("civicThread").focus({preventScroll:true});
      $("civicThread").closest(".civic-chat").scrollIntoView({block:"start"});
    } else $("civicQuery").focus({preventScroll:true});
    announceCurrentStepVoice();
  }
  function missingLabel(row,id) {
    const slot=state.schemesList.find(s=>s.scheme_id===row.scheme_id)?.document_slots.find(s=>s.slot_id===id);
    const label=slot ? documentLabel(slot) : row.missing_details?.find(s=>s.slot_id===id)?.label || t(id);
    return row.missing_details?.find(s=>s.slot_id===id)?.action==="renew_and_upload" ? label+" ("+t("renew")+")" : label;
  }
  function savedExchanges() {
    const exchanges=[];
    for (let i=1;i<flow.turns.length;i++) {
      const user=flow.turns[i-1], reply=flow.turns[i];
      if (user.role==="user" && reply.role==="assistant") {
        const answer=[reply.opening,...reply.bullets,reply.prompt].filter(Boolean).join("\n");
        const translations={};
        for (const [code,view] of Object.entries(reply.translations || {})) {
          if (code!==reply.language) translations[code]=[view.opening,...view.bullets,view.prompt].filter(Boolean).join("\n").slice(0,4000);
        }
        const entry={question:user.content,answer:answer.slice(0,4000),lang:reply.language,translations};
        if (reply.signature) {
          entry.model_opening=reply.opening;
          entry.translation_signature=reply.signature;
          entry.translated_bullets=reply.translatedBullets;
        }
        exchanges.push(entry);
      }
    }
    return exchanges.slice(-50);
  }
  function continueSavedChat() {
    if (flow.recovery) {
      $("civicHistory").open=false;
      $("civicThread").scrollTop=$("civicThread").scrollHeight;
      $("civicQuery").focus();
    } else {
      $("civicHistory").open=true;
      $("historyCode").focus();
    }
  }
  async function historyAction(action,signal,chatId=flow.chatId || "",code="") {
    const body={family_id:flow.fid,member_id:flow.member.member_id,action,chat_id:chatId,target_lang:state.targetLang};
    if (action==="save") body.exchanges=savedExchanges();
    if (action==="resume") body.code=code;
    const data=await api("/api/copilot/history",body,signal);
    const switching=["new","open","resume"].includes(action) && flow.chatId!==data.chat_id;
    if (switching) {
      flow.files={}; flow.option=null; flow.uploading=false; flow.result=null; flow.links=null;
      $("civicNextScheme").replaceChildren(); $("civicQuery").value="";
      if (flow.preview) flow.action="tracks";
    }
    if (data.chat_id!==flow.chatId) hideRecovery();
    flow.chats=data.chats || []; flow.chatId=data.chat_id; flow.recovery=data.code;
    flow.historyError=false; $("historyCode").value="";
    if (action==="delete" || (data.saved && ["load","resume","open","new"].includes(action))) {
      flow.topicScheme="";
      const turns=flow.preview ? [{role:"assistant",welcome:flow.preview}] : [];
      for (const entry of data.exchanges) {
        // Only a verified model introduction may be translated. The transcript stays local.
        const translations={};
        for (const [code,opening] of Object.entries(entry.translations || {})) {
          translations[code]={opening,bullets:[],prompt:""};
        }
        turns.push({role:"user",content:entry.question},
          {role:"assistant",opening:entry.model_opening || entry.answer,
            bullets:entry.translated_bullets?.[entry.lang] || [],prompt:"",prose:true,
            language:entry.lang,translations,signature:entry.translation_signature,
            translatedBullets:entry.translated_bullets,failed:new Set(),pending:new Set()});
      }
      flow.turns=turns;
      translateReplies();
    }
  }
  function switchChat(action,chatId,code) {
    if (!flow.member || pending) return;
    const saveDraft=!flow.recovery && savedExchanges().length>0;
    if (saveDraft && !window.confirm(t("saveBeforeSwitch"))) return;
    run(async signal=>{
      if (saveDraft) await historyAction("save",signal);
      await historyAction(action,signal,chatId,code);
    })?.then(done=>{if (done) continueSavedChat();});
  }
  function paintChatList() {
    const chats=flow.chats || [];
    $("chatListEmpty").hidden=chats.length>0;
    $("chatTitles").replaceChildren(...chats.map(chat=>{
      const item=el("li");
      const pick=button(chat.title || t("untitledChat"),()=>switchChat("open",chat.id),"");
      if (chat.id===flow.chatId) pick.setAttribute("aria-current","true");
      item.append(pick); return item;
    }));
  }
  async function loadHistory(signal,previousId) {
    flow.chats=[]; flow.chatId="";
    flow.recovery=""; flow.historyError=false; $("historyCode").value=""; $("civicHistory").open=false;
    try {
      await historyAction("load",signal);
      if (previousId && flow.chatId!==previousId && flow.chats.some(chat=>chat.id===previousId))
        await historyAction("open",signal,previousId);
    }
    catch (error) { if (signal.aborted) throw error; flow.historyError=true; }
  }
  function selectOption(row) {
    if (flow.option?.scheme_id!==row.scheme_id || flow.option.missing_slots.join()!==row.missing_slots.join()) {
      flow.files={}; flow.result=null; flow.links=null;
    }
    flow.option=row;
    flow.uploading=flow.preview.track_b_needs_upload.some(s=>s.scheme_id===row.scheme_id);
    flow.action=flow.uploading ? "upload" : "pack";
  }
  function nextStepGuide() {
    const selected=$("civicNextScheme").value;
    const row=eligible().find(item=>item.scheme_id===selected);
    if (!row) return eligible().length ? t("chooseScheme") : t("noSchemeAction");
    if (flow.result && selected===flow.option?.scheme_id) return outcomeSpeech();
    const missing=row.missing_slots || [];
    const steps=missing.length
      ? [t("needPapers"), ...missing.map(id=>missingLabel(row,id)), t("upload")]
      : [t("readyToPrepare")];
    return [displayScheme(row),...steps].join(". ");
  }
  function paintNextSteps() {
    const panel=$("civicNextSteps"), select=$("civicNextScheme"), action=$("civicNextAction");
    const status=$("nextSchemeStatus"), download=$("nextPackDownload");
    const records=$("nextReadyRecords");
    records.hidden=true; records.querySelector("ul").replaceChildren();
    download.hidden=true; download.removeAttribute("href");
    panel.hidden=!(flow.workspace && flow.member && flow.preview);
    if (panel.hidden) { select.replaceChildren(); return; }
    const rows=eligible(), sameMember=select.dataset.member===flow.member.member_id && select.options.length>0;
    const last=select.value;
    select.dataset.member=flow.member.member_id;
    $("civicNextLabel").textContent=t("nextFor").replace("{name}",flow.member.name);
    $("openChecklist").hidden=true;
    $("nextSchemeChoice").hidden=rows.length<2;
    $("nextSchemeName").hidden=rows.length!==1;
    $("nextSchemeName").textContent=rows.length===1 ? displayScheme(rows[0]) : "";
    $("civicNoScheme").hidden=!!rows.length;
    select.replaceChildren(...rows.map(row=>new Option(displayScheme(row),row.scheme_id)));
    status.textContent=""; action.hidden=true;
    if (!rows.length) return;
    if (rows.length>1) select.add(new Option(t("chooseScheme"),""),0);
    const recommended=flow.preview.track_a_fast_track[0] || rows.reduce((a,b)=>a.missing_slots.length<=b.missing_slots.length ? a : b);
    select.value=flow.option?.scheme_id || (sameMember && (!last || rows.some(r=>r.scheme_id===last)) ? last : recommended.scheme_id);
    select.onchange=()=>{
      stopGuidedSpeech();
      const row=rows.find(r=>r.scheme_id===select.value);
      if (row) selectOption(row);
      else { flow.files={}; flow.result=null; flow.links=null; flow.option=null; flow.uploading=false; flow.action="tracks"; }
      remember(); render();
      speakGuidedPrompt(nextStepGuide());
    };
    const row=rows.find(r=>r.scheme_id===select.value);
    if (!row) return;
    $("openChecklist").hidden=false;
    const scheme=state.schemesList.find(s=>s.scheme_id===row.scheme_id);
    const available=(scheme?.document_slots || []).filter(s=>s.required && !row.missing_slots.includes(s.slot_id)
      && flow.preview.digilocker_layer.records?.[s.slot_id]?.current);
    if (available.length) {
      records.hidden=false; records.querySelector("ul").replaceChildren(...available.map(s=>el("li",documentLabel(s))));
    }
    const current=row.scheme_id===flow.option?.scheme_id, result=current && flow.result;
    const ready=(result?.audit_result || result)?.overall_status==="APPLICATION_READY";
    const fast=flow.preview.track_a_fast_track.some(r=>r.scheme_id===row.scheme_id);
    const missing=row.missing_slots.filter(id=>!current || !flow.files[id]);
    if (ready && flow.links?.portal_pack) {
      status.textContent=t("ready"); download.href=flow.links.portal_pack; download.hidden=false; return;
    }
    action.hidden=false;
    if (result) {
      status.textContent=t(ready ? "ready" : "reject"); action.textContent=t(ready ? "generate" : "viewAudit");
    } else if (fast) {
      status.textContent=t("recordsReady"); action.textContent=t("generate");
    } else if (missing.length) {
      status.textContent=t(missing.length===1 ? "oneDocumentLeft" : "documentsLeft").replace("{count}",missing.length);
      action.textContent=t("uploadOne").replace("{document}",missingLabel(row,missing[0]));
    } else {
      status.textContent=row.missing_slots.length ? t("filesSelected") : row.reason || "";
      action.textContent=t(row.missing_slots.length ? "audit" : "ask");
      if (!row.missing_slots.length) { action.onclick=()=>$("civicQuery").focus(); return; }
    }
    action.onclick=()=>run(async signal=>{
      selectOption(row);
      if (flow.uploading || flow.result) announceCurrentStepVoice();
      if (fast || ready) {
        if (!flow.result) flow.result=await api("/api/copilot/fast-track-pack",{...subject(),scheme_id:row.scheme_id},signal);
        await getLinks(signal); speakGuidedPrompt(outcomeSpeech());
      } else if (!result && row.missing_slots.length && !missing.length) {
        await auditFiles(flow.files,signal);
      }
    })?.then(done=>{
      if (done && missing.length && !result && flow.uploading) document.getElementsByName("slot_"+missing[0])[0]?.focus();
    });
  }
  async function getLinks(signal) {
    flow.links = await api("/api/copilot/pack-links/"+encodeURIComponent(flow.result.audit_id),null,signal);
  }
  async function auditFiles(files, signal, specimen = false) {
    if (!flow.option || flow.option.scheme_id!==$("civicNextScheme").value) throw new Error(t("chooseScheme"));
    const packet = new FormData();
    for (const [id, file] of Object.entries(files)) {
      const image = specimen || preparedUploads.has(file) ? file : await compressImageBeforeUpload(file,1600,450);
      signal.throwIfAborted();
      preparedUploads.add(image); files[id]=image;
      packet.append("slot_"+id,image,image.name);
    }
    for (const [key,value] of Object.entries({family_id:flow.fid,guided_member_id:flow.member.member_id,
      scheme_id:flow.option.scheme_id,target_lang:state.targetLang})) packet.append(key,value);
    flow.progress=1; render(true);
    try {
      flow.result=await requestDocumentAudit(packet,signal,event=>{
        if (!signal.aborted) { flow.auditEvent=event; paintProgress(); }
      });
      flow.links=null; flow.replacedSlots=new Set();
      if (flow.result.audit_result.overall_status==="APPLICATION_READY") await getLinks(signal);
      speakGuidedPrompt(outcomeSpeech());
    } finally { if (!signal.aborted) {flow.progress=0; flow.auditEvent=null;} }
  }
  function paintProgress() {
    displayAuditProgress($("guidedBar"),$("guidedProgress"),flow.auditEvent || {stage:"queued"});
  }
  function documentForm(issues=null) {
    const form=el("form"), fields=el("fieldset"), kept=el("details");
    fields.id="documentInputs"; fields.disabled=pending;
    kept.append(el("summary",t("keptFiles")));
    const slots=new Set([...(issues?.keys() || []), ...flow.option.missing_slots, ...Object.keys(flow.files)]);
    const submit=el("button",t(issues ? "recheck" : "audit"),"civic-primary"); submit.type="submit";
    const updateSubmit=()=>{
      submit.disabled=!!issues && (!flow.replacedSlots.size || [...slots].some(id=>!flow.files[id]));
    };
    for (const id of slots) {
      const problem=issues?.get(id), name=missingLabel(flow.option,id);
      const group=el("div",null,problem ? "document-issue" : "upload-slot");
      group.dataset.slot=id;
      const input=el("input"), label=el("label",name,"upload-slot"), selected=el("small",flow.files[id]?.name || "","selected-file");
      selected.setAttribute("aria-live","polite");
      input.type="file"; input.id="document-"+id; input.name="slot_"+id; input.accept="image/jpeg,image/png,image/webp";
      input.required=!flow.files[id]; label.htmlFor=input.id; group.append(label);
      const quality=el("small",null,"photo-note");
      quality.setAttribute("role","status");
      const describe=file=>{
        const note=el("span");
        quality.replaceChildren(note);
        if (file) photoFeedback(file,note);
      };
      describe(flow.files[id]);
      const pick=file=>{
        if (!file || pending) return;
        flow.files[id]=file; input.required=false; selected.textContent=file.name;
        if (issues) flow.replacedSlots.add(id);
        describe(file); updateSubmit(); paintNextSteps();
      };
      input.onchange=()=>pick(input.files[0]);
      if (problem) {
        const advice=el("p",problem.blurry ? t("blurryAdvice") : problem.hints.join(" "));
        advice.id="reason-"+id; group.append(advice); input.setAttribute("aria-describedby",advice.id);
        input.setAttribute("aria-label",t("chooseReplacement")+" · "+name);
        if (problem.blurry) {
          const camera=el("input"); camera.type="file"; camera.accept=input.accept; camera.setAttribute("capture","environment"); camera.hidden=true;
          camera.onchange=()=>pick(camera.files[0]);
          const retake=button(t("retakePhoto"),()=>camera.click());
          retake.setAttribute("aria-label",t("retakePhoto")+" · "+name); retake.setAttribute("aria-describedby",advice.id);
          group.append(retake,camera);
        }
      }
      if (issues && !flow.files[id]) group.append(el("small",t("reattach")));
      group.append(input,selected,quality);
      if (issues?.size && !problem && flow.files[id]) kept.append(group); else fields.append(group);
    }
    if (kept.childElementCount>1) fields.append(kept);
    updateSubmit(); fields.append(submit); form.append(fields);
    form.onsubmit=e=>{e.preventDefault(); run(signal=>auditFiles(flow.files,signal));};
    return form;
  }
  // Decode a small local thumbnail for advisory feedback. No image leaves
  // this tab until the citizen explicitly starts the document audit.
  async function photoFeedback(file, note) {
    note.textContent=t("reviewImage");
    if (!window.createImageBitmap) return;
    let bitmap;
    try {
      bitmap=await createImageBitmap(file,{resizeWidth:240});
      const canvas=document.createElement("canvas");
      canvas.width=240; canvas.height=Math.min(360,bitmap.height);
      const ctx=canvas.getContext("2d");
      ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
      const pixels=ctx.getImageData(0,0,canvas.width,canvas.height).data;
      let brightness=0, edges=0, total=0;
      for (let i=4*canvas.width;i<pixels.length;i+=4) {
        brightness+=pixels[i+1]; total++;
        if (Math.abs(pixels[i+1]-pixels[i+1-4*canvas.width])>28) edges++;
      }
      if (brightness/total<45 || edges/total<0.009) {
        note.textContent=t("retake"); note.classList.add("photo-warning");
      }
    } catch { note.textContent=t("retake"); }
    finally { bitmap?.close(); }
  }

  function hideRecovery() {
    $("historyKey").type="password";
    $("revealKey").setAttribute("aria-pressed","false");
    $("revealKey").textContent=t("showCode");
  }

  function openChecklist() {
    const row=eligible().find(item=>item.scheme_id===$("civicNextScheme").value);
    if (!row) return;
    $("shareScheme").textContent=displayScheme(row);
    const items=$("shareItems");
    items.replaceChildren();
    // Deliberately exclude the member, filenames, identifiers, chat and income.
    for (const id of row.missing_slots || []) {
      const option=el("label"), box=el("input");
      box.type="checkbox"; box.checked=true;
      option.append(box,el("span",missingLabel(row,id))); items.append(option);
    }
    if (!items.children.length) items.append(el("p",t("readyToPrepare")));
    if (!$("shareChecklist").open) $("shareChecklist").showModal();
  }

  function uploader() {
    const node=card(t("upload"),displayScheme(flow.option)+" · JPG, PNG, WebP");
    node.append(el("small",t("auditRetention")),documentForm(),button(t("savedPhotos"),openDocuments));
    const presets=el("div",null,"civic-actions");
    for (const [key,preset] of Object.entries(JURY_SPECIMEN_PRESETS)) {
      const btn=button(t(key),() => run(async signal => {
        const files={};
        for (const [id,url] of Object.entries(preset.files)) {
          // Exercise the deliberately blurred physical certificate even with digital income consent.
          if (!flow.option.missing_slots.includes(id) && !(key==="ramesh_blurry" && id==="income_cert")) continue;
          const res=await fetch(url,{signal}); if (!res.ok) throw new Error(res.statusText);
          files[id]=new File([await res.blob()],url.split("/").pop(),{type:"image/jpeg"});
        }
        signal.throwIfAborted(); flow.files=files; await auditFiles(files,signal,true);
      }));
      btn.disabled=preset.familyId!==flow.fid || preset.memberName!==flow.member.name || preset.schemeId!==flow.option.scheme_id;
      btn.title=preset.memberName+" · "+displayScheme({scheme_id:preset.schemeId,scheme_name:preset.schemeName}); presets.append(btn);
    }
    if (presets.querySelector("button:enabled")) {
      const samples=el("details");
      samples.append(el("summary",t("specimens")),presets); node.append(samples);
    }
    if (flow.progress) {
      const label=el("p"); label.id="guidedProgress"; label.setAttribute("role","status");
      const bar=el("progress"); bar.id="guidedBar"; node.prepend(label,bar);
    }
    return node;
  }
  function drawTrace(target) {
    const r=flow.result;
    if (!r) { target.append(el("p",t("noTrace"))); return; }
    target.append(el("pre",JSON.stringify({pipeline_telemetry:r.pipeline_telemetry,unit_economics:r.unit_economics},null,2)));
    const slots=r.edge_redaction_stats?.slots || [];
    if (slots.length) target.append(el("h4",t("seen")));
    for (const slot of slots) if (slot.ai_input_preview_b64) target.append(image(slot.ai_input_preview_b64, slot.slot_id));
  }
  function image(src,alt,cls="proof-img") {
    const img=el("img",null,cls); img.alt=alt; img.src=src; return img;
  }
  const auditLabels = new Map(Object.entries(CIVIC_COPY)
    .filter(([key])=>key.startsWith("audit")).map(([key,values])=>[values[0],key]));
  const auditText = text => auditLabels.has(text) ? t(auditLabels.get(text)) : text;
  const auditViews = new WeakMap();
  function localizedChecks(result) {
    const audit=result.audit_result || result, checks=audit.document_checks || [];
    const lang=state.targetLang;
    const source=result.vernacular_advisory?.target_lang || result.language;
    if (lang==="en") return checks.map(c=>({...c,message_localized:c.message_en,fix_localized:c.fix_en}));
    const views=auditViews.get(result) || new Map();
    auditViews.set(result,views);
    if (views.has(lang)) return views.get(lang);
    const translated=checks.map(c=>({...c,
      message_localized:auditText((source===lang && c.message_localized) || c.message_en),
      fix_localized:auditText((source===lang && c.fix_localized) || c.fix_en)
    }));
    views.set(lang,translated);
    const missing=translated.filter(c=>!c.passed && (c.message_localized===c.message_en || c.fix_localized===c.fix_en));
    if (missing.length && lang!==source) {
      // Reuse the existing audit translator with only the same check text it
      // already translates. Never submit the audit, attachments or roster again.
      const fields=missing.map(({label,message_en,fix_en})=>({label,message_en,fix_en,passed:false}));
      api("/api/translate_audit",{checks:fields,target_lang:lang}).then(data=>{
        data.checks.forEach((check,i)=>{
          if (check.message_localized) missing[i].message_localized=auditText(check.message_localized);
          if (check.fix_localized) missing[i].fix_localized=auditText(check.fix_localized);
        });
        if (flow.result===result && state.targetLang===lang && flow.workspace) render();
      }).catch(()=>{ /* The original check remains readable offline. */ });
    }
    return translated;
  }
  function openDocuments() {
    if (!flow.verified || !flow.member || pending) return;
    const dialog=$("documentDialog"), code=$("folderCode"), list=$("folderList"), status=$("folderStatus");
    const base="/api/documents/"+encodeURIComponent(flow.fid)+"/"+encodeURIComponent(flow.member.member_id);
    const stop=new AbortController(), signal=stop.signal;
    let opened=false;
    function controls(busy=false) {
      $("folderCreate").disabled=busy; $("folderOpen").disabled=busy; code.disabled=busy;
      $("folderSave").hidden=!opened || !Object.keys(flow.files).length;
      dialog.querySelectorAll("#folderList button, #folderSave").forEach(b=>b.disabled=busy);
    }
    const work=async task=>{
      controls(true);
      try {await task();} catch(err) {if (!signal.aborted) status.textContent=err.message;}
      finally {if (!signal.aborted) controls();}
    };
    const call=async (slot="",method="GET",body)=>{
      const res=await fetch(base+(slot ? "/"+encodeURIComponent(slot) : ""),{signal,method,body,cache:"no-store",
        headers:{"X-Document-Key":code.value.trim()}});
      if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
      return res;
    };
    const refresh=async()=>{
      const rows=await (await call()).json(); signal.throwIfAborted();
      opened=true; flow.folderCode=code.value.trim(); list.replaceChildren();
      status.textContent=rows.length ? "" : t("emptyFolder");
      for (const item of rows) {
        const id=item.slot, slot=state.schemesList.flatMap(s=>s.document_slots).find(s=>s.slot_id===id);
        const li=el("li"), actions=el("div",null,"civic-actions");
        li.append(el("strong",slot ? documentLabel(slot) : id),el("small"," · "+new Date(item.expires*1000).toLocaleDateString()));
        actions.append(button(t("downloadPhoto"),()=>work(async()=>{
          const blob=await (await call(id)).blob(); signal.throwIfAborted();
          const url=URL.createObjectURL(blob), a=el("a"); a.href=url; a.download=id+".jpg"; a.click();
          setTimeout(()=>URL.revokeObjectURL(url),30000);
        })));
        const ready=(flow.result?.audit_result || flow.result)?.overall_status==="APPLICATION_READY";
        if (!ready && !flow.progress && flow.uploading && flow.option?.missing_slots.includes(id)) actions.append(button(t("usePhoto"),()=>work(async()=>{
          const blob=await (await call(id)).blob(); signal.throwIfAborted();
          flow.files[id]=new File([blob],id+".jpg",{type:blob.type});
          flow.replacedSlots.add(id); dialog.close(); render(true);
        })));
        actions.append(button(t("removePhoto"),()=>work(async()=>{
          if (!window.confirm(t("removePhoto")+" · "+(slot ? documentLabel(slot) : id)+"?")) return;
          await call(id,"DELETE"); await refresh();
        })));
        li.append(actions); list.append(li);
      }
    };
    list.replaceChildren(); status.textContent=""; code.type="password"; code.value=flow.folderCode || "";
    $("folderMember").textContent=flow.member.name+" · "+flow.fid;
    code.oninput=()=>{opened=false; list.replaceChildren(); status.textContent=""; controls();};
    $("folderCreate").onclick=()=>work(async()=>{
      const bytes=crypto.getRandomValues(new Uint8Array(32));
      code.value=btoa(String.fromCharCode(...bytes)).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
      code.type="text"; await refresh();
    });
    $("folderOpen").onclick=()=>work(refresh);
    $("folderSave").onclick=()=>work(async()=>{
      for (const [id,file] of Object.entries(flow.files)) await call(id,"PUT",await compressImageBeforeUpload(file));
      await refresh();
    });
    $("folderClose").onclick=()=>dialog.close();
    dialog.onclose=()=>{stop.abort(); code.value=""; list.replaceChildren();};
    controls(); dialog.showModal(); if (code.value) work(refresh);
  }
  function outcomeSpeech() {
    const audit=flow.result.audit_result || flow.result;
    const failure=localizedChecks(flow.result).find(c => !c.passed);
    return audit.overall_status==="APPLICATION_READY" ? t("ready")+". "+t("noFiling") : t("reject")+" · "+(failure?.fix_localized || failure?.fix_en || audit.summary_message_en);
  }
  function resultCard() {
    const r=flow.result, audit=r.audit_result || r, ready=audit.overall_status==="APPLICATION_READY";
    const node=card(t(ready ? "ready":"reject"), flow.member.name+" · "+displayScheme(flow.option)+" · "+audit.readiness_score+"/100");
    node.append(el("small",t("auditRetention")));
    node.append(el("p",t("noFiling"),"filing-note"));
    const checks=localizedChecks(r), failures=checks.filter(c=>!c.passed);
    if (!ready && flow.uploading) {
      const issues=new Map();
      const mark=(id,blurry,hint)=>{
        const issue=issues.get(id) || {blurry:false,hints:[]};
        issue.blurry ||= blurry;
        if (hint && !issue.hints.includes(hint)) issue.hints.push(hint);
        issues.set(id,issue);
      };
      for (const c of failures) {
        const blurry=c.rule_id==="BLURRY_IMAGE";
        for (const id of c.affected_slots || []) {
          if (blurry || flow.option.missing_slots.includes(id) || flow.files[id]) mark(id,blurry,c.fix_localized || c.fix_en);
        }
        // Older saved blur checks have a label but no slot ID.
        if (blurry && !c.affected_slots?.length) {
          const slot=r.edge_redaction_stats?.slots?.find(s=>c.label==="Scan Clarity ("+s.label+")");
          if (slot) mark(slot.slot_id,true);
        }
      }
      for (const [id,metric] of Object.entries(r.preprocessor_metrics?.slot_metrics || {})) {
        if (metric.required && metric.is_blurry) mark(id,true);
      }
      if (issues.size || failures.length) node.append(documentForm(issues));
    }
    const proof=el("div",null,"civic-proof"), table=el("table");
    table.append(el("caption",t("matrix")));
    for (const row of audit.consistency_matrix || []) {
      const tr=el("tr"), th=el("th",t(row.criterion)); th.scope="row";
      const match=checks.find(c=>c.message_en===row.detail);
      tr.append(th,el("td",[row.source_a,row.source_b].filter(Boolean).join(" / ")),
        el("td",t(row.status)),el("td",match?.message_localized || auditText(row.detail)));
      table.append(tr);
    }
    const evidence=el("details");
    proof.append(table); evidence.append(el("summary",t("matrix")),proof); node.append(evidence);
    if (!ready) {
      const fix=el("div",null,"status-block");
      fix.append(el("strong",t("fixes")));
      failures.forEach(c => fix.append(el("p",[c.rule_id,c.message_localized || c.message_en,c.fix_localized || c.fix_en,auditText(c.remediation?.where)].filter(Boolean).join(" · "))));
      const scheme=audit.scheme_matches?.find(s => s.scheme_id===flow.option.scheme_id);
      (scheme?.failed_rules || []).forEach(reason => fix.append(el("p",reason)));
      for (const [id,sm] of Object.entries(r.preprocessor_metrics?.slot_metrics || {})) {
        if (sm.is_blurry && sm.blur_heatmap_b64) fix.append(el("h4",t("heat")+" · "+id),image(sm.blur_heatmap_b64,t("heat")+" · "+id));
      }
      if (!r.preprocessor_metrics) failures.filter(c => c.blur_heatmap_b64).forEach(c => fix.append(image(c.blur_heatmap_b64,t("heat"))));
      const slip=buildHindiFixSlipText(audit,flow.member.name,displayScheme(flow.option));
      const details=el("details"); details.append(el("summary",t("slip")),el("pre",slip));
      const actions=el("div",null,"civic-actions"); actions.append(button(t("copy"),async () => {
        try { await navigator.clipboard.writeText(slip); message(()=>t("copied")); } catch { details.open=true; }
      }),button(t("print"),() => printHindiFixSlip(slip)));
      fix.append(details,actions); node.append(fix);
    }
    const trace=el("details"); trace.append(el("summary",t("edge"))); drawTrace(trace); node.append(trace);
    if (ready && flow.links) {
      const links=el("div",null,"civic-actions");
      const filing=el("a",t("openFiling"),"civic-primary");
      filing.href=filingFormUrl(flow.option.scheme_id,r.audit_id);
      filing.target="_blank"; filing.rel="noopener noreferrer"; links.append(filing);
      for (const key of ["application","portal_pack","receipt","verify"]) {
        const a=el("a",t(key==="verify" ? "signed":key==="receipt" ? "demoReceipt":key),"civic-secondary");
        a.href=flow.links[key]; a.target="_blank"; a.rel="noopener"; links.append(a);
      }
      const record=state.schemesList.find(item=>item.scheme_id===flow.option.scheme_id);
      const url=record?.official_portal_url;
      if (url && /^https:\/\/[\w.-]+\.(?:gov|nic)\.in(?:[/?#]|$)/i.test(url)) {
        const portal=el("a",t("officialSite")+" ↗","civic-primary");
        portal.href=url; portal.target="_blank"; portal.rel="noopener noreferrer";
        links.append(portal);
      }
      node.append(links,image(flow.links.qr,t("signed"),"pack-qr"));
    } else if (ready) node.append(button(t("generate"),() => run(getLinks)));
    if (Object.keys(flow.files).length) node.append(button(t("savedPhotos"),openDocuments));
    return node;
  }
  function render(focus = false) {
    paintGate();
    paintChatList();
    paintNextSteps();
    if (!flow.workspace) { $("civicThread").replaceChildren(); $("memberDirectory").replaceChildren(); return; }
    const family=flow.dossier;
    $("dossierName").textContent=family.household_head; $("dossierDistrict").textContent=civicDistrict(family.district,state.targetLang)+" · "+t("province");
    $("dossierIdentity").textContent=t("identityType")+": "+t("redacted");
    $("benefitAmount").textContent=family.total_benefit_unlocked_formatted;
    const connected=family.members.find(m=>m.member_id===flow.connectedId);
    $("dossierConnection").textContent=t("digilockerName")+" · "+(connected ? t("connectionOn")+" · "+connected.name : t("manual"));
    const directory=$("memberDirectory"); directory.replaceChildren();
    for (const m of family.members) {
      const row=el("li"), pick=button(m.name,()=>sendTurn(m.name),"directory-member");
      pick.setAttribute("aria-pressed",String(m.member_id===flow.member?.member_id));
      const count=m.eligible_schemes.length;
      pick.append(el("small",[t(m.relationship),m.age+" "+t("years"),count+" "+t(count===1 ? "oneScheme":"schemes")].join(" · ")));
      row.append(pick); directory.append(row);
    }
    const thread=$("civicThread"), nodes=[];
    for (const saved of flow.turns) {
      const turn=turnView(saved);
      if (turn.role==="user") {
        const bubble=el("p",turn.content,"user-turn"); bubble.dir="auto"; nodes.push(bubble); continue;
      }
      if (turn.translating) {
        const waiting=el("p",turn.opening,"copilot-typing");
        waiting.setAttribute("role","status"); nodes.push(waiting); continue;
      }
      const node=card(turn.opening, null, turn.prose);
      if (turn.original) {
        node.prepend(el("small",t("originalReply")));
        node.querySelector(".bot-heading").dir="auto";
        if (saved.signature) node.append(button(t("retryTranslation"),()=>{
          saved.failed.delete(state.targetLang); render(); translateReplies();
        }));
      }
      const list=el("ul",null,"copilot-facts");
      for (const fact of turn.bullets) list.append(el("li",fact));
      if (turn.bullets.length) node.append(list);
      if (turn.prompt) node.append(el("p",turn.prompt));
      if (turn.provider === "Local catalog fallback") {
        node.append(el("small", local("Scheme catalogue · AI chat unavailable","योजना सूची · एआई चैट उपलब्ध नहीं है","योजना सूची · एआई चैट उपलब्ध नइखे","योजना सूची · एआई चैट उपलब्ध नाहीं है","اسکیم فہرست · اے آئی چیٹ دستیاب نہیں")));
      }
      if (saved.welcome && flow.turns.length===1 && !flow.uploading && !flow.result && eligible().length) {
        const questions=el("div",null,"suggested-questions");
        for (const key of ["whatPapers","whatBenefit"]) {
          const choice=button(t(key),()=>{
            const scheme=$("civicNextScheme").value;
            if (!scheme) { message(()=>t("chooseScheme")); $("civicNextScheme").focus(); speakGuidedPrompt(t("chooseScheme"),true); return; }
            sendTurn(t(key),{topic_scheme_id:scheme});
          });
          choice.disabled=pending; questions.append(choice);
        }
        node.append(questions);
      }
      nodes.push(node);
    }
    const latestTurn=nodes.at(-1);
    if (["family_otp","digilocker"].includes(flow.action) && !typing) {
      const actions=el("div",null,"civic-actions");
      if (gateway?.frame) actions.append(gateway.frame);
      else actions.append(button(gatewayLabel(),()=>launchGateway(),"civic-primary"));
      if (flow.action==="digilocker") actions.append(button(t("manual"),()=>{flow.manual=true; sendTurn("");}));
      nodes.push(actions);
    }
    if (flow.uploading && (!flow.result || flow.progress)) nodes.push(uploader());
    if (flow.result && !flow.progress) nodes.push(resultCard());
    if (typing) { const bubble=el("p",checking(),"copilot-typing"); bubble.setAttribute("role","status"); nodes.push(bubble); }
    const pos=thread.scrollTop, atEnd=thread.scrollHeight-thread.clientHeight-pos<24;
    thread.replaceChildren(...nodes);
    thread.scrollTop=atEnd && !focus && pos>0 ? thread.scrollHeight : pos;
    paintProgress();
    if (focus) {
      const last=focus==="reply" ? latestTurn : nodes.at(-1); const heading=last?.querySelector("h3, .conversation-answer");
      if (heading) heading.focus({preventScroll:true});
      if (last) thread.scrollTop+=last.getBoundingClientRect().top-thread.getBoundingClientRect().top-12;
      if ((flow.uploading || flow.result || focus==="reply") && matchMedia("(max-width:780px)").matches) {
        thread.scrollIntoView({block:"start",behavior:"instant"});
      }
    }
  }
  function adoptReply(data, language) {
    if (data.action!=="policy" && data.action!=="answer") {
      if ((flow.member && flow.member.member_id!==data.member_id) || flow.fid!==data.family_id ||
          ["digilocker","family_otp"].includes(data.action)) {
        flow.topicScheme="";
        flow.files={}; flow.option=null; flow.result=null; flow.links=null; flow.uploading=false;
        flow.preview=null; resetVerificationState();
      }
      flow.fid=data.family_id; flow.family=data.family || null;
      flow.member=flow.family?.members.find(m=>m.member_id===data.member_id) || null;
      if (flow.member) flow.selectedId=flow.member.member_id;
      flow.preview=data.preview || null; flow.page=data.page || 0; flow.action=data.action;
      if (data.scheme_id) {
        flow.topicScheme=data.scheme_id;
        const row=eligible().find(r=>r.scheme_id===data.scheme_id);
        if (row) { selectOption(row); $("civicNextScheme").value=row.scheme_id; }
      } else if (flow.option) {
        const row=eligible().find(r=>r.scheme_id===flow.option.scheme_id);
        if (row) selectOption(row);
        else { flow.option=null; flow.files={}; flow.uploading=false; flow.result=null; flow.links=null; }
      }
    }
    if (typeof data.topic_scheme_id==="string") flow.topicScheme=data.topic_scheme_id;
    const turn={role:"assistant", language, opening:data.opening, bullets:data.bullets, prompt:data.prompt,
      prose:data.action==="answer" || data.prose, provider:data.chat_provider,
      translations:data.translations || {}, signature:data.translation_signature,
      translatedBullets:data.translated_bullets,
      failed:new Set(), pending:new Set()};
    flow.turns.push(turn);
    return turn;
  }
  function sendTurn(query, extra={}) {
    if (pending) return;
    if (/\bUP-FID-/i.test(query)) { message(()=>t("switchHint")); return; }
    const skipDigital=flow.action==="digilocker" && /^(skip|manual|छोड़ें|छोड़ीं|छोड़ौ|چھوڑیں)$/iu.test(query.trim());
    if (skipDigital) flow.manual=true;
    // Explicitly switching members clears the previous person's audit and transcript once resolved.
    const language=state.targetLang;
    const history=flow.turns.slice(-6).map(turn=>turn.welcome ? openingTurn(turn.welcome) : turn).map(turn=>({role:turn.role,
      content:(turn.content || [turn.opening,...turn.bullets,turn.prompt].join(" ")).slice(0,240)}));
    const question = {role:"user",content:query};
    if (query) flow.turns.push(question);
    if (["family_otp","digilocker"].includes(flow.action) && /^(haan|han|yes|verify|हाँ|हां|ہاں)$/iu.test(query.trim())) {
      launchGateway(true); return;
    }
    closeGateway(); typing=true; render(true);
    run(async signal=>{
      try {
        const previousMember=flow.member?.member_id;
        const turnId=crypto.randomUUID();
        const data=await pacedCopilotMessage(()=>api("/api/copilot/message",{turn_id:turnId,history_code:flow.recovery || "",message:skipDigital ? "" : query,target_lang:language,history,
          family_id:flow.fid,member_id:flow.member?.member_id || "",scheme_id:flow.preview ? $("civicNextScheme").value : "",
          topic_scheme_id:flow.topicScheme || "",
          manual_mode:flow.manual,page:flow.page,...extra},signal));
        signal.throwIfAborted();
        if (flow.member && data.member_id && flow.member.member_id!==data.member_id) flow.turns=query ? [{role:"user",content:query}] : [];
        if (data.action==="family_otp") { clearContext(); render(); message(()=>t("expired"),true); return; }
        const view=turnView(adoptReply(data,language));
        if (view.translating) translateReplies();
        else speakGuidedPrompt(view.reply || data.reply);
        if (flow.member && previousMember!==flow.member.member_id) await loadHistory(signal);
        if (data.history_saved===false) flow.historyError=true;
        if (data.history_saved && flow.chatId) {
          const chat=flow.chats.find(item=>item.id===flow.chatId);
          if (chat) {
            if (data.chat_title) chat.title=data.chat_title;
            flow.chats=[chat,...flow.chats.filter(item=>item!==chat)];
          }
        }
        if (data.action==="answer" || data.action==="policy") return "reply";
      } catch (err) {
        if (!signal.aborted && flow.turns.at(-1)===question) {
          flow.turns.pop();
          if (!$("civicQuery").value) $("civicQuery").value=query;
        }
        throw err;
      } finally { if (!signal.aborted) typing=false; }
    });
  }
  function submitChat(e) {
    e.preventDefault();
    if (recognition) { recognition.onresult=null; recognition.stop(); }
    const input=$("civicQuery"), query=input.value.trim();
    if (!query || pending) return;
    input.value=""; sendTurn(query);
  }
  function mic() {
    const Recognizer=window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognizer) { message(()=>t("noMic")); return; }
    if (recognition) { recognition.stop(); return; }
    stopGuidedSpeech();
    const rec=new Recognizer(), signal=controller.signal; recognition=rec;
    const input=$("civicQuery"), original=input.value;
    configureDictation(rec,input,$("citizenListening"),$("civicMic"),()=>{
      if (recognition!==rec) return;
      recognition=null;
      if (!signal.aborted && input.value && input.value!==original) message(()=>t("checkWords"));
    },reason=>{
      if (!signal.aborted) message(()=>t(reason==="not-allowed" ? "micDenied" : "noMic"),true);
    });
    try { rec.start(); }
    catch { recognition=null; message(()=>t("noMic"),true); }
  }
  function setMode(next, reset = true) {
    if (reset && next==="operator") {
      closeGateway(); stopGuidedSpeech();
      if (recognition) recognition.abort();
      resetVerificationState();
      state.familyId=""; state.familyData=null; state.selectedMember=null; state.isDirectMode=false;
      state.selectedSchemeId=""; state.selectedSchemeName=""; $("familyIdInput").value="";
      $("householdDisplayArea").classList.add("hidden"); $("familyVerifiedBanner").classList.add("hidden");
      $("membersTableBody").replaceChildren(); toggleSathiPopover(false); toggleDrawer(false);
      $("applicantBannerName").textContent="—"; $("directModeSelectors").classList.add("hidden"); switchStep(1,{push:false,replace:true});
    }
    mode=next; document.body.dataset.workspace=mode;
    const citizen=mode==="citizen";
    $("civicWorkspace").hidden=!citizen; $("citizenContentContainer").hidden=citizen;
    $("citizenMode").setAttribute("aria-pressed",String(citizen)); $("operatorMode").setAttribute("aria-pressed",String(!citizen));
    $("civicSkip").href=citizen ? "#civicWorkspace" : "#citizenContentContainer";
    if (reset) { remember(); $(citizen ? "civicWorkspace":"citizenContentContainer").focus({preventScroll:true}); }
    render();
    if (reset) announceCurrentStepVoice();
  }
  function localize() {
    if (recognition) { const old=recognition; recognition=null; old.abort(); $("civicMic").setAttribute("aria-pressed","false"); message(); }
    hideRecovery();
    $("heroSearchInput").placeholder=t("homeQuery");
    $("heroSearchInput").setAttribute("aria-label",t("homeQuery"));
    if ($("shareChecklist").open) $("shareChecklist").close();
    document.querySelectorAll("[data-civic]").forEach(n => { n.textContent=t(n.dataset.civic); });
    for (const node of document.querySelectorAll("[data-gate]")) {
      node.dataset.english ??= node.textContent;
      node.textContent=GATE_COPY[node.dataset.gate]?.[CIVIC_LANGUAGES.indexOf(state.targetLang)-1] || node.dataset.english;
    }
    if (statusText) $(flow.workspace ? "civicStatus" : "gateStatus").textContent=statusText();
    const inline=$("gateInline").querySelector("button");
    if (inline) inline.textContent=t("inlineConsent");
    if (gateway?.frame) gateway.frame.title=gatewayLabel();
    if ($("civicTraceDialog").open) { $("civicTraceBody").replaceChildren(); drawTrace($("civicTraceBody")); }
    if (flow.workspace) translateReplies();
    $("civicQuery").placeholder=t("ask")+"…"; $("civicMic").setAttribute("aria-label",t("speak")); render();
  }
  function restoreVisitFromServer(visit) {
    if (!visit?.fid || !visit.selected) return;
    flow.fid=visit.fid; flow.selectedId=visit.workspace && visit.member ? visit.member : visit.selected;
    run(signal=>enterWorkspace(signal,visit));
  }
  function onCitizenHistory(event) {
    const visit=event.state?.civicVisit;
    if (!visit) return;
    if (visit.mode==="operator") {
      if (mode!=="operator") { clearContext({},false); setMode("operator",false); announceCurrentStepVoice(); }
      return;
    }
    if (mode==="citizen" && !visit.workspace && !flow.workspace && !visit.fid && !flow.verified) return;
    if (!$("policySimulatorModal").classList.contains("hidden")) closePolicySimulatorModal();
    const {fid,verified,dossier,connectedId}=flow;
    const sameFamily=verified && fid===visit.fid;
    // Keep drafts and uploads in this tab only. A reset or sign-out drops the saved flow.
    const resume=sameFamily && (flow.workspace ? flow : flow.resume);
    clearContext({},false);
    if (mode!=="citizen") setMode("citizen",false);
    if (!visit.workspace) {
      if (sameFamily) {
        Object.assign(flow,{fid,verified,dossier,connectedId,manual:!!visit.manual,resume});
        directoryOptions(dossier,visit.selected);
        $("gateFamilyId").value=fid;
        $("gateIdentity").value=t("redacted");
      }
      render(); remember(); announceCurrentStepVoice();
      $("civicWorkspace").focus({preventScroll:true});
      requestAnimationFrame(()=>window.scrollTo({top:0,behavior:"instant"}));
    } else if (resume && resume.selectedId===visit.selected) {
      flow=resume; flow.progress=0; translateReplies();
      render(); $("civicQuery").focus({preventScroll:true}); announceCurrentStepVoice();
    } else {
      render(); restoreVisitFromServer(visit);
    }
  }
  document.addEventListener("DOMContentLoaded",() => {
    const visit=history.state?.civicVisit;
    $("citizenMode").onclick=() => { if (mode!=="citizen") setMode("citizen"); };
    $("operatorMode").onclick=() => { if (mode!=="operator") setMode("operator"); };
    $("listenNext").onclick=()=>speakGuidedPrompt(nextStepGuide(),true);
    $("gateSend").onclick=()=>run(startOtp);
    $("useSample").onclick=()=>{
      $("gateFamilyId").value="UP-FID-2026-410285"; message(); paintGate();
      $("gateSend").focus(); speakGuidedPrompt(t("getDemo"));
    };
    $("sessionExit").onclick=()=>$("gateSignOut").click();
    $("openChecklist").onclick=openChecklist;
    $("printChecklist").onclick=()=>{
      // Print only a fresh allow-list of public labels, including on browsers
      // that do not support :has() or printing from an open modal.
      const paper=el("section"); paper.id="checklistPaper";
      paper.append(el("h1",t("helpSlip")),el("h2",$("shareScheme").textContent));
      for (const box of $("shareItems").querySelectorAll("input:checked")) {
        paper.append(el("p","□  "+box.nextElementSibling.textContent));
      }
      const ready=$("shareItems").querySelector("p");
      if (ready) paper.append(el("p",ready.textContent));
      paper.append(el("strong",t("noFiling")));
      document.body.append(paper); document.body.classList.add("printing-checklist");
      window.print();
    };
    $("closeChecklist").onclick=()=>$("shareChecklist").close();
    window.addEventListener("afterprint",()=>{
      document.body.classList.remove("printing-checklist"); $("checklistPaper")?.remove();
    });
    $("shareChecklist").onclose=()=>{ document.body.classList.remove("printing-checklist"); $("checklistPaper")?.remove(); $("shareItems").replaceChildren(); $("shareScheme").textContent=""; };
    $("revealKey").onclick=()=>{
      if ($("historyKey").type==="text") { hideRecovery(); return; }
      $("historyKey").type="text"; $("revealKey").textContent=t("hideCode");
      $("revealKey").setAttribute("aria-pressed","true");
    };
    $("civicHistory").addEventListener("toggle",()=>{ if (!$("civicHistory").open) hideRecovery(); });
    document.addEventListener("visibilitychange",()=>{ if (document.hidden) hideRecovery(); });
    const connection=()=>{ $("networkAlert").hidden=navigator.onLine; };
    window.addEventListener("online",connection); window.addEventListener("offline",connection); connection();
    $("gateOtpForm").onsubmit=e=>{e.preventDefault(); run(challenge ? verifyOtp : startOtp);};
    $("gateFamilyId").oninput=()=>{
      if (challenge || pending) {
        const value=$("gateFamilyId").value;
        clearContext({requestedScheme:flow.requestedScheme}); $("gateFamilyId").value=value; render();
      } else { message(); paintGate(); }
    };
    for (const link of document.querySelectorAll("[data-profile]")) link.onclick=()=>{
      clearContext(); $("gateFamilyId").value="UP-FID-2026-"+link.dataset.profile;
      $("gateIdentity").value=t("redacted");
      render(); $("gateSend").focus();
    };
    $("gateMember").onchange=e=>{ closeGateway(); flow.selectedId=e.target.value; flow.manual=false; paintGate(); remember(); announceCurrentStepVoice(); };
    $("gateConnect").onclick=()=>launchGateway(false,true);
    $("gateSkip").onclick=()=>{ closeGateway(); flow.manual=true; paintGate(); remember(); message(()=>t("manual")); announceCurrentStepVoice(); };
    function openChat() {
      closeGateway();
      run(signal=>enterWorkspace(signal))?.then(()=>{
        if (flow.workspace && !$("gateResumeHint").hidden) {
          $("gateResumeHint").hidden=true;
          continueSavedChat();
        }
      });
    }
    $("gateContinue").onclick=openChat;
    $("gateResume").onclick=()=>{
      $("gateResumeHint").hidden=false;
      if (flow.verified) openChat();
      else $(challenge ? "gateOtp" : "gateFamilyId").focus();
    };
    $("chatContinue").onclick=()=>{
      $("civicHistory").open=true;
      $("historyCode").focus();
    };
    $("gateSignOut").onclick=()=>{
      clearContext(); render(); $("gateFamilyId").focus(); announceCurrentStepVoice();
      run(signal=>api("/api/auth/sandbox-signout",{},signal));
    };
    $("civicComposer").onsubmit=submitChat; $("civicMic").onclick=mic;
    $("newSavedChat").onclick=()=>switchChat("new");
    $("historySave").onclick=()=>run(signal=>historyAction("save",signal))?.then(done=>{
      if (done) { $("civicHistory").open=true; $("historyKey").focus(); }
    });
    $("historyResume").onsubmit=e=>{
      e.preventDefault();
      switchChat("resume",undefined,$("historyCode").value.trim());
    };
    $("historyDelete").onclick=()=>{if (window.confirm(t("historyConfirm"))) run(signal=>historyAction("delete",signal));};
    $("civicPolicy").onclick=openPolicySimulatorModal;
    $("documentLibrary").onclick=openDocuments;
    $("civicTrace").onclick=() => { $("civicTraceBody").replaceChildren(); drawTrace($("civicTraceBody")); $("civicTraceDialog").showModal(); };
    $("closeCivicTrace").onclick=() => $("civicTraceDialog").close();
    const rail=$("railBody"), toggle=$("railToggle");
    const collapse=value => {rail.hidden=value; toggle.setAttribute("aria-expanded",String(!value));};
    const media=matchMedia("(max-width:780px)"); collapse(media.matches);
    media.addEventListener("change",e => collapse(e.matches)); toggle.onclick=() => collapse(!rail.hidden);
    document.addEventListener("civic-language",localize);
    state.citizenGuidePrompt = citizenGuidePrompt;
    document.addEventListener("family-guidance",event=>{
      remember();
      const {familyId, schemeId} = typeof event.detail === "string" ? {familyId:event.detail} : event.detail;
      clearContext({requestedScheme:schemeId},false);
      setMode("citizen",false);
      $("gateFamilyId").value=familyId;
      paintGate(); remember(true);
      $("gateFamilyId").focus();
      window.scrollTo(0,0);
      if (/^UP-FID-\d{4}-\d{6}$/.test(familyId)) run(startOtp);
      else announceCurrentStepVoice();
    });
    localize(); setMode(visit?.mode==="citizen" ? "citizen":"operator",false);
    window.addEventListener("popstate",onCitizenHistory);
    if (mode==="citizen") restoreVisitFromServer(visit);
  });
})();
