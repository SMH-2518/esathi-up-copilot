"""Server-side failover for the citizen and operator text chat."""

from dataclasses import dataclass, field
from email.utils import parsedate_to_datetime
from itertools import zip_longest
import logging
import math
import os
import re
from threading import Lock
import time

import requests
from urllib3.util import Timeout


logger = logging.getLogger(__name__)
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
ENDPOINTS = {
    "groq": GROQ_URL,
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
    "mistral": "https://api.mistral.ai/v1/chat/completions",
}
DEFAULT_MODELS = {"groq": "openai/gpt-oss-20b", "gemini": "gemini-3.5-flash-lite", "mistral": "mistral-small-latest"}


def _values(raw):
    return [value.strip() for value in re.split(r"[,\n]", raw) if value.strip()]


def _retry_delay(header, default):
    if header:
        try:
            seconds = float(header)
        except (ValueError, TypeError):
            try:
                seconds = parsedate_to_datetime(header).timestamp() - time.time()
            except (TypeError, ValueError, OverflowError, OSError):
                return default
        if math.isfinite(seconds):
            return max(1, seconds)
    return default


@dataclass(frozen=True)
class ChatTarget:
    provider: str
    model: str
    key: str = field(repr=False)


def _configured_targets(groq_key, vision_key):
    legacy = {"groq": groq_key, "gemini": os.getenv("GEMINI_CHAT_API_KEY", ""), "mistral": os.getenv("MISTRAL_API_KEY", "")}
    order = os.getenv("CHAT_PROVIDER_ORDER", "").strip() or ",".join(ENDPOINTS)
    groups = []
    alternate_models = []
    for provider in dict.fromkeys(_values(order.lower())):
        if provider not in ENDPOINTS:
            logger.warning("Ignoring an unknown provider in CHAT_PROVIDER_ORDER")
            continue
        keys = _values(os.getenv(f"{provider.upper()}_CHAT_API_KEYS", ""))
        if legacy[provider]:
            keys.append(legacy[provider].strip())
        model = os.getenv(f"{provider.upper()}_CHAT_MODEL", "").strip() or DEFAULT_MODELS[provider]
        targets = [ChatTarget(provider, model, key) for key in dict.fromkeys(keys)
                   if key and not (provider == "gemini" and key == vision_key)]
        groups.append(targets)
        if provider == "groq" and model != DEFAULT_MODELS["groq"]:
            alternate_models.extend(ChatTarget(provider, DEFAULT_MODELS[provider], t.key) for t in targets)
    # Try one credential from each carrier before consuming the whole turn on one carrier.
    return [target for group in zip_longest(*groups) for target in group if target] + alternate_models


def _payload(target, prompt, json_mode):
    data = {"model": target.model, "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1 if json_mode else 0.2}
    if target.provider == "groq":
        data["max_completion_tokens"] = 240
        if target.model.startswith("openai/gpt-oss"):
            data.update(max_completion_tokens=1000, reasoning_effort="low")
    else:
        data["max_tokens"] = 1000
    if json_mode:
        data["response_format"] = {"type": "json_object"}
    return data


def clean_completion(text):
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE).strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    return text


class ChatProviders:
    def __init__(self, groq_key="", vision_key="", gemini_proxy=""):
        self.targets = _configured_targets(groq_key, vision_key)
        self.gemini_proxy = gemini_proxy
        self._until = {}
        self._lock = Lock()

    def _cool(self, scope, delay):
        with self._lock:
            self._until[scope] = max(self._until.get(scope, 0), time.monotonic() + delay)

    def reply(self, prompt, json_mode=False):
        deadline = time.monotonic() + 20
        skipped_models = set()
        for target in self.targets:
            remaining = deadline - time.monotonic()
            if remaining < 0.5:
                break
            carrier = target.provider
            credential = (carrier, target.key)
            model = (carrier, target.model)
            if model in skipped_models:
                continue
            with self._lock:
                if any(self._until.get(scope, 0) > time.monotonic() for scope in (carrier, credential, target)):
                    continue

            options = {}
            if carrier == "gemini" and self.gemini_proxy:
                options["proxies"] = {"https": self.gemini_proxy}
            try:
                response = requests.post(
                    ENDPOINTS[carrier], headers={"Authorization": f"Bearer {target.key}"},
                    json=_payload(target, prompt, json_mode), allow_redirects=False,
                    timeout=Timeout(total=min(7, remaining), connect=min(2, remaining)), **options,
                )
            except requests.RequestException as exc:
                logger.warning("Chat %s connection failed (%s)", carrier, type(exc).__name__)
                self._cool(carrier, 5)
                continue

            status = response.status_code
            if status != 200:
                logger.warning("Chat %s request failed (HTTP %d)", carrier, status)
                retry_after = response.headers.get("Retry-After")
                # Google's compatibility endpoint can return an invalid key as HTTP 400.
                bad_key = status == 400 and "api_key_invalid" in response.text.casefold()
                if bad_key or status in (401, 402, 403, 429):
                    self._cool(credential, _retry_delay(retry_after, 60 if status == 429 else 300))
                elif status >= 500 or status == 408:
                    self._cool(carrier, _retry_delay(retry_after, 5))
                elif status == 404:
                    self._cool(target, 300)
                else:
                    # E.g. an overlong prompt. A second key for the same model cannot fix it.
                    skipped_models.add(model)
                continue
            try:
                choice = response.json()["choices"][0]
                if choice.get("finish_reason") == "content_filter" or choice["message"].get("refusal"):
                    break
                if choice.get("finish_reason") == "length":
                    skipped_models.add(model)
                    continue
                text = choice["message"]["content"]
                if not isinstance(text, str) or not (text := clean_completion(text)):
                    raise ValueError("empty completion")
            except (KeyError, IndexError, AttributeError, TypeError, ValueError):
                logger.warning("Chat %s returned an unusable completion", carrier)
                self._cool(target, 5)
                continue
            return text, f"{carrier.capitalize()} ({target.model})"
        return None, "Unavailable"
