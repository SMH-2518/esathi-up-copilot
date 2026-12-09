"use strict";
(async () => {
  const get=id=>document.getElementById(id);
  const langs=["hi","bho","awa","ur"];
  const lang=new URLSearchParams(location.search).get("lang");
  const locale=langs.indexOf(lang);
  const copy={
    brand:["उत्तर प्रदेश नागरिक सेवाएँ","उत्तर प्रदेश नागरिक सेवा","उत्तर प्रदेश नागरिक सेवा","اتر پردیش شہری خدمات"],
    demo:["अभ्यास आवेदन","अभ्यास आवेदन","अभ्यास आवेदन","مشق کی درخواست"],
    intro:["अपने दस्तावेज़ों से भरी जानकारी जाँचें। यहाँ अभ्यास करें और असली आवेदन के लिए विभाग की वेबसाइट खोलें।","कागज से भरल जानकारी जाँच लीं। इहाँ अभ्यास करीं आ असली आवेदन खातिर विभाग के वेबसाइट खोलीं।","कागज से भरी जानकारी जाँचि ल्या। हियाँ अभ्यास करौ अउर असली आवेदन खातिर विभाग की वेबसाइट खोलौ।","اپنے کاغذات سے بھری معلومات دیکھیں۔ یہاں مشق کریں اور اصل درخواست کے لیے محکمے کی ویب سائٹ کھولیں۔"],
    confirm:["जानकारी की पुष्टि करें","जानकारी पक्की करीं","जानकारी पक्की करौ","معلومات کی تصدیق کریں"],
    consent:["मैंने जानकारी जाँच ली है और अभ्यास आवेदन जमा करना चाहता/चाहती हूँ।","हम जानकारी देख लेले बानी आ अभ्यास आवेदन जमा करे चाहत बानी।","हम जानकारी देखि लिहेन अउर अभ्यास आवेदन जमा करै चाहित हई।","میں نے معلومات دیکھ لی ہیں اور مشق کی درخواست جمع کرنا چاہتا یا چاہتی ہوں۔"],
    submit:["अभ्यास आवेदन जमा करें","अभ्यास आवेदन जमा करीं","अभ्यास आवेदन जमा करौ","مشق کی درخواست جمع کریں"],
    received:["अभ्यास आवेदन जमा हो गया","अभ्यास आवेदन जमा हो गइल","अभ्यास आवेदन जमा होइ गवा","مشق کی درخواست جمع ہو گئی"],
    ref:["आपका अभ्यास क्रमांक","रउआ के अभ्यास नंबर","आपक अभ्यास नंबर","آپ کا مشقی حوالہ نمبر"],
    next:["सरकारी आवेदन के लिए अपना आवेदन पैक लेकर विभाग के पोर्टल पर जाएँ।","सरकारी आवेदन खातिर अपना कागज लेके विभाग के पोर्टल पर जाईं।","सरकारी आवेदन खातिर आपन कागज लइके विभाग के पोर्टल पर जावौ।","سرکاری درخواست کے لیے اپنے کاغذات کے ساتھ محکمے کے پورٹل پر جائیں۔"],
    department:["विभाग में आगे बढ़ें","विभाग में आगे बढ़ीं","विभाग मा आगे बढ़ौ","محکمے میں آگے بڑھیں"],
    portal:["सरकारी पोर्टल खोलें ↗","सरकारी पोर्टल खोलीं ↗","सरकारी पोर्टल खोलौ ↗","سرکاری پورٹل کھولیں ↗"],
    optional:["अभ्यास के लिए भरें (वैकल्पिक)","अभ्यास खातिर भरीं (मन होखे त)","अभ्यास खातिर भरौ (चाहौ तौ)","مشق کے لیے درج کریں (اختیاری)"],
    missing:["विभाग के पोर्टल पर भरें","विभाग के पोर्टल पर भरीं","विभाग के पोर्टल पर भरौ","محکمے کے پورٹل پر مکمل کریں"]
  };
  if (locale >= 0) {
    document.documentElement.lang=lang;
    document.documentElement.dir=lang==="ur" ? "rtl" : "ltr";
    for (const node of document.querySelectorAll("[data-copy]")) node.textContent=copy[node.dataset.copy][locale];
  }
  const id=location.hash.slice(1);
  const endpoint="/api/filing/"+encodeURIComponent(id);
  const request=async options=>{
    const res=await fetch(endpoint,{cache:"no-store",credentials:"same-origin",...options});
    if (!res.ok) throw new Error(res.status===403 ? "Verify your household in e-Sathi and reopen this form." :
      res.status===400 ? "This form has expired. Run the audit again." : "The form could not be opened. Check the audit and try again.");
    return res.json();
  };
  function receipt(ref) {
    get("application").hidden=true; get("reference").textContent=ref;
    get("receipt").hidden=false; get("receipt").focus();
  }
  try {
    if (!/^[\da-f-]{36}$/i.test(id)) throw new Error("Open this page from a completed e-Sathi audit.");
    const data=await request();
    if (decodeURIComponent(location.pathname.split("/").pop())!==data.scheme_id) throw new Error("Reopen the matching scheme form from your audit.");
    document.body.dataset.service=data.scheme_id;
    document.title=data.scheme+" · e-Sathi"; get("scheme").textContent=data.scheme;
    get("department").textContent=data.department; get("notice").textContent="";
    for (const section of data.sections) {
      const box=document.createElement("section"), heading=document.createElement("h2"), fields=document.createElement("div");
      heading.textContent=section.title; fields.className="fields";
      for (const entry of section.fields) {
        const label=document.createElement("label"), input=document.createElement("input");
        label.textContent=entry.label; input.readOnly=!entry.editable;
        input.name=entry.key; input.maxLength=120; input.autocomplete="off";
        input.value=entry.value ?? ""; input.dir="auto";
        input.placeholder=entry.editable ? (copy.optional[locale] || "Enter demo details (optional)") : (copy.missing[locale] || "Complete on the department portal");
        label.append(input); fields.append(label);
      }
      box.append(heading,fields); get("sections").append(box);
    }
    const portal=new URL(data.portal);
    if (portal.protocol==="https:") {
      get("official").href=portal.href; get("destination").textContent=portal.hostname; get("handoff").hidden=false;
    }
    if (data.reference) receipt(data.reference); else get("application").hidden=false;
    get("application").onsubmit=async event=>{
      event.preventDefault(); get("submit").disabled=true;
      try {
        const fields={};
        for (const input of get("sections").querySelectorAll("input:not([readonly])")) if (input.value.trim()) fields[input.name]=input.value.trim();
        const result=await request({method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({confirmed:get("confirm").checked,fields})});
        get("notice").textContent=""; receipt(result.reference);
      } catch(error) { get("notice").textContent=error.message; }
      finally { get("submit").disabled=false; }
    };
  } catch(error) { get("notice").textContent=error.message; }
})();
