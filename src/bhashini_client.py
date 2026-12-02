"""Official Two-Step BHASHINI ULCA MT + TTS Client with Gemini & Edge-TTS Fallbacks and Grounded Conversational Explainer."""

import asyncio
import base64
import io
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from dotenv import load_dotenv
import requests
from google import genai

from src.languages import LANGUAGES_REGISTRY, DEFAULT_LANGUAGE_CODE, is_rtl_language

load_dotenv()

BHASHINI_AUTH_URL = "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline"
DEFAULT_PIPELINE_ID = "64392f96daac500b55c543cd"


class BhashiniClient:
    """Official BHASHINI ULCA Pipeline client with Gemini MT & Edge-TTS fallbacks."""

    def __init__(
        self,
        user_id: Optional[str] = None,
        api_key: Optional[str] = None,
        pipeline_id: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
    ):
        self.user_id = user_id or os.getenv("BHASHINI_USER_ID", "").strip()
        self.api_key = api_key or os.getenv("BHASHINI_API_KEY", "").strip()
        self.pipeline_id = pipeline_id or os.getenv("BHASHINI_PIPELINE_ID", DEFAULT_PIPELINE_ID).strip()
        self.gemini_api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "").strip()

        # In-memory pipeline configuration cache per target_lang
        self._config_cache: Dict[str, Dict[str, Any]] = {}
        self._translation_cache: Dict[str, str] = {}

        self._gemini_client = None
        if self.gemini_api_key:
            try:
                self._gemini_client = genai.Client(
                    api_key=self.gemini_api_key,
                    http_options={"api_version": "v1beta"},
                )
            except Exception:
                self._gemini_client = None

    def has_bhashini_credentials(self) -> bool:
        """Verify whether official MeitY BHASHINI credentials are provided."""
        return bool(self.user_id and self.api_key)

    def _get_bhashini_pipeline_config(self, target_lang: str) -> Optional[Dict[str, Any]]:
        """
        Step 1 of BHASHINI ULCA: Negotiate pipeline configuration for target language.
        Caches the response in memory to avoid redundant network calls.
        """
        ulca_lang = "hi" if target_lang in ["bho", "awa"] else target_lang

        if not self.has_bhashini_credentials():
            return None

        if ulca_lang in self._config_cache:
            return self._config_cache[ulca_lang]

        headers = {
            "Content-Type": "application/json",
            "userID": self.user_id,
            "ulcaApiKey": self.api_key,
        }

        payload = {
            "pipelineTasks": [
                {
                    "taskType": "translation",
                    "config": {
                        "language": {
                            "sourceLanguage": "en",
                            "targetLanguage": ulca_lang,
                        }
                    },
                },
                {
                    "taskType": "tts",
                    "config": {
                        "language": {
                            "sourceLanguage": ulca_lang,
                        }
                    },
                },
            ],
            "pipelineRequestConfig": {
                "pipelineId": self.pipeline_id,
            },
        }

        try:
            resp = requests.post(BHASHINI_AUTH_URL, json=payload, headers=headers, timeout=5.0)
            if resp.status_code != 200:
                return None
            data = resp.json()

            endpoint_info = data.get("pipelineInferenceAPIEndPoint", {})
            callback_url = endpoint_info.get("callbackUrl")
            auth_header = endpoint_info.get("inferenceApiKey", {})
            auth_name = auth_header.get("name", "Authorization")
            auth_value = auth_header.get("value", "")

            translation_service_id = None
            tts_service_id = None

            for task in data.get("pipelineResponseConfig", []):
                t_type = task.get("taskType")
                configs = task.get("config", [])
                if configs:
                    service_id = configs[0].get("serviceId")
                    if t_type == "translation":
                        translation_service_id = service_id
                    elif t_type == "tts":
                        tts_service_id = service_id

            if not callback_url:
                return None

            config_result = {
                "callback_url": callback_url,
                "auth_headers": {auth_name: auth_value, "Content-Type": "application/json"},
                "translation_service_id": translation_service_id,
                "tts_service_id": tts_service_id,
            }
            self._config_cache[ulca_lang] = config_result
            return config_result

        except Exception:
            return None

    def translate_text(self, text: str, target_lang: str) -> Tuple[str, str]:
        """
        Translate English advisory into target language using BHASHINI ULCA NMT inference,
        falling back to Gemini 2.5 Flash if credentials are unset or ULCA call fails.
        Preserves all citizen names, rapidfuzz scores, rupee amounts, and dates.
        
        Returns (translated_text, mt_provider).
        """
        if not text:
            return "", "Native"

        if target_lang == "en":
            return text, "Native"

        cache_key = f"{target_lang}::{text}"
        if cache_key in self._translation_cache:
            return self._translation_cache[cache_key], "Cached"

        # 1. Real Official BHASHINI ULCA NMT Inference Call
        config = self._get_bhashini_pipeline_config(target_lang)
        if config and config.get("translation_service_id") and config.get("callback_url"):
            try:
                ulca_lang = "hi" if target_lang in ["bho", "awa"] else target_lang
                compute_payload = {
                    "pipelineTasks": [
                        {
                            "taskType": "translation",
                            "config": {
                                "language": {
                                    "sourceLanguage": "en",
                                    "targetLanguage": ulca_lang,
                                },
                                "serviceId": config["translation_service_id"],
                            },
                        }
                    ],
                    "inputData": {
                        "input": [{"source": text}]
                    },
                }

                resp = requests.post(
                    config["callback_url"],
                    json=compute_payload,
                    headers=config["auth_headers"],
                    timeout=5.0,
                )

                if resp.status_code == 200:
                    data = resp.json()
                    output_tasks = data.get("pipelineResponse", [])
                    for ot in output_tasks:
                        if ot.get("taskType") == "translation":
                            out_list = ot.get("output", [])
                            if out_list and "target" in out_list[0]:
                                res = out_list[0]["target"]
                                self._translation_cache[cache_key] = res
                                return res, "BHASHINI"

            except Exception:
                pass

        # 2. Resilient Neural Fallback: Google Gemini 2.5 Flash (v1beta)
        if self._gemini_client:
            try:
                lang_info = LANGUAGES_REGISTRY.get(target_lang)
                lang_name = lang_info.name_en if lang_info else target_lang
                prompt = (
                    f"Translate the following official Uttar Pradesh citizen rejection advisory and action instructions "
                    f"accurately, clearly, and empathetically into {lang_name} ({target_lang}). "
                    f"CRITICAL: Keep all applicant names, date numbers, rupee amounts, percentages, and official portal names "
                    f"(e.g., 'UP e-District', 'Jan Seva Kendra') intact. "
                    f"Output ONLY the translated text without commentary or quotation marks:\n\n{text}"
                )
                for m in ["gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]:
                    try:
                        response = self._gemini_client.models.generate_content(
                            model=m,
                            contents=prompt,
                        )
                        translated = response.text.strip()
                        if translated:
                            self._translation_cache[cache_key] = translated
                            return translated, "Gemini Fallback"
                    except Exception as ge:
                        if "429" in str(ge) or "RESOURCE_EXHAUSTED" in str(ge):
                            continue
                        break
            except Exception:
                pass

        # 3. Final Fallback: Return original English text
        return text, "Native"

    def synthesize_speech(self, text: str, target_lang: str) -> Tuple[Optional[bytes], str, Optional[str]]:
        """
        Synthesize speech audio for the translated text using BHASHINI ULCA TTS or Microsoft Edge Neural TTS.
        Returns (audio_bytes, tts_provider, audio_mime_type).
        audio_mime_type is 'audio/wav' for BHASHINI and 'audio/mpeg' for Edge-TTS.
        """
        if not text:
            return None, "Unavailable", None

        # 1. Attempt official BHASHINI ULCA TTS
        config = self._get_bhashini_pipeline_config(target_lang)
        if config and config.get("tts_service_id") and config.get("callback_url"):
            try:
                ulca_lang = "hi" if target_lang in ["bho", "awa"] else target_lang
                compute_payload = {
                    "pipelineTasks": [
                        {
                            "taskType": "tts",
                            "config": {
                                "language": {
                                    "sourceLanguage": ulca_lang,
                                },
                                "serviceId": config["tts_service_id"],
                                "gender": "female",
                            },
                        }
                    ],
                    "inputData": {
                        "input": [{"source": text}]
                    },
                }

                resp = requests.post(
                    config["callback_url"],
                    json=compute_payload,
                    headers=config["auth_headers"],
                    timeout=5.0,
                )

                if resp.status_code == 200:
                    data = resp.json()
                    output_tasks = data.get("pipelineResponse", [])
                    for ot in output_tasks:
                        if ot.get("taskType") == "tts":
                            audio_list = ot.get("audio", [])
                            if audio_list and "audioContent" in audio_list[0]:
                                audio_b64 = audio_list[0]["audioContent"]
                                audio_bytes = base64.b64decode(audio_b64)
                                return audio_bytes, "BHASHINI", "audio/wav"

            except Exception:
                pass

        # 2. Resilient Neural Fallback: Microsoft Edge Neural TTS
        lang_info = LANGUAGES_REGISTRY.get(target_lang)
        voice = lang_info.edge_tts_voice if lang_info else None

        if voice:
            try:
                import concurrent.futures
                import edge_tts

                async def _edge_synth() -> bytes:
                    communicate = edge_tts.Communicate(text, voice)
                    out = io.BytesIO()
                    async for chunk in communicate.stream():
                        if chunk.get("type") == "audio":
                            out.write(chunk.get("data", b""))
                    return out.getvalue()

                # Handle running event loop safely (e.g. inside FastAPI async request)
                try:
                    running_loop = asyncio.get_running_loop()
                except RuntimeError:
                    running_loop = None

                for attempt in range(2):
                    try:
                        if running_loop and running_loop.is_running():
                            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                                audio_bytes = pool.submit(lambda: asyncio.run(asyncio.wait_for(_edge_synth(), timeout=25.0))).result()
                        else:
                            audio_bytes = asyncio.run(asyncio.wait_for(_edge_synth(), timeout=25.0))

                        if audio_bytes and len(audio_bytes) > 100:
                            return audio_bytes, "Edge-TTS Fallback", "audio/mpeg"
                    except Exception:
                        if attempt == 0:
                            import time
                            time.sleep(1.0)
                            continue
            except Exception:
                pass

        return None, "Unavailable", None

    def process_vernacular_advisory(
        self,
        text_en: str,
        target_lang: str = DEFAULT_LANGUAGE_CODE,
    ) -> Dict[str, Any]:
        """
        End-to-end Translation + TTS advisory generation.
        Returns dict with translated_text, audio_bytes, mt_provider, tts_provider, audio_mime_type.
        """
        translated_text, mt_provider = self.translate_text(text_en, target_lang)
        audio_bytes, tts_provider, audio_mime_type = self.synthesize_speech(translated_text, target_lang)

        return {
            "translated_text": translated_text,
            "audio_bytes": audio_bytes,
            "mt_provider": mt_provider,
            "tts_provider": tts_provider,
            "audio_mime": audio_mime_type,
            "mime_type": audio_mime_type,
            "audio_mime_type": audio_mime_type,
            "target_lang": target_lang,
            "is_rtl": is_rtl_language(target_lang),
        }

    def explain_fine_print_conversational(
        self,
        citizen_query: str,
        audit_result: Any = None,
        household_data: Optional[Dict[str, Any]] = None,
        schemes_config_path: Optional[str] = None,
        target_lang: str = DEFAULT_LANGUAGE_CODE,
    ) -> Dict[str, Any]:
        """
        Conversational assistant method with strict ground-truth injection:
        Injects rules/up_schemes.json, active Family ID household, and deterministic AuditResult
        into the system prompt so Sathi NEVER hallucinates thresholds or eligibility fine print.
        """
        lang_info = LANGUAGES_REGISTRY.get(target_lang)
        lang_name = lang_info.name_en if lang_info else target_lang

        # 1. Load ground-truth UP scheme rules from rules/up_schemes.json
        if schemes_config_path is None:
            base_dir = Path(__file__).resolve().parent.parent
            schemes_config_path = str(base_dir / "rules" / "up_schemes.json")

        schemes_text = ""
        try:
            with open(schemes_config_path, "r", encoding="utf-8") as f:
                schemes_raw = json.load(f)
                schemes_text = json.dumps(schemes_raw.get("schemes", []), indent=2)
        except Exception:
            schemes_text = "Standard UP welfare rules apply."

        # 2. Extract grounded audit details
        audit_context = "No audit executed yet."
        if audit_result:
            audit_checks_summary = [
                f"- Rule: {c.rule_id} | Passed: {c.passed} | Expected: {c.expected} | Actual: {c.actual} | Message: {c.message_en} | Fix: {c.fix_en}"
                for c in getattr(audit_result, "document_checks", [])
            ]
            schemes_summary = [
                f"- Scheme: {s.scheme_name} | Ready: {s.currently_ready} | Eligible if fixed: {s.eligible_if_docs_fixed} | Issues: {s.failed_rules}"
                for s in getattr(audit_result, "scheme_matches", [])
            ]
            audit_context = (
                f"Overall Status: {getattr(audit_result, 'overall_status', 'N/A')}\n"
                f"Readiness Score: {getattr(audit_result, 'readiness_score', 0)}/100\n"
                f"Document Checks:\n" + "\n".join(audit_checks_summary) + "\n"
                f"Scheme Evaluations:\n" + "\n".join(schemes_summary)
            )

        # 3. Extract household context
        household_context = "UP Family ID: UP-FID-2026-881942 (Lucknow)"
        if household_data:
            household_context = (
                f"Family ID: {household_data.get('family_id', 'UP-FID-2026-881942')}\n"
                f"Address: {household_data.get('address', 'Lucknow, Uttar Pradesh')}\n"
                f"Members: " + ", ".join([f"{m['name']} ({m.get('relation', 'Member')}, {m.get('age', 'N/A')}y)" for m in household_data.get('members', [])])
            )

        if self._gemini_client:
            try:
                system_prompt = (
                    "You are 'Sathi' (साथी), the official civic services assistant for the Government of Uttar Pradesh.\n"
                    "Your mission is to explain official eligibility fine print, rejection reasons, and Jan Seva Kendra "
                    "remedies in clear, empathetic, comforting language.\n\n"
                    "STRICT GROUNDING RULES:\n"
                    "1. Never invent or hallucinate income thresholds, age caps, or deadlines. Refer strictly to the official rules below.\n"
                    "2. The statutory validity of Uttar Pradesh income certificates is strictly 3 years (1095 days).\n"
                    "3. UP Post-Matric OBC cap is strictly Rs. 2,00,000. SC/ST cap is Rs. 2,50,000. Old Age Pension rural cap is Rs. 46,080 / urban Rs. 56,460.\n"
                    "4. Mukhyamantri Kanya Sumangala Yojana (MKSY) cap is strictly Rs. 3,00,000 with Rs. 25,000 total assistance across 6 stages.\n"
                    f"5. Answer strictly in {lang_name} ({target_lang}). Keep your response concise (2-4 sentences max).\n\n"
                    f"OFFICIAL UP SCHEME RULES (rules/up_schemes.json):\n{schemes_text}\n\n"
                    f"ACTIVE CITIZEN HOUSEHOLD (Ek Parivar, Ek Pehchan):\n{household_context}\n\n"
                    f"CURRENT DETERMINISTIC AUDIT OUTCOME:\n{audit_context}\n"
                )

                user_content = f"Citizen's Question: {citizen_query}\n\nYour Grounded Vernacular Reply:"
                response = None
                for candidate_model in ["gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]:
                    try:
                        response = self._gemini_client.models.generate_content(
                            model=candidate_model,
                            contents=[system_prompt, user_content],
                        )
                        if response and response.text:
                            break
                    except Exception:
                        continue
                reply_text = response.text.strip()
                audio_bytes, tts_prov, audio_mime = self.synthesize_speech(reply_text, target_lang)
                return {
                    "reply_text": reply_text,
                    "audio_bytes": audio_bytes,
                    "audio_mime_type": audio_mime,
                    "provider": f"Grounded Gemini + {tts_prov}",
                }
            except Exception:
                pass

        # Context-grounded offline explanation based on actual failed checks
        failed_msgs = []
        if audit_result:
            failed_msgs = [c.message_en for c in getattr(audit_result, "document_checks", []) if not c.passed]

        if "expire" in citizen_query.lower() or "वैधता" in citizen_query:
            offline_text = (
                "उत्तर प्रदेश राजस्व विभाग के शासनादेश के अनुसार आय प्रमाण पत्र जारी होने की तिथि से ठीक 3 वर्ष (1095 दिन) तक ही मान्य होता है। "
                "यदि यह 3 वर्ष से अधिक पुराना है, तो छात्रवृत्ति पोर्टल इसे स्वतः अस्वीकृत कर देता है। आप अपने नजदीकी जन सेवा केंद्र (CSC) जाकर तत्काल नए प्रमाण पत्र हेतु आवेदन कर सकते हैं।"
                if target_lang in ["hi", "bho", "awa"]
                else "Under UP Revenue Department guidelines, Income Certificates are valid for exactly 3 years (1095 days). After 3 years, government portals reject the application automatically. Please visit your nearest Jan Seva Kendra (CSC) to apply for an updated certificate."
            )
        elif "mismatch" in citizen_query.lower() or "नाम" in citizen_query:
            offline_text = (
                "पहचान पत्र और आय प्रमाण पत्र में नाम की वर्तनी में भिन्नता होने पर सरकारी पोर्टल का स्वचालित सत्यापन विफल हो जाता है। "
                "कृपया अपने ई-डिस्ट्रिक्ट आय प्रमाण पत्र में आधार अथवा पहचान पत्र के अनुसार सही नाम दर्ज कराएं।"
                if target_lang in ["hi", "bho", "awa"]
                else "Name discrepancies between your Identity Card and Income Certificate cause automatic rejection on government portals. Please update your Income Certificate via UP e-District or visit your nearest Jan Seva Kendra to match the exact spelling on your ID card."
            )
        elif "kanya" in citizen_query.lower() or "सुमंगला" in citizen_query:
            offline_text = (
                "मुख्यमंत्री कन्या सुमंगला योजना (MKSY) के तहत उत्तर प्रदेश सरकार द्वारा पात्र बालिकाओं को 6 विभिन्न श्रेणियों में कुल ₹25,000 की वित्तीय सहायता प्रदान की जाती है। इसके लिए परिवार की वार्षिक आय ₹3,00,000 से कम होनी चाहिए।"
                if target_lang in ["hi", "bho", "awa"]
                else "Under Mukhyamantri Kanya Sumangala Yojana (MKSY), the UP Government provides Rs. 25,000 across 6 milestone stages for eligible girl children. The family annual income must not exceed Rs. 3,00,000."
            )
        else:
            issue_summary = "; ".join(failed_msgs) if failed_msgs else "सभी दस्तावेज़ वैध हैं।"
            offline_text = (
                f"आपके आवेदन की स्थिति: {issue_summary}। किसी भी सहायता हेतु आप मुख्यमंत्री हेल्पलाइन 1076 अथवा टोल-फ्री नंबर 1800-180-6127 पर संपर्क कर सकते हैं।"
                if target_lang in ["hi", "bho", "awa"]
                else f"Your application status: {issue_summary}. For further guidance, contact the CM Helpline at 1076 or Toll-Free 1800-180-6127."
            )

        audio_bytes, tts_prov, audio_mime = self.synthesize_speech(offline_text, target_lang)
        return {
            "reply_text": offline_text,
            "audio_bytes": audio_bytes,
            "audio_mime_type": audio_mime,
            "provider": "Grounded Local Knowledge Base",
        }
