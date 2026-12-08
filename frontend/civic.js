/* Guided citizen workspace. All eligibility and document decisions come from the API. */
(() => {
  const $ = id => document.getElementById(id);
  const t = key => CIVIC_COPY[key]?.[CIVIC_LANGUAGES.indexOf(state.targetLang)] || UI_STRINGS[state.targetLang]?.[key] || CIVIC_COPY[key]?.[0] || key;
  const stages = ["familyStage", "memberStage", "consentStage", "schemeStage", "uploadStage"];
  const showcases = [
    ["881942", "Ram Prasad", "Lucknow"], ["410285", "Harihar Ram", "Varanasi"],
    ["614720", "Mahendra Singh Yadav", "Jhansi · PM-KISAN"], ["307925", "Jaunpur", "Statutory boundary cases"],
  ];
  const scopes = ["id_card", "caste_cert", "income_cert", "bank_passbook"];
  const fresh = () => ({ fid:"", family:null, member:null, preview:null, scopes:[], option:null,
    uploading:false, files:{}, result:null, links:null, turns:[], progress:0 });
  let flow = fresh(), mode = "citizen", controller = new AbortController(), pending = false, recognition;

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
  function message(text = "", error = false) {
    $("civicStatus").textContent = text;
    $("civicStatus").classList.toggle("error", error);
  }
  function announce(text, force = false) {
    if (!text) return;
    if (force && !state.voiceGuideEnabled && window.speechSynthesis) {
      stopGuidedSpeech();
      const speech = new SpeechSynthesisUtterance(text);
      speech.lang = ({en:"en-IN", ur:"ur-IN"})[state.targetLang] || "hi-IN";
      window.speechSynthesis.speak(speech);
    } else speakGuidedPrompt(text, text);
  }
  function card(title, description) {
    const section = el("section", null, "bot-card");
    const head = el("div", null, "bot-heading");
    const h = el("h3", title);
    h.tabIndex = -1;
    const read = button("", () => announce(section.innerText, true), "icon-button read-card");
    read.append($("voiceGuideToggleBtn").querySelector("svg").cloneNode(true));
    read.title = t("read");
    read.setAttribute("aria-label", t("read") + " · " + title);
    head.append(h, read);
    section.append(head);
    if (description) section.append(el("p", description));
    return section;
  }
  function options(label) {
    const group = el("fieldset", null, "civic-options");
    group.append(el("legend", label, "visually-hidden"));
    return group;
  }
  function choice(group, name, value, title, sub, selected, fn, type = "radio") {
    const label = el("label", null, "option-card");
    const input = el("input");
    input.type = type; input.name = name; input.value = value; input.checked = selected;
    input.addEventListener("change", () => fn(input.checked));
    const body = el("span");
    body.append(el("strong", title));
    if (sub) body.append(el("small", sub));
    label.append(input, body); group.append(label);
  }
  const eligible = () => [...(flow.preview?.track_a_fast_track || []), ...(flow.preview?.track_b_needs_upload || [])];
  const displayScheme = row => t(row.scheme_id) === row.scheme_id ? row.scheme_name : t(row.scheme_id);
  const step = () => flow.uploading ? 5 : flow.preview ? 4 : flow.member ? 3 : flow.family ? 2 : 1;
  function remember() {
    history.replaceState({...history.state, civicVisit:{ mode, fid:flow.fid, verified:!!flow.family,
      member:flow.member?.member_id, consented:!!flow.preview, scheme:flow.option?.scheme_id,
      uploading:flow.uploading, audit:flow.result?.audit_id }}, "");
  }
  function clearContext(keep = {}) {
    controller.abort(); controller = new AbortController(); pending = false;
    $("civicThread").removeAttribute("aria-busy");
    if (recognition) { recognition.onresult = null; recognition.abort(); recognition = null; }
    $("civicMic").setAttribute("aria-pressed","false");
    stopGuidedSpeech();
    state.lastVoicePromptEn = state.lastVoicePromptHi = "";
    resetVerificationState();
    $("civicQuery").value = "";
    $("civicTraceBody").replaceChildren(); $("civicTraceDialog").close();
    flow = {...fresh(), ...keep};
    message(); remember();
  }
  function selectFamily(fid) { clearContext({fid}); render(true); }
  function selectMember(member) { clearContext({fid:flow.fid, family:flow.family, member}); render(true); }
  async function api(path, body, signal = controller.signal) {
    const init = { signal, credentials:"same-origin", cache:"no-store" };
    if (body instanceof FormData) { init.method = "POST"; init.body = body; }
    else if (body) { init.method = "POST"; init.headers = {"Content-Type":"application/json"}; init.body = JSON.stringify(body); }
    const res = await fetch(path, init);
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : data.detail?.message || res.statusText);
    signal.throwIfAborted();
    return data;
  }
  function run(task) {
    if (pending) return;
    const signal = controller.signal;
    pending = true; message(t("wait")); $("civicThread").setAttribute("aria-busy","true");
    Promise.resolve().then(() => task(signal)).then(() => {
      if (!signal.aborted) { message(); remember(); render(true); }
    }).catch(err => { if (!signal.aborted) { render(); message(err.message, true); } })
      .finally(() => { if (!signal.aborted) { pending = false; $("civicThread").removeAttribute("aria-busy"); } });
  }
  function subject() { return {family_id:flow.fid, member_id:flow.member.member_id, consent_granted:true}; }
  function familyCard() {
    const node = card(t("welcome"), t("chooseFamily"));
    const group = options(t("familyStage"));
    showcases.forEach(([id, name, location]) => {
      const fid = "UP-FID-2026-" + id;
      choice(group,"household",fid,name,location + " · " + fid,flow.fid === fid,() => selectFamily(fid));
    });
    const form = el("form", null, "manual-id");
    const label = el("label", t("manual")), input = el("input");
    input.required = true; input.maxLength = 80; input.placeholder = "UP-FID-2026-…";
    const submit = el("button",t("use"),"civic-secondary"); submit.type="submit";
    form.addEventListener("submit", e => { e.preventDefault(); if (input.value.trim()) selectFamily(input.value.trim().toUpperCase()); });
    label.append(input); form.append(label, submit); node.append(group, form);
    return node;
  }
  function otpCard() {
    const node = card(t("otp") + " · " + t("sandbox"), flow.fid + " — " + t("otpNote"));
    node.append(button(t("verify"), () => run(async signal => {
      flow.family = (await api("/api/family/"+encodeURIComponent(flow.fid), null, signal)).data;
      announce(t("verified")+" · "+flow.family.household_head+" · "+flow.family.members.length+" · "+flow.family.total_benefit_unlocked_formatted);
    }),"civic-primary"));
    return node;
  }
  function memberCard() {
    const node = card(t("who"), flow.family.household_head+" · "+flow.family.district);
    const group = options(t("memberStage"));
    flow.family.members.forEach(m => choice(group,"member",m.member_id,m.name,
      m.relationship+" · "+m.age+" "+t("years")+" · [Aadhaar Redacted] · "+m.eligible_schemes.length+" "+t("schemes"),
      false,() => selectMember(m)));
    node.append(group); return node;
  }
  function consentCard() {
    const node = card(t("consent")+" · "+t("sandbox"), "OAuth 2.0 + PKCE · "+t("consentNote"));
    const group = options(t("consentStage"));
    scopes.forEach(s => choice(group,"scope",s,t(s),"",flow.scopes.includes(s),checked => {
      flow.scopes = checked ? [...flow.scopes,s] : flow.scopes.filter(v => v !== s);
    },"checkbox"));
    node.append(group,button(t("authorize"),() => run(async signal => {
      flow.preview = await api("/api/copilot/digilocker-preview",{...subject(),consented_docs:flow.scopes},signal);
      announce(t("results")+" · "+eligible().length+" "+t("schemes"));
    }),"civic-primary"));
    return node;
  }
  function missingLabel(row, id) {
    const slot = state.schemesList.find(s => s.scheme_id === row.scheme_id)?.document_slots.find(s => s.slot_id === id);
    const detail = row.missing_details?.find(s => s.slot_id === id);
    const label = slot ? documentLabel(slot) : detail?.label || t(id);
    return detail?.action === "renew_and_upload" ? label+" ("+t("renew")+")" : label;
  }
  function schemeCard() {
    const node = card(t("results"), flow.member.name);
    for (const [key, label] of [["track_a_fast_track","trackA"], ["track_b_needs_upload","trackB"]]) {
      node.append(el("h4",t(label)));
      const group = options(t(label));
      for (const row of flow.preview[key]) {
        choice(group,"scheme",row.scheme_id,displayScheme(row),row.missing_slots.map(id => missingLabel(row,id)).join(" · "),
          flow.option?.scheme_id === row.scheme_id,() => {
            clearContext({fid:flow.fid,family:flow.family,member:flow.member,preview:flow.preview,scopes:flow.scopes,option:row});
            render(); document.querySelector('[name="scheme"]:checked')?.focus({preventScroll:true});
          });
      }
      node.append(flow.preview[key].length ? group : el("p",t("empty")));
    }
    if (flow.preview.blocked_statutory.length) {
      const blocked = el("div",null,"status-block"); blocked.append(el("strong",t("blocked")));
      flow.preview.blocked_statutory.forEach(r => blocked.append(el("p",r.reason)));
      node.append(blocked);
    }
    if (flow.option && !flow.uploading && !flow.result) {
      if (flow.option.missing_slots.length) node.append(button(t("proceed"),() => { flow.uploading=true; remember(); render(true); },"civic-primary"));
      else node.append(button(t("generate"),() => run(async signal => {
        flow.result = await api("/api/copilot/fast-track-pack",{...subject(),scheme_id:flow.option.scheme_id},signal);
        await getLinks(signal); announce(t("ready"));
      }),"civic-primary"));
    }
    return node;
  }
  async function getLinks(signal) {
    flow.links = await api("/api/copilot/pack-links/"+encodeURIComponent(flow.result.audit_id),null,signal);
  }
  async function auditFiles(files, signal, specimen = false) {
    const packet = new FormData();
    for (const [id, file] of Object.entries(files)) {
      const image = specimen ? file : await compressImageBeforeUpload(file,1600,450);
      signal.throwIfAborted(); packet.append("slot_"+id,image,file.name);
    }
    for (const [key,value] of Object.entries({family_id:flow.fid,guided_member_id:flow.member.member_id,
      scheme_id:flow.option.scheme_id,target_lang:state.targetLang})) packet.append(key,value);
    flow.result=null; flow.links=null; flow.progress=1; render(); remember();
    const timer = setInterval(() => { if (!signal.aborted && flow.progress<4) { flow.progress++; paintProgress(); } },1000);
    try {
      flow.result=await api("/api/audit",packet,signal);
      if (flow.result.audit_result.overall_status==="APPLICATION_READY") await getLinks(signal);
      announce(outcomeSpeech());
    } finally { clearInterval(timer); if (!signal.aborted) flow.progress=0; }
  }
  function paintProgress() {
    document.querySelectorAll("#guidedProgress li").forEach((li,i) => {
      if (i+1 === flow.progress) li.setAttribute("aria-current","step"); else li.removeAttribute("aria-current");
    });
  }
  function uploader() {
    const node=card(t("upload"),displayScheme(flow.option));
    const form=el("form");
    for (const id of flow.option.missing_slots) {
      const label=el("label",missingLabel(flow.option,id),"upload-slot"), input=el("input");
      input.type="file"; input.accept="image/jpeg,image/png,image/webp"; input.required=!flow.files[id];
      input.addEventListener("change",() => {
        if (input.files[0]) flow.files[id]=input.files[0]; else delete flow.files[id];
        input.required=!flow.files[id];
        if (flow.result) { flow.result=null; flow.links=null; remember(); render(); }
      });
      label.append(input); if (flow.files[id]) label.append(el("small",flow.files[id].name)); form.append(label);
    }
    const submit=el("button",t("audit"),"civic-primary"); submit.type="submit";
    form.append(submit); form.addEventListener("submit",e => { e.preventDefault(); run(signal => auditFiles(flow.files,signal)); });
    node.append(form,el("h4",t("specimens")));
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
        signal.throwIfAborted(); await auditFiles(files,signal,true);
      }));
      btn.disabled=preset.familyId!==flow.fid || preset.memberName!==flow.member.name || preset.schemeId!==flow.option.scheme_id;
      btn.title=preset.memberName+" · "+preset.schemeName; presets.append(btn);
    }
    node.append(presets);
    if (flow.progress) {
      const steps=el("ol",null,"audit-progress"); steps.id="guidedProgress";
      ["preflight","mask","ocr","rules"].forEach(key => steps.append(el("li",t(key))));
      node.append(steps);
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
  function outcomeSpeech() {
    const audit=flow.result.audit_result || flow.result;
    const failure=audit.document_checks?.find(c => !c.passed);
    return audit.overall_status==="APPLICATION_READY" ? t("ready") : t("reject")+" · "+(failure?.fix_localized || failure?.fix_en || audit.summary_message_en);
  }
  function resultCard() {
    const r=flow.result, audit=r.audit_result || r, ready=audit.overall_status==="APPLICATION_READY";
    const node=card(t(ready ? "ready":"reject"), flow.member.name+" · "+displayScheme(flow.option)+" · "+audit.readiness_score+"/100");
    const proof=el("div",null,"civic-proof"), table=el("table");
    table.append(el("caption",t("matrix")));
    for (const row of audit.consistency_matrix || []) {
      const tr=el("tr"), th=el("th",row.criterion); th.scope="row";
      tr.append(th,el("td",[row.source_a,row.source_b].filter(Boolean).join(" / ")),el("td",row.status),el("td",row.detail)); table.append(tr);
    }
    proof.append(table); node.append(proof);
    if (!ready) {
      const fix=el("div",null,"status-block");
      fix.append(el("strong",t("fixes")));
      const failures=(audit.document_checks || []).filter(c => !c.passed);
      failures.forEach(c => fix.append(el("p",[c.rule_id,c.message_localized || c.message_en,c.fix_localized || c.fix_en,c.remediation?.where].filter(Boolean).join(" · "))));
      const scheme=audit.scheme_matches?.find(s => s.scheme_id===flow.option.scheme_id);
      (scheme?.failed_rules || []).forEach(reason => fix.append(el("p",reason)));
      for (const [id,sm] of Object.entries(r.preprocessor_metrics?.slot_metrics || {})) {
        if (sm.is_blurry && sm.blur_heatmap_b64) fix.append(el("h4",t("heat")+" · "+id),image(sm.blur_heatmap_b64,t("heat")+" · "+id));
      }
      if (!r.preprocessor_metrics) failures.filter(c => c.blur_heatmap_b64).forEach(c => fix.append(image(c.blur_heatmap_b64,t("heat"))));
      const slip=buildHindiFixSlipText(audit,flow.member.name,displayScheme(flow.option));
      const details=el("details"); details.append(el("summary",t("slip")),el("pre",slip));
      const actions=el("div",null,"civic-actions"); actions.append(button(t("copy"),async () => {
        try { await navigator.clipboard.writeText(slip); message(t("copied")); } catch { details.open=true; }
      }),button(t("print"),() => printHindiFixSlip(slip)));
      fix.append(details,actions); node.append(fix);
    }
    const trace=el("details"); trace.append(el("summary",t("edge"))); drawTrace(trace); node.append(trace);
    if (ready && flow.links) {
      const links=el("div",null,"civic-actions");
      for (const key of ["application","portal_pack","receipt","verify"]) {
        const a=el("a",t(key==="verify" ? "signed":key),"civic-secondary");
        a.href=flow.links[key]; a.target="_blank"; a.rel="noopener"; links.append(a);
      }
      node.append(links,image(flow.links.qr,t("signed"),"pack-qr"));
    } else if (ready) node.append(button(t("generate"),() => run(getLinks)));
    return node;
  }
  function render(focus = false) {
    const stage=step(); const rail=$("civicStages"); rail.replaceChildren();
    stages.forEach((key,i) => {
      const li=el("li"); if (i+1===stage) li.setAttribute("aria-current","step"); else if (i+1<stage) li.className="stage-done";
      li.append(el("span",i+1<stage ? "✓" : String(i+1),"stage-number"),el("span",t(key))); rail.append(li);
    });
    $("benefitAmount").textContent=flow.family?.total_benefit_unlocked_formatted || "—";
    $("benefitNote").textContent=t(flow.family ? "estimate":"afterOtp");
    const thread=$("civicThread"), nodes=[];
    if (!flow.fid) nodes.push(familyCard());
    else {
      const summary=el("div",null,"civic-actions");
      summary.append(el("strong",flow.family?.household_head || flow.fid),button(t("changeFamily"),() => selectFamily("")));
      if (flow.member) summary.append(el("strong",flow.member.name),button(t("changeMember"),() => selectMember(null)));
      if (flow.preview) summary.append(button(t("changeConsent"),() => {
        clearContext({fid:flow.fid,family:flow.family,member:flow.member,scopes:[...flow.scopes]}); render(true);
      }));
      nodes.push(summary);
      if (!flow.family) nodes.push(otpCard());
      else if (!flow.member) nodes.push(memberCard());
      else if (!flow.preview) nodes.push(consentCard());
      else {
        nodes.push(schemeCard());
        if (flow.uploading) nodes.push(uploader());
        if (flow.result) nodes.push(resultCard());
      }
    }
    for (const turn of flow.turns) {
      const turnNode=turn.role==="user" ? el("p",turn.content,"user-turn") : card(t("assistant"),turn.content);
      if (turn.action && turn.action!=="none") turnNode.append(button(t(({select_member:"memberStage",open_uploader:"upload",show_fast_track:"trackA"})[turn.action]),() => followHint(turn.action)));
      nodes.push(turnNode);
    }
    const pos=thread.scrollTop; thread.replaceChildren(...nodes); thread.scrollTop=pos; paintProgress();
    if (focus) {
      const last=nodes.at(-1); const heading=last?.querySelector("h3");
      if (heading) heading.focus({preventScroll:true});
      if (last) thread.scrollTop+=last.getBoundingClientRect().top-thread.getBoundingClientRect().top-12;
    }
  }
  function followHint(action) {
    if (action==="select_member" && flow.family) { selectMember(null); return; }
    if (action==="open_uploader" && flow.option?.missing_slots.length) { flow.uploading=true; remember(); }
    render();
    const groups=$("civicThread").querySelectorAll(".bot-card");
    const title=[...groups].find(g => g.querySelector('input[type="file"]') && action==="open_uploader")
      || [...groups].find(g => g.querySelector("fieldset, #guidedProgress")) || groups[0];
    title?.querySelector("h3")?.focus();
  }
  function submitChat(e) {
    e.preventDefault();
    const input=$("civicQuery"), query=input.value.trim();
    if (!query || pending) return;
    const history=flow.turns.slice(-6).map(({role,content}) => ({role,content}));
    flow.turns.push({role:"user",content:query}); input.value=""; render(true);
    run(async signal => {
      const data=await api("/api/chat",{query,conversation_history:history,target_lang:state.targetLang,
        scheme_id:flow.option?.scheme_id, copilot_context:{family_id:flow.fid || null,active_member:flow.member?.member_id,
          digilocker_connected:!!flow.preview,track_a_ids:(flow.preview?.track_a_fast_track || []).map(r => r.scheme_id),
          track_b_ids:(flow.preview?.track_b_needs_upload || []).map(r => r.scheme_id),
          latest_audit_status:(flow.result?.audit_result || flow.result)?.overall_status || null}},signal);
      flow.turns.push({role:"assistant",content:data.reply,action:data.suggested_action}); announce(data.reply);
    });
  }
  function mic() {
    const Recognizer=window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognizer) { message(t("noMic")); return; }
    if (recognition) { recognition.stop(); return; }
    const rec=new Recognizer(), signal=controller.signal; recognition=rec;
    rec.lang=({en:"en-IN",ur:"ur-IN"})[state.targetLang] || "hi-IN";
    rec.onresult=e => { if (!signal.aborted) { $("civicQuery").value=e.results[0][0].transcript; $("civicQuery").focus(); } };
    rec.onerror=e => { if (!signal.aborted) message(e.error,true); };
    rec.onend=() => { if (recognition===rec) { recognition=null; $("civicMic").setAttribute("aria-pressed","false"); } };
    try { rec.start(); $("civicMic").setAttribute("aria-pressed","true"); } catch (err) { recognition=null; message(err.message,true); }
  }
  function setMode(next, reset = true) {
    if (reset) {
      clearContext();
      state.familyId=""; state.familyData=null; state.selectedMember=null; state.isDirectMode=false;
      state.selectedSchemeId=""; state.selectedSchemeName=""; $("familyIdInput").value="";
      $("householdDisplayArea").classList.add("hidden"); $("familyVerifiedBanner").classList.add("hidden");
      $("membersTableBody").replaceChildren(); toggleSathiPopover(false); toggleDrawer(false);
      $("applicantBannerName").textContent="—"; $("directModeSelectors").classList.add("hidden"); switchStep(1);
    }
    mode=next; document.body.dataset.workspace=mode;
    const citizen=mode==="citizen";
    $("civicWorkspace").hidden=!citizen; $("citizenContentContainer").hidden=citizen;
    $("citizenMode").setAttribute("aria-pressed",String(citizen)); $("operatorMode").setAttribute("aria-pressed",String(!citizen));
    $("civicSkip").href=citizen ? "#civicWorkspace" : "#citizenContentContainer";
    if (reset) { remember(); $(citizen ? "civicWorkspace":"citizenContentContainer").focus({preventScroll:true}); }
    render();
  }
  function localize() {
    document.querySelectorAll("[data-civic]").forEach(n => { n.textContent=t(n.dataset.civic); });
    $("civicQuery").placeholder=t("ask")+"…"; $("civicMic").setAttribute("aria-label",t("speak")); render();
  }
  document.addEventListener("DOMContentLoaded",() => {
    const visit=history.state?.civicVisit;
    $("citizenMode").onclick=() => { if (mode!=="citizen") setMode("citizen"); };
    $("operatorMode").onclick=() => { if (mode!=="operator") setMode("operator"); };
    $("civicComposer").onsubmit=submitChat; $("civicMic").onclick=mic;
    $("civicPolicy").onclick=openPolicySimulatorModal;
    $("civicTrace").onclick=() => { $("civicTraceBody").replaceChildren(); drawTrace($("civicTraceBody")); $("civicTraceDialog").showModal(); };
    $("closeCivicTrace").onclick=() => $("civicTraceDialog").close();
    const rail=$("railBody"), toggle=$("railToggle");
    const collapse=value => {rail.hidden=value; toggle.setAttribute("aria-expanded",String(!value));};
    const media=matchMedia("(max-width:780px)"); collapse(media.matches);
    media.addEventListener("change",e => collapse(e.matches)); toggle.onclick=() => collapse(!rail.hidden);
    document.addEventListener("civic-language",localize);
    $("voiceGuideToggleBtn").addEventListener("click",() => {if (mode==="citizen" && state.voiceGuideEnabled) announce($("civicThread").querySelector(".bot-card:last-of-type")?.innerText || t("welcome"));});
    localize(); setMode(visit?.mode==="operator" ? "operator":"citizen",false);
    const fitWorkspace=() => {
      if (mode==="citizen") {
        const top=document.querySelector(".civic-chat").getBoundingClientRect().top + window.scrollY;
        $("civicWorkspace").style.setProperty("--chat-top",Math.ceil(top)+"px");
      }
    };
    const sizes=new ResizeObserver(fitWorkspace);
    for (const node of document.querySelectorAll(".gigw-utility-bar,.up-masthead,.workspace-nav,.civic-intro,.civic-rail")) sizes.observe(node);
    fitWorkspace();
    if (mode==="citizen" && visit?.fid) {
      flow.fid=visit.fid; render();
      if (visit.verified) run(async signal => {
        flow.family=(await api("/api/family/"+encodeURIComponent(flow.fid),null,signal)).data;
        flow.member=flow.family.members.find(m => m.member_id===visit.member) || null;
        if (flow.member && visit.consented) {
          const query=new URLSearchParams({family_id:flow.fid,member_id:flow.member.member_id});
          flow.preview=await api("/api/copilot/consent-preview?"+query,null,signal);
          flow.scopes=flow.preview.digilocker_layer.consented_docs;
          flow.option=eligible().find(r => r.scheme_id===visit.scheme) || null;
          flow.uploading=!!(visit.uploading && flow.option?.missing_slots.length);
          if (visit.audit && flow.option) {
            flow.result={...await api("/api/audit/resume",{audit_id:visit.audit},signal),audit_id:visit.audit};
            if (flow.result.audit_result.overall_status==="APPLICATION_READY") await getLinks(signal);
          }
        }
      });
    }
  });
})();
