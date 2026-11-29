"""Універсальний ШІ-сервіс. Провайдер, модель і ключ задаються змінними середовища:
AI_PROVIDER = gemini | openai | anthropic,  AI_API_KEY,  AI_MODEL (необов'язково)."""

import asyncio
import logging
import re

import httpx

from .config import settings

log = logging.getLogger("univibe.ai")

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-5-5",
}

MOOD_RE = re.compile(r"^\s*\[mood:(idle|thinking|happy|tip)\]\s*", re.IGNORECASE)


class AIError(Exception):
    pass


class _Retryable(AIError):
    pass


def current_model() -> str:
    return settings.AI_MODEL or DEFAULT_MODELS.get(settings.AI_PROVIDER, "")


def split_mood(text: str) -> tuple[str, str]:
    """Відокремлює тег настрою Коті від тексту. Повертає (mood, text)."""
    m = MOOD_RE.match(text)
    if not m:
        return "idle", text.strip()
    return m.group(1).lower(), text[m.end():].strip()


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


async def _gemini(client, model, system, messages, max_tokens, temperature) -> str:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [
            {"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
            for m in messages
        ],
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    data = await _post(client, url, {"x-goog-api-key": settings.AI_API_KEY}, payload)
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise AIError("Gemini не повернув відповідь (можливо, спрацював фільтр безпеки)")
    return "".join(p.get("text", "") for p in parts)


async def _openai(client, model, system, messages, max_tokens, temperature) -> str:
    base = (settings.AI_BASE_URL or "https://api.openai.com/v1").rstrip("/")
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": system}, *messages],
        "temperature": temperature,
        "max_completion_tokens": max_tokens,
    }
    data = await _post(
        client, f"{base}/chat/completions", {"Authorization": f"Bearer {settings.AI_API_KEY}"}, payload
    )
    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError):
        raise AIError("OpenAI повернув неочікувану відповідь")


async def _anthropic(client, model, system, messages, max_tokens, temperature) -> str:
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
    max_tokens: int = 1024,
    temperature: float = 0.6,
) -> tuple[str, str]:
    """messages: [{"role": "user"|"assistant", "content": "..."}].
    Повертає (текст, "провайдер:модель")."""
    if not settings.AI_API_KEY:
        raise AIError("AI_API_KEY не заданий")
    fn = _PROVIDERS.get(settings.AI_PROVIDER)
    if not fn:
        raise AIError(f"Невідомий AI_PROVIDER: {settings.AI_PROVIDER}")

    model = current_model()
    last_error: AIError | None = None
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(45.0)) as client:
                text = (await fn(client, model, system, messages, max_tokens, temperature)).strip()
            if not text:
                raise AIError("Порожня відповідь моделі")
            return text, f"{settings.AI_PROVIDER}:{model}"
        except _Retryable as e:
            last_error = e
            log.warning("AI retry (%s): %s", attempt + 1, e)
            await asyncio.sleep(1.5)
    raise AIError(str(last_error))
