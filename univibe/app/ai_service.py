"""Універсальний ШІ-сервіс. Провайдер, модель і ключ задаються змінними середовища:
AI_PROVIDER = gemini | openai | anthropic,  AI_API_KEY,
AI_MODEL (необов'язково; можна кілька моделей через кому, вони пробуються по черзі)."""

import asyncio
import json
import logging
import re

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
    pass


def model_list() -> list[str]:
    raw = settings.AI_MODEL or DEFAULT_MODELS.get(settings.AI_PROVIDER, "")
    return [m.strip() for m in raw.split(",") if m.strip()]


def current_model() -> str:
    models = model_list()
    return models[0] if models else ""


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


async def _post(client: httpx.AsyncClient, url: str, headers: dict, payload: dict) -> dict:
    try:
        r = await client.post(url, headers=headers, json=payload)
    except (httpx.TimeoutException, httpx.TransportError) as e:
        raise _Retryable(f"Мережева помилка: {type(e).__name__}") from e
    if r.status_code in (429, 500, 502, 503, 504):
        raise _Retryable(f"HTTP {r.status_code}")
    if r.status_code >= 400:
        raise AIError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()


async def _gemini(client, model, system, messages, max_tokens, temperature, json_mode) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    config: dict = {"maxOutputTokens": max_tokens}
    # Для моделей Gemini 3.x Google радить не змінювати температуру за замовчуванням
    if not model.startswith("gemini-3"):
        config["temperature"] = temperature
    if json_mode:
        config["responseMimeType"] = "application/json"
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ],
        "generationConfig": config,
    }
    data = await _post(client, url, {"x-goog-api-key": settings.AI_API_KEY}, payload)
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise AIError("Gemini не повернув відповідь (можливо, спрацював фільтр безпеки)")
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))


async def _openai(client, model, system, messages, max_tokens, temperature, json_mode) -> str:
    base = (settings.AI_BASE_URL or "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *messages],
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    data = await _post(
        client, f"{base}/chat/completions", {"Authorization": f"Bearer {settings.AI_API_KEY}"}, payload
    )
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError):
        raise AIError("OpenAI повернув неочікувану відповідь")


async def _anthropic(client, model, system, messages, max_tokens, temperature, json_mode) -> str:
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "system": system,
        "messages": messages,
    }
    headers = {"x-api-key": settings.AI_API_KEY, "anthropic-version": "2023-06-01"}
    data = await _post(client, "https://api.anthropic.com/v1/messages", headers, payload)
    try:
        return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    except (KeyError, TypeError):
        raise AIError("Anthropic повернув неочікувану відповідь")


_PROVIDERS = {"gemini": _gemini, "openai": _openai, "anthropic": _anthropic}


async def generate(
    system: str,
    messages: list[dict],
    *,
    max_tokens: int = 2048,
    temperature: float = 0.6,
    json_mode: bool = False,
) -> tuple[str, str]:
    """messages: [{"role": "user"|"assistant", "content": "..."}].
    Повертає (текст, "провайдер:модель"). Якщо задано кілька моделей, пробує їх по черзі."""
    if not settings.AI_API_KEY:
        raise AIError("AI_API_KEY не заданий")
    fn = _PROVIDERS.get(settings.AI_PROVIDER)
    if not fn:
        raise AIError(f"Невідомий AI_PROVIDER: {settings.AI_PROVIDER}")
    models = model_list()
    if not models:
        raise AIError("Не задано модель (AI_MODEL)")

    last_error: AIError | None = None
    for model in models:
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=httpx.Timeout(60.0)) as client:
                    text = (
                        await fn(client, model, system, messages, max_tokens, temperature, json_mode)
                    ).strip()
                if not text:
                    raise AIError("Порожня відповідь моделі")
                return text, f"{settings.AI_PROVIDER}:{model}"
            except _Retryable as e:
                last_error = e
                log.warning("AI retry %s (%s): %s", attempt + 1, model, e)
                await asyncio.sleep(1.5)
            except AIError as e:
                last_error = e
                log.warning("AI model %s failed: %s", model, e)
                break  # пробуємо наступну модель
    raise AIError(str(last_error))
