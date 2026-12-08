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
  const digital = purpose === "digilocker";
  const title = digital ? pick("DigiLocker consent","डिजिलॉकर सहमति","डिजिलॉकर मंजूरी","डिजिलॉकर सहमति","ڈیجی لاکر رضامندی")
    : pick("Verify your household","परिवार की जाँच","परिवार के जाँच","परिवार की जाँच","گھرانے کی تصدیق");
  document.title = title;
  if (digital) {
    const header = $("gatewayHeader");
    header.classList.add("locker");
    header.replaceChildren($("lockerHeader").content.cloneNode(true));
    $("sandboxLabel").textContent = pick("Sandbox demo","परीक्षण डेमो","डेमो","डेमो","آزمائشی ڈیمو");
  } else {
    $("gatewayBrand").textContent = pick("e-Sathi · Uttar Pradesh","ई-साथी · उत्तर प्रदेश","ई-साथी · उत्तर प्रदेश","ई-साथी · उत्तर प्रदेश","ای ساتھی · اتر پردیش");
    $("sandboxLabel").textContent = pick("Sandbox demonstration","परीक्षण डेमो","डेमो","डेमो","آزمائشی ڈیمو");
  }
  $("gatewayTitle").textContent = title;
  $("intro").textContent = digital ? pick("Choose which demo records e-Sathi may read for this member. You can cancel and use paper documents instead.",
    "चुनें कि ई-साथी इस सदस्य के कौन से डेमो रिकॉर्ड पढ़ सकता है। आप रद्द करके अपने कागज़ भी अपलोड कर सकते हैं।",
    "ए सदस्य के कवन डेमो कागज ई-साथी पढ़ सकेला, रउआ चुनीं। चाहीं त रद्द करके कागज चढ़ाईं।","ई-साथी ई सदस्य के कउन डेमो कागज पढ़ि सकत है, आप चुनौ। चाहैं त रद्द करके कागज चढ़ावौ।",
    "طے کریں کہ ای ساتھی اس فرد کے کون سے آزمائشی ریکارڈ پڑھ سکتا ہے۔ آپ منسوخ کرکے کاغذات بھی اپ لوڈ کر سکتے ہیں۔")
    : pick("Allow e-Sathi to read your demo household roster so it can find the right family member.","ई-साथी को डेमो परिवार सूची पढ़ने की अनुमति दें ताकि सही सदस्य ढूँढा जा सके।",
      "सही सदस्य खोजे खातिर ई-साथी के डेमो परिवार सूची पढ़े के मंजूरी दीं।","सही सदस्य खोजै खातिर ई-साथी का डेमो परिवार सूची पढ़ै की मंजूरी देव।","درست فرد تلاش کرنے کے لیے ای ساتھی کو آزمائشی گھریلو فہرست پڑھنے کی اجازت دیں۔");
  $("familyCaption").textContent=pick("Sandbox Family ID","डेमो परिवार आईडी","डेमो परिवार आईडी","डेमो परिवार आईडी","ڈیمو فیملی آئی ڈی");
  $("otpHeading").textContent=pick("Enter the demo code","डेमो कोड दर्ज करें","डेमो कोड डालीं","डेमो कोड भरौ","ڈیمو کوڈ درج کریں");
  $("otpLabel").textContent=pick("Mobile OTP","मोबाइल ओटीपी","मोबाइल ओटीपी","मोबाइल ओटीपी","موبائل او ٹی پی");
  $("hint").textContent=pick("Demo code: 482910. No SMS is sent.","डेमो कोड: 482910। एसएमएस नहीं भेजा जाता।","डेमो कोड: 482910। एसएमएस ना जाला।","डेमो कोड: 482910। एसएमएस नाहीं जात।","ڈیمو کوڈ: 482910۔ ایس ایم ایس نہیں بھیجا جاتا۔");
  $("scopeHeading").textContent=pick("Which records may e-Sathi read?","ई-साथी कौन से रिकॉर्ड पढ़ सकता है?","ई-साथी कवन कागज पढ़ सकेला?","ई-साथी कउन कागज पढ़ि सकत है?","ای ساتھی کون سے ریکارڈ پڑھ سکتا ہے؟");
  $("subject").textContent = [args.get("member_name") || member,family].filter(Boolean).join(" · ");
  $("familyLabel").hidden = Boolean(family);
  $("familyInput").required = !family;
  $("approve").textContent=pick("Share selected records","चुने हुए रिकॉर्ड साझा करें","चुनल कागज साझा करीं","चुने कागज साझा करौ","منتخب ریکارڈ شیئر کریں");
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
    if (!res.ok) {
      const data=await res.json().catch(()=>({}));
      throw new Error(consentErrorMessage(res.status,typeof data.detail==="string" ? data.detail : "",language));
    }
    return res.json();
  }
  const b64 = bytes => btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
  function finish(data) {
    if (target) {
      target.postMessage({...data, request_id:args.get("request_id"), purpose, member_id:member},window.location.origin);
      if (window.opener) window.close();
    }
    $("gateway").hidden = true;
    $("notice").textContent = data.authorized ? pick("Sandbox authorization complete.","डेमो सत्यापन पूरा हुआ।","डेमो जाँच पूरा भइल।","डेमो जाँच पूरी भई।","ڈیمو تصدیق مکمل ہو گئی۔") : pick("Authorization cancelled.","सहमति रद्द हुई।","मंजूरी रद्द भइल।","मंजूरी रद्द भई।","اجازت منسوخ ہو گئی۔");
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
    } catch(err) { $("notice").textContent=err instanceof TypeError ? consentErrorMessage(0,"",language) : err.message; }
    finally { $("approve").disabled=false; }
  };
})();
