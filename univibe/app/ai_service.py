"""Універсальний ШІ-сервіс із ланцюжком резервних моделей.

Налаштування (змінні середовища):
  AI_CHAIN = провайдер:модель@rpm,провайдер:модель@rpm,...   (рекомендовано)
  або старий спосіб: AI_PROVIDER + AI_MODEL (кілька моделей через кому).
Ключі: GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY, або AI_API_KEY для провайдера за замовчуванням.

Як це працює: запит іде на першу доступну модель. Якщо вона відповіла 429 (ліміт), ми ставимо її на «паузу»
на потрібний час (з відповіді API) і одразу пробуємо наступну. Моделі на паузі не чіпаємо, тому ліміти не марнуються."""

import asyncio
import json
import logging
import re
import time
from collections import deque
from dataclasses import dataclass, field

import httpx

from .config import settings

log = logging.getLogger("univibe.ai")

DEFAULT_MODELS = {
    "gemini": "gemini-3.5-flash-lite",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-5-5",
}

MOOD_RE = re.compile(r"^\s*\[mood:(idle|thinking|happy|tip)\]\s*", re.IGNORECASE)


class AIError(Exception):
    pass


class _Retryable(AIError):
    """Тимчасовий збій (5xx, мережа): пробуємо ще раз."""


class _RateLimited(AIError):
    """429: модель ставимо на паузу й переходимо до наступної."""

    def __init__(self, message: str, cooldown: float):
        super().__init__(message)
        self.cooldown = cooldown


class _Broken(AIError):
    """Неправильний ключ чи назва моделі (401/403/404): довга пауза для моделі."""


# ---------------------------------------------------------------- ланцюжок


@dataclass
class Entry:
    provider: str
    model: str
    rpm: int = 0  # 0 = без локального ліміту
    cooldown_until: float = 0.0
    last_error: str = ""
    calls: deque = field(default_factory=deque)

    @property
    def label(self) -> str:
        return f"{self.provider}:{self.model}"


def _parse_chain() -> list[Entry]:
    entries: list[Entry] = []
    raw = settings.AI_CHAIN.strip()
    if raw:
        for part in raw.split(","):
            part = part.strip()
            if not part:
                continue
            rpm = 0
            if "@" in part:
                part, _, r = part.rpartition("@")
                rpm = int(r) if r.strip().isdigit() else 0
            provider, sep, model = part.partition(":")
            if not sep:  # вказано лише назву моделі
                provider, model = settings.AI_PROVIDER, part
            entries.append(Entry(provider.strip().lower(), model.strip(), rpm))
    else:
        models = settings.AI_MODEL or DEFAULT_MODELS.get(settings.AI_PROVIDER, "")
        for m in models.split(","):
            if m.strip():
                entries.append(Entry(settings.AI_PROVIDER, m.strip()))
    return entries


CHAIN: list[Entry] = _parse_chain()


def _under_rpm(e: Entry, now: float) -> bool:
    if not e.rpm:
        return True
    while e.calls and now - e.calls[0] > 60:
        e.calls.popleft()
    return len(e.calls) < e.rpm


def _available(e: Entry, now: float) -> bool:
    return (
        e.provider in _PROVIDERS
        and bool(settings.api_key(e.provider))
        and e.cooldown_until <= now
        and _under_rpm(e, now)
    )


def chain_status() -> list[dict]:
    now = time.time()
    return [
        {
            "model": e.label,
            "known_provider": e.provider in _PROVIDERS,
            "key_set": bool(settings.api_key(e.provider)),
            "rpm_limit": e.rpm or None,
            "available_now": _available(e, now),
            "cooldown_left_s": max(0, int(e.cooldown_until - now)),
            "last_error": e.last_error,
        }
        for e in CHAIN
    ]


def reset_cooldowns() -> None:
    for e in CHAIN:
        e.cooldown_until = 0.0
        e.last_error = ""
        e.calls.clear()


def current_model() -> str:
    return CHAIN[0].label if CHAIN else ""


# ---------------------------------------------------------------- утиліти


def split_mood(text: str) -> tuple[str, str]:
    """Відокремлює тег настрою Коті від тексту. Повертає (mood, text)."""
    m = MOOD_RE.match(text)
    if not m:
        return "idle", text.strip()
    return m.group(1).lower(), text[m.end():].strip()


def extract_json(text: str) -> dict:
    """Дістає JSON-об'єкт із відповіді моделі (навіть якщо вона обгорнула його в ```)."""
    t = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", text.strip(), flags=re.IGNORECASE)
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        raise AIError("ШІ повернув відповідь не у форматі JSON")
    try:
        data = json.loads(t[start : end + 1])
    except json.JSONDecodeError as e:
        raise AIError("ШІ повернув некоректний JSON") from e
    if not isinstance(data, dict):
        raise AIError("ШІ повернув неочікувану структуру")
    return data


def _normalize(messages: list[dict]) -> list[dict]:
    """Склеює повідомлення однієї ролі поспіль і прибирає відповіді ШІ на початку.
    Anthropic та Gemma вимагають чергування ролей."""
    out: list[dict] = []
    for m in messages:
        role = "assistant" if m["role"] == "assistant" else "user"
        if not out and role == "assistant":
            continue
        if out and out[-1]["role"] == role:
            out[-1]["content"] += "\n" + m["content"]
        else:
            out.append({"role": role, "content": m["content"]})
    return out


def _cooldown_from(body: str, headers) -> float:
    """Скільки чекати після 429: з відповіді API, інакше 60 секунд."""
    low = body.lower()
    if "perday" in low or "per day" in low or "daily" in low or "insufficient_quota" in low:
        return 3600.0  # денний ліміт: перевіряємо знову за годину
    ra = headers.get("retry-after") if headers else None
    if ra and str(ra).strip().isdigit():
        return min(float(ra) + 1, 900)
    m = re.search(r'retrydelay"?\s*:\s*"?(\d+(?:\.\d+)?)s', low)
    if m:
        return min(float(m.group(1)) + 1, 900)
    return 60.0


async def _post(client: httpx.AsyncClient, url: str, headers: dict, payload: dict) -> dict:
    try:
        r = await client.post(url, headers=headers, json=payload)
    except (httpx.TimeoutException, httpx.TransportError) as e:
        raise _Retryable(f"Мережева помилка: {type(e).__name__}") from e
    if r.status_code == 429:
        raise _RateLimited("HTTP 429 (ліміт)", _cooldown_from(r.text, r.headers))
    if r.status_code in (500, 502, 503, 504):
        raise _Retryable(f"HTTP {r.status_code}")
    if r.status_code in (401, 403, 404):
        raise _Broken(f"HTTP {r.status_code}: {r.text[:200]}")
    if r.status_code >= 400:
        raise AIError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


# ---------------------------------------------------------------- провайдери


async def _gemini(client, key, model, system, messages, max_tokens, temperature, json_mode) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    gemma = model.lower().startswith("gemma")
    config: dict = {"maxOutputTokens": max_tokens}
    # Для моделей Gemini 3.x Google радить не змінювати температуру за замовчуванням
    if not model.startswith("gemini-3"):
        config["temperature"] = temperature
    if json_mode and not gemma:  # Gemma не підтримує режим JSON, JSON дістаємо з тексту
        config["responseMimeType"] = "application/json"

    contents = [
        {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
        for m in messages
    ]
    payload: dict = {"contents": contents, "generationConfig": config}
    if gemma:
        # Gemma не приймає system_instruction: вшиваємо правила в перше повідомлення
        first = contents[0]["parts"][0]
        first["text"] = f"[ІНСТРУКЦІЯ]\n{system}\n\n[ПОВІДОМЛЕННЯ КОРИСТУВАЧА]\n{first['text']}"
    else:
        payload["system_instruction"] = {"parts": [{"text": system}]}

    data = await _post(client, url, {"x-goog-api-key": key}, payload)
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise AIError("Gemini не повернув відповідь (можливо, спрацював фільтр безпеки)")
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


async def _openai(client, key, model, system, messages, max_tokens, temperature, json_mode) -> str:
    base = (settings.AI_BASE_URL or "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *messages],
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    data = await _post(client, f"{base}/chat/completions", {"Authorization": f"Bearer {key}"}, payload)
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError):
        raise AIError("OpenAI повернув неочікувану відповідь")


async def _anthropic(client, key, model, system, messages, max_tokens, temperature, json_mode) -> str:
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": messages,
    }
    headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
    data = await _post(client, "https://api.anthropic.com/v1/messages", headers, payload)
    try:
        return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    except (KeyError, TypeError):
        raise AIError("Anthropic повернув неочікувану відповідь")


_PROVIDERS = {"gemini": _gemini, "openai": _openai, "anthropic": _anthropic}


# ---------------------------------------------------------------- головна функція


async def generate(
    system: str,
    messages: list[dict],
    *,
    max_tokens: int = 2048,
    temperature: float = 0.6,
    json_mode: bool = False,
) -> tuple[str, str]:
    """messages: [{"role": "user"|"assistant", "content": "..."}].
    Повертає (текст, "провайдер:модель"). Іде по ланцюжку моделей, пропускаючи ті, що на паузі через ліміти."""
    if not CHAIN:
        raise AIError("Не задано моделі (AI_CHAIN або AI_MODEL)")
    msgs = _normalize(messages)
    if not msgs:
        raise AIError("Порожній запит")

    last_error: AIError | None = None
    tried = 0
    for e in CHAIN:
        if not _available(e, time.time()):
            continue
        tried += 1
        fn = _PROVIDERS[e.provider]
        key = settings.api_key(e.provider)
        for attempt in range(2):
            e.calls.append(time.time())
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
                    text = (await fn(client, key, e.model, system, msgs, max_tokens, temperature, json_mode)).strip()
                if not text:
                    raise AIError("Порожня відповідь моделі")
                e.last_error = ""
                return text, e.label
            except _RateLimited as ex:
                e.cooldown_until = time.time() + ex.cooldown
                e.last_error = f"{ex}, пауза {int(ex.cooldown)} с"
                last_error = ex
                log.warning("AI %s: ліміт, пауза %s с, пробую наступну модель", e.label, int(ex.cooldown))
                break
            except _Broken as ex:
                e.cooldown_until = time.time() + 600
                e.last_error = str(ex)[:200]
                last_error = ex
                log.error("AI %s: помилка налаштування: %s", e.label, ex)
                break
            except _Retryable as ex:
                last_error = ex
                e.last_error = str(ex)
                log.warning("AI %s: тимчасова помилка (спроба %s): %s", e.label, attempt + 1, ex)
                if attempt == 0:
                    await asyncio.sleep(1.5)
                    continue
                e.cooldown_until = time.time() + 20
            except AIError as ex:
                last_error = ex
                e.last_error = str(ex)[:200]
                log.warning("AI %s не впоралась: %s", e.label, ex)
                break

    if tried == 0:
        raise AIError("Усі моделі зараз на паузі через ліміти або не налаштовані")
    raise AIError(str(last_error))


async def probe() -> list[dict]:
    """Перевірка кожної моделі ланцюжка крихітним запитом (для адмінки). Не змінює паузи."""
    out = []
    for e in CHAIN:
        key = settings.api_key(e.provider)
        if e.provider not in _PROVIDERS:
            out.append({"model": e.label, "ok": False, "error": "невідомий провайдер"})
            continue
        if not key:
            out.append({"model": e.label, "ok": False, "error": "немає ключа"})
            continue
        t0 = time.time()
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(30.0)) as client:
                text = await _PROVIDERS[e.provider](
                    client, key, e.model, "Відповідай одним словом.", [{"role": "user", "content": "Скажи: ок"}], 64, 0.2, False
                )
            out.append({"model": e.label, "ok": True, "ms": int((time.time() - t0) * 1000), "sample": text.strip()[:40]})
        except AIError as ex:
            out.append({"model": e.label, "ok": False, "error": str(ex)[:200]})
    return out
