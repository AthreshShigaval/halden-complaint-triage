"""LLM call wrapper for the Halden Credit project.

Every LLM request in the notebook goes through LLMClient.call().

- Every API attempt, including retries and failures, is appended to a JSONL log (llm_logs/calls.jsonl).
  That one log is the call counter for the budget, the record of the exact prompt sent and response
  received, and the cache.
- Cache: if the same provider + model + prompt + temperature already has a successful response in the
  log, that response is returned and no API call is made. Re-running the notebook costs no calls.
- Safety switch: with allow_calls=False the client only replays the log, so the notebook runs without
  any API key (this is how a grader runs it).
- API keys come from environment variables (loaded from .env). They are only ever placed in request
  headers, never in URLs, logs or printed output.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

GOOGLE_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
KEY_ENV = {"google": "GOOGLE_API_KEY", "openrouter": "OPENROUTER_API_KEY"}
RETRYABLE = {429, 500, 502, 503, 504}


class LLMCallsDisabled(RuntimeError):
    """A prompt has no saved response and live calls are switched off."""


class BudgetExceeded(RuntimeError):
    """The next call would go over the call budget."""


class DailyLimitReached(RuntimeError):
    """The provider says its daily request limit is used up. Switch provider; do not retry."""


def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


class LLMClient:
    def __init__(self, log_path, budget, allow_calls=False, min_interval=0.0, max_attempts=3, timeout=90):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.budget = budget
        self.allow_calls = allow_calls
        self.min_interval = min_interval      # seconds between calls, to stay under requests-per-minute
        self.max_attempts = max_attempts      # first try + retries, every attempt counts as a call
        self.timeout = timeout
        self._last_sent = 0.0
        self._failures_in_a_row = 0

    # ── the log ────────────────────────────────────────────────────────────────
    def records(self):
        if not self.log_path.exists():
            return []
        with self.log_path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def _append(self, rec):
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def calls_used(self, task=None, provider=None):
        """API attempts in the log: retries and failures included, cache replays excluded."""
        return sum(1 for r in self.records()
                   if (task is None or r["task"] == task) and (provider is None or r["provider"] == provider))

    @staticmethod
    def cache_key(provider, model, system, user, temperature):
        blob = json.dumps([provider, model, system, user, temperature], ensure_ascii=False)
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:20]

    # ── the one entry point ────────────────────────────────────────────────────
    def call(self, *, task, item_id, system, user, provider, model, temperature=0.0):
        """Return the response record for this prompt, from the log if saved, else from the API."""
        key = self.cache_key(provider, model, system, user, temperature)
        for rec in reversed(self.records()):
            if rec["key"] == key and rec["ok"]:
                return {**rec, "cached": True}

        if not self.allow_calls:
            raise LLMCallsDisabled(f"no saved response for {task}/{item_id}; "
                                   f"set ALLOW_LLM_CALLS = True to call {provider}")
        if not os.environ.get(KEY_ENV[provider]):
            raise RuntimeError(f"{KEY_ENV[provider]} is not set; add it to .env")

        for attempt in range(1, self.max_attempts + 1):
            if self.calls_used() >= self.budget:
                raise BudgetExceeded(f"call budget of {self.budget} reached")
            wait = self.min_interval - (time.monotonic() - self._last_sent)
            if wait > 0:
                time.sleep(wait)
            self._last_sent = time.monotonic()

            t0 = time.perf_counter()
            try:
                res = self._send(provider, model, system, user, temperature)
            except requests.RequestException as e:
                res = {"status": None, "text": None, "usage": {}, "retry_after": None, "daily": False,
                       "error": f"{type(e).__name__} (network error)", "system_inline": False}

            rec = {
                "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "task": task, "item_id": str(item_id), "attempt": attempt,
                "provider": provider, "model": model, "temperature": temperature, "key": key,
                "status": res["status"], "ok": res["status"] == 200,
                "latency_s": round(time.perf_counter() - t0, 2),
                "usage": res["usage"], "error": res["error"],
                "system_inline": res["system_inline"],   # True = system text was prepended to the user turn
                "system": system, "user": user, "response": res["text"],
            }
            self._append(rec)

            if rec["ok"]:
                self._failures_in_a_row = 0
                return {**rec, "cached": False}
            self._failures_in_a_row += 1
            if res["daily"]:
                raise DailyLimitReached(f"{provider}/{model}: daily limit reached ({res['error']}). "
                                        "Stop and switch provider.")
            if self._failures_in_a_row >= 3:
                raise RuntimeError(f"stopping after 3 failed calls in a row; "
                                   f"last error: {res['status']} {res['error']}")
            if res["status"] is not None and res["status"] not in RETRYABLE:
                # 400/401/403/404 mean a wrong model name, key or request: the same for every item, so stop now
                raise RuntimeError(f"{provider}/{model} returned {res['status']}: {res['error']} "
                                   "(not retried; check the model name and key)")
            if attempt < self.max_attempts:
                time.sleep(min(res["retry_after"] or 10 * attempt, 60))
        return {**rec, "cached": False}

    # ── providers ──────────────────────────────────────────────────────────────
    def _send(self, provider, model, system, user, temperature):
        api_key = os.environ[KEY_ENV[provider]]
        if provider == "google":
            return self._send_google(api_key, model, system, user, temperature)
        if provider == "openrouter":
            return self._send_openrouter(api_key, model, system, user, temperature)
        raise ValueError(f"unknown provider {provider!r}")

    def _send_google(self, api_key, model, system, user, temperature):
        # Gemma models on the Gemini API reject a separate system instruction, so it is prepended there.
        inline = bool(system) and model.startswith("gemma")
        body = {"contents": [{"role": "user", "parts": [{"text": f"{system}\n\n{user}" if inline else user}]}],
                "generationConfig": {"temperature": temperature}}
        if system and not inline:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        r = requests.post(GOOGLE_URL.format(model=model), json=body, timeout=self.timeout,
                          headers={"x-goog-api-key": api_key})
        d = _json(r)
        if r.status_code == 200:
            cand = (d.get("candidates") or [{}])[0]
            parts = (cand.get("content") or {}).get("parts") or []
            text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
            u = d.get("usageMetadata") or {}
            usage = {"prompt_tokens": u.get("promptTokenCount"), "output_tokens": u.get("candidatesTokenCount"),
                     "thinking_tokens": u.get("thoughtsTokenCount"),
                     "finish": cand.get("finishReason") or (d.get("promptFeedback") or {}).get("blockReason")}
            return {"status": 200, "text": text, "usage": usage, "error": None, "retry_after": None,
                    "daily": False, "system_inline": inline}
        err = d.get("error") or {}
        retry_after = None
        for det in err.get("details", []):
            if str(det.get("@type", "")).endswith("RetryInfo"):
                try:
                    retry_after = float(str(det.get("retryDelay", "")).rstrip("s"))
                except ValueError:
                    pass
        return {"status": r.status_code, "text": None, "usage": {}, "retry_after": retry_after,
                "error": (err.get("message") or r.text)[:300], "system_inline": inline,
                "daily": r.status_code == 429 and "PerDay" in json.dumps(err.get("details", []))}

    def _send_openrouter(self, api_key, model, system, user, temperature):
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
        r = requests.post(OPENROUTER_URL, json={"model": model, "messages": messages, "temperature": temperature},
                          headers={"Authorization": f"Bearer {api_key}"}, timeout=self.timeout)
        d = _json(r)
        err = d.get("error")
        if r.status_code == 200 and not err:
            choice = (d.get("choices") or [{}])[0]
            u = d.get("usage") or {}
            usage = {"prompt_tokens": u.get("prompt_tokens"), "output_tokens": u.get("completion_tokens"),
                     "finish": choice.get("finish_reason")}
            return {"status": 200, "text": (choice.get("message") or {}).get("content") or "", "usage": usage,
                    "error": None, "retry_after": None, "daily": False, "system_inline": False}
        code = (err or {}).get("code")
        status = int(code) if str(code).isdigit() else (r.status_code if r.status_code != 200 else 502)
        msg = ((err or {}).get("message") or r.text)[:300]
        return {"status": status, "text": None, "usage": {}, "error": msg, "retry_after": None,
                "daily": status == 429 and ("per-day" in msg.lower() or "per day" in msg.lower()),
                "system_inline": False}
