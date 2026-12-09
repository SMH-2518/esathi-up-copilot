"use strict";
function filingFormUrl(schemeId, auditId) {
  return "/filing/"+encodeURIComponent(schemeId)+"?lang="+encodeURIComponent(state.targetLang)+"#"+encodeURIComponent(auditId);
}

// Each NDJSON message is a completed server milestone or the final audit response.
async function requestDocumentAudit(form, signal, onProgress) {
  const response=await fetch("/api/audit",{method:"POST",body:form,signal,headers:{Accept:"application/x-ndjson"}});
  if (!response.ok) throw new Error((await response.json().catch(()=>({}))).detail || "The document check failed.");
  if (!response.headers.get("content-type")?.includes("ndjson")) return response.json();
  const reader=response.body.getReader(), decoder=new TextDecoder();
  let buffer="";
  try {
    while (true) {
      const chunk=await reader.read();
      buffer+=decoder.decode(chunk.value,{stream:!chunk.done});
      const lines=buffer.split("\n"); buffer=lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const event=JSON.parse(line);
        if (event.error) throw new Error(event.error.message || event.error);
        if (event.result) return event.result;
        onProgress(event);
      }
      if (chunk.done) throw new Error("The connection ended before the check finished. Please retry.");
    }
  } finally { reader.releaseLock(); }
}

function displayAuditProgress(bar, label, event) {
  if (!bar) return;
  const keys={queued:"waitingAudit",preflight:"preflight",ocr:"ocr",rules:"rules",finish:"finishingAudit"};
  const text=CIVIC_COPY[keys[event.stage]]?.[CIVIC_LANGUAGES.indexOf(state.targetLang)] || event.stage;
  if (event.done) { bar.max=event.total; bar.value=event.done; }
  else bar.removeAttribute("value");
  label.textContent=text; bar.setAttribute("aria-label",text);
}

function configureDictation(rec, input, panel, button, onEnd, onError) {
  const prefix=input.value.trim(), transcript=panel.querySelector("output");
  rec.lang=({en:"en-IN",ur:"ur-IN"})[state.targetLang] || "hi-IN";
  rec.interimResults=true; rec.continuous=true; rec.maxAlternatives=1;
  rec.onstart=()=>{panel.hidden=false; panel.classList.remove("hidden"); button.setAttribute("aria-pressed","true"); transcript.textContent="";};
  rec.onresult=event=>{
    const words=Array.from(event.results, result=>result[0].transcript.trim()).filter(Boolean).join(" ");
    transcript.textContent=words; input.value=[prefix,words].filter(Boolean).join(" ").slice(0,input.maxLength>0 ? input.maxLength : undefined);
  };
  const finish=()=>{
    panel.hidden=true; transcript.textContent=""; button.setAttribute("aria-pressed","false"); onEnd();
  };
  rec.onerror=e=>{finish(); onError(e.error);}; rec.onend=finish;
}
