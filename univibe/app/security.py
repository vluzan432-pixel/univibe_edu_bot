"""Захист ендпоінтів: перевірка підпису Telegram initData, ліміти запитів, доступ адміна."""

import hashlib
import hmac
import json
import time
from collections import defaultdict, deque
from urllib.parse import parse_qsl

from fastapi import HTTPException, Query, Security
from fastapi.security import APIKeyHeader

from .config import settings

_init_data_header = APIKeyHeader(name="X-Telegram-Init-Data", auto_error=False)
_admin_header = APIKeyHeader(name="X-Admin-Token", auto_error=False)

_hits: dict[int, deque] = defaultdict(deque)
_daily: dict[int, list] = {}  # user_id -> [дата, лічильник]; скидається при рестарті, це нормально


def validate_init_data(init_data: str, bot_token: str, max_age: int = 86400) -> dict | None:
    """Перевіряє підпис initData з Telegram WebApp. Повертає дані користувача або None."""
    if not init_data or not bot_token:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    except ValueError:
        return None
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        return None

    check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    calculated = hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated, received_hash):
        return None

    try:
        if time.time() - int(pairs.get("auth_date", "0")) > max_age:
            return None
        user = json.loads(pairs["user"]) if "user" in pairs else {}
    except (ValueError, KeyError):
        return None
    return user if user else {"id": 0}


def _gc(now: float, today: str) -> None:
    """Не даємо словникам рости безкінечно на довгоживучому інстансі."""
    if len(_hits) > 5000:
        for uid in [u for u, q in _hits.items() if not q or now - q[-1] > 60]:
            del _hits[uid]
    if len(_daily) > 5000:
        for uid in [u for u, rec in _daily.items() if rec[0] != today]:
            del _daily[uid]


def _rate_limit(user_id: int) -> None:
    now = time.time()
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    _gc(now, today)

    q = _hits[user_id]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= settings.AI_RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Занадто багато запитів, зачекай хвилинку")

    limit = settings.AI_DAILY_LIMIT_PER_USER
    if limit > 0:
        rec = _daily.get(user_id)
        if not rec or rec[0] != today:
            rec = [today, 0]
            _daily[user_id] = rec
        if rec[1] >= limit:
            raise HTTPException(status_code=429, detail="На сьогодні ліміт запитів вичерпано. Повертайся завтра 🐾")
        rec[1] += 1

    q.append(now)


def _auth(init_data: str | None, admin_token: str | None) -> dict:
    user: dict | None = None
    if settings.ADMIN_TOKEN and admin_token and hmac.compare_digest(admin_token, settings.ADMIN_TOKEN):
        user = {"id": -1, "first_name": "Admin"}
    elif init_data:
        user = validate_init_data(init_data, settings.BOT_TOKEN)
    if user is None:
        raise HTTPException(status_code=401, detail="Потрібна авторизація через Telegram")
    return user


async def require_user(
    init_data: str | None = Security(_init_data_header),
    admin_token: str | None = Security(_admin_header),
) -> dict:
    """Для ендпоінтів, що викликають ШІ: авторизація + ліміти запитів."""
    user = _auth(init_data, admin_token)
    _rate_limit(int(user.get("id", 0)))
    return user


async def require_user_light(
    init_data: str | None = Security(_init_data_header),
    admin_token: str | None = Security(_admin_header),
) -> dict:
    """Для звичайних ендпоінтів (шортліст, профіль, скарги): лише авторизація, без ШІ-лімітів."""
    return _auth(init_data, admin_token)


async def require_admin(
    x_admin_token: str | None = Security(_admin_header),
    token: str | None = Query(default=None),
) -> None:
    """Адмінка: заголовок X-Admin-Token або ?token= (щоб відкривати в браузері й викликати з cron)."""
    supplied = x_admin_token or token
    if not settings.ADMIN_TOKEN or not supplied or not hmac.compare_digest(supplied, settings.ADMIN_TOKEN):
        raise HTTPException(status_code=403, detail="Forbidden")
