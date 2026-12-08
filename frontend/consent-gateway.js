"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const args = new URLSearchParams(location.hash.slice(1));
  const family = args.get("family_id"), member = args.get("member_id") || null;
  const purpose = args.get("purpose") === "digilocker" ? "digilocker" : "family_otp";
  const target = window.opener || (window.parent !== window ? window.parent : null);
  const language = args.get("lang") || "en";
  const langs = ["en","hi","bho","awa","ur"];
  const pick = (...values) => values[langs.indexOf(language)] || values[0];
  const labels = {
    family_roster:pick("Family Roster & Masked ID","परिवार सूची और छिपी पहचान","परिवार सूची आ ढँकल पहचान","परिवार सूची अउर ढकी पहचान","گھرانے کی فہرست اور پوشیدہ شناخت"),
    id_card:pick("Identity e-KYC","पहचान ई-केवाईसी","पहचान ई-केवाईसी","पहचान ई-केवाईसी","شناختی ای کے وائی سی"),
    caste_cert:pick("e-District Caste Certificate","ई-डिस्ट्रिक्ट जाति प्रमाणपत्र","ई-डिस्ट्रिक्ट जाति प्रमाणपत्र","ई-डिस्ट्रिक्ट जाति प्रमाणपत्र","ای ڈسٹرکٹ ذات کی سند"),
    income_cert:pick("e-District Income Certificate","ई-डिस्ट्रिक्ट आय प्रमाणपत्र","ई-डिस्ट्रिक्ट आय प्रमाणपत्र","ई-डिस्ट्रिक्ट आय प्रमाणपत्र","ای ڈسٹرکٹ آمدنی کی سند"),
    bank_passbook:pick("Bank-issued digital passbook","बैंक की डिजिटल पासबुक","बैंक के डिजिटल पासबुक","बैंक की डिजिटल पासबुक","بینک کی ڈیجیٹل پاس بک")
  };
  document.documentElement.lang = language;
  document.documentElement.dir = language === "ur" ? "rtl" : "ltr";
  $("subject").textContent = [family,member].filter(Boolean).join(" · ");
  $("familyLabel").hidden = Boolean(family);
  $("familyInput").required = !family;
  $("approve").textContent=pick("Authorize & Return to eSathi","सहमति दें और ई-साथी पर लौटें","मंजूरी दीं आ ई-साथी पर लवटीं","मंजूरी देव अउर ई-साथी पर लौटौ","اجازت دیں اور ای ساتھی پر واپس جائیں");
  $("deny").textContent=pick("Deny","मना करें","मना करीं","मना करौ","انکار کریں");
  const docIds = purpose === "family_otp" ? ["family_roster"] : ["id_card","caste_cert","income_cert","bank_passbook"];
  for (const id of docIds) {
    const label = document.createElement("label"), input = document.createElement("input");
    input.type = "checkbox"; input.value = id;
    label.append(input, document.createTextNode(" " + labels[id])); $("scopes").append(label);
  }
  async function post(endpoint, body) {
    const res = await fetch("/api/auth/"+endpoint, {method:"POST", credentials:"same-origin", cache:"no-store",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail==="string" ? data.detail : "Check your authorization details.");
    return data;
  }
  const b64 = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
  function finish(data) {
    if (target) {
      target.postMessage({...data, request_id:args.get("request_id"), purpose, member_id:member},window.location.origin);
      if (window.opener) window.close();
    }
    $("gateway").hidden = true;
    $("notice").textContent = data.authorized ? "Sandbox authorization complete." : "Authorization cancelled.";
  }
  let cancelled = false;
  $("deny").onclick = () => {cancelled=true;finish({type:"ESATHI_AUTH_DENIED",authorized:false});};
  $("gateway").onsubmit = async event => {
    event.preventDefault();
    const docs = [...$("scopes").querySelectorAll("input:checked")].map(input => input.value);
    if (!docs.length) { $("notice").textContent=pick("Select at least one record.","कम से कम एक रिकॉर्ड चुनें।","एक ठो कागज चुनीं।","एक कागज चुनौ।","کم از کم ایک ریکارڈ منتخب کریں۔");return; }
    const fid = family || $("familyInput").value.trim().toUpperCase();
    $("approve").disabled=true; $("notice").textContent="";
    try {
      const verifier=b64(crypto.getRandomValues(new Uint8Array(32)));
      const challenge=b64(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(verifier)));
      const init=await post("sandbox-init",{family_id:fid,member_id:member,purpose,code_challenge:challenge});
      if(cancelled)return;
      const code=await post("sandbox-init",{state:init.state,challenge_nonce:init.challenge_nonce,otp:$("otp").value,consented_docs:docs});
      if(cancelled)return;
      const exchanged=await post("sandbox-exchange",{state:init.state,auth_code:code.auth_code,family_id:fid,consented_docs:docs,code_verifier:verifier});
      if(!cancelled)finish({type:"ESATHI_AUTH_COMPLETE",authorized:true,family_id:fid,consent_token:exchanged.consent_token,consented_docs:exchanged.verified_scopes});
    } catch(err) { $("notice").textContent=err.message; }
    finally { $("approve").disabled=false; }
  };
})();
