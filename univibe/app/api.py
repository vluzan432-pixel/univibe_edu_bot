import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from .ai_service import AIError, current_model, extract_json, generate, split_mood
from .config import settings
from .db import get_session
from .knowledge import get_answer
from .models import City, Country, University
from .prompts import BUDGET_LABELS, DISCLAIMER, KOTYA_CHAT_SYSTEM, MATCH_SYSTEM, QUESTIONS
from .security import require_user

log = logging.getLogger("univibe.api")
router = APIRouter(prefix="/api")

AI_BUSY = "Котя зараз задумалась і не відповідає. Спробуй ще раз трохи пізніше."


def _uni_dict(u: University) -> dict:
    return {
        "id": u.id,
        "name": u.name,
        "short_name": u.short_name,
        "kind": u.kind,
        "website": u.website,
        "city": u.city.name,
        "country": u.city.country.name,
    }


def _with_city():
    return select(University).options(joinedload(University.city).joinedload(City.country))


# ---------------- довідники ----------------


@router.get("/countries")
async def list_countries(session: AsyncSession = Depends(get_session)):
    rows = (await session.scalars(select(Country).order_by(Country.name))).all()
    return [{"id": c.id, "code": c.code, "name": c.name, "flag": c.flag} for c in rows]


@router.get("/cities")
async def list_cities(country_id: int = Query(...), session: AsyncSession = Depends(get_session)):
    rows = (await session.scalars(select(City).where(City.country_id == country_id).order_by(City.name))).all()
    return [{"id": c.id, "name": c.name} for c in rows]


@router.get("/universities")
async def list_universities(
    city_id: int | None = None,
    q: str | None = Query(default=None, max_length=100),
    session: AsyncSession = Depends(get_session),
):
    stmt = _with_city().order_by(University.name)
    if city_id:
        stmt = stmt.where(University.city_id == city_id)
    if q:
        stmt = stmt.where(University.name.ilike(f"%{q}%") | University.short_name.ilike(f"%{q}%"))
    rows = (await session.scalars(stmt)).all()
    return [_uni_dict(u) for u in rows]


@router.get("/questions")
async def list_questions():
    """Кнопки-чіпси для картки закладу."""
    return [{"key": k, "label": v["label"], "emoji": v["emoji"]} for k, v in QUESTIONS.items()]


# ---------------- питання про заклад ----------------


class AskBody(BaseModel):
    question_key: str


@router.post("/universities/{university_id}/ask")
async def ask_about_university(
    university_id: int,
    body: AskBody,
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user),
):
    if body.question_key not in QUESTIONS:
        raise HTTPException(status_code=400, detail="Невідоме питання")
    uni = await session.scalar(_with_city().where(University.id == university_id))
    if not uni:
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    try:
        answer, cached, model = await get_answer(session, uni, body.question_key)
    except AIError as e:
        log.error("AI error: %s", e)
        raise HTTPException(status_code=502, detail=AI_BUSY)
    return {
        "question_key": body.question_key,
        "answer": answer,
        "cached": cached,
        "model": model,
        "website": uni.website,
        "disclaimer": DISCLAIMER,
    }


# ---------------- чат з Котею ----------------


class ChatMessage(BaseModel):
    role: str
    content: str = Field(max_length=2000)


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[ChatMessage] = []


def _build_messages(body: ChatBody) -> list[dict]:
    history = [
        {"role": "assistant" if m.role == "assistant" else "user", "content": m.content}
        for m in body.history[-10:]
    ]
    while history and history[0]["role"] == "assistant":
        history.pop(0)
    return [*history, {"role": "user", "content": body.message}]


async def _chat(system: str, body: ChatBody) -> dict:
    try:
        text, model = await generate(system, _build_messages(body), temperature=0.7)
    except AIError as e:
        log.error("AI error: %s", e)
        raise HTTPException(status_code=502, detail=AI_BUSY)
    mood, reply = split_mood(text)
    return {"reply": reply, "mood": mood, "model": model}


@router.post("/kotya/chat")
async def kotya_chat(body: ChatBody, user: dict = Depends(require_user)):
    """Вільне питання до Коті про вступ."""
    return await _chat(KOTYA_CHAT_SYSTEM, body)


@router.post("/universities/{university_id}/chat")
async def university_chat(
    university_id: int,
    body: ChatBody,
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user),
):
    """Міні-чат із Котею в контексті конкретного закладу."""
    uni = await session.scalar(_with_city().where(University.id == university_id))
    if not uni:
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    kind = "коледж" if uni.kind == "college" else "університет"
    system = (
        KOTYA_CHAT_SYSTEM
        + f"\n\nКонтекст: користувач зараз дивиться на заклад «{uni.name}» ({kind}), "
        f"місто {uni.city.name}, країна {uni.city.country.name}. "
        "Відповідай з урахуванням цього закладу, але не вигадуй точних даних."
    )
    return await _chat(system, body)


# ---------------- підбір закладів ----------------


class MatchBody(BaseModel):
    country_id: int | None = None
    interests: str = Field(default="", max_length=300)
    scores: str = Field(default="", max_length=300)
    budget: str = "unknown"


@router.post("/match")
async def match_universities(
    body: MatchBody,
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user),
):
    stmt = _with_city().order_by(University.id)
    country_name = "будь-яка"
    if body.country_id:
        stmt = stmt.where(University.city.has(City.country_id == body.country_id))
        country = await session.get(Country, body.country_id)
        if country:
            country_name = country.name
    candidates = (await session.scalars(stmt)).all()[:60]
    if not candidates:
        raise HTTPException(status_code=404, detail="Поки немає закладів для підбору")
    by_id = {u.id: u for u in candidates}

    listing = "\n".join(f"id={u.id} | {u.name} | {u.city.name}, {u.city.country.name}" for u in candidates)
    prompt = (
        "Профіль абітурієнта:\n"
        f"- Країна: {country_name}\n"
        f"- Інтереси: {body.interests.strip() or 'не вказано'}\n"
        f"- Бали чи успішність: {body.scores.strip() or 'не вказано'}\n"
        f"- Бюджет: {BUDGET_LABELS.get(body.budget, BUDGET_LABELS['unknown'])}\n\n"
        f"Список закладів (обирай ТІЛЬКИ з нього):\n{listing}\n\n"
        "Поверни результат у форматі JSON, як описано в інструкції."
    )
    try:
        text, model = await generate(
            MATCH_SYSTEM,
            [{"role": "user", "content": prompt}],
            max_tokens=3000,
            temperature=0.5,
            json_mode=True,
        )
        data = extract_json(text)
    except AIError as e:
        log.error("AI match error: %s", e)
        raise HTTPException(status_code=502, detail=AI_BUSY)

    picks, seen = [], set()
    for p in data.get("picks") or []:
        if not isinstance(p, dict):
            continue
        try:
            uid = int(p.get("university_id"))
        except (TypeError, ValueError):
            continue
        uni = by_id.get(uid)
        if not uni or uid in seen:
            continue
        seen.add(uid)
        fit = p.get("fit") if p.get("fit") in ("high", "medium", "low") else "medium"
        picks.append(
            {
                "university": _uni_dict(uni),
                "fit": fit,
                "reason": str(p.get("reason", ""))[:400],
                "watch_out": str(p.get("watch_out", ""))[:300],
            }
        )
        if len(picks) == 3:
            break
    if not picks:
        raise HTTPException(status_code=502, detail=AI_BUSY)

    return {
        "summary": str(data.get("summary", ""))[:400] or "Ось що я для тебе підібрала!",
        "picks": picks,
        "model": model,
        "disclaimer": DISCLAIMER,
    }


@router.get("/ai/status")
async def ai_status(user: dict = Depends(require_user)):
    """Перевірка налаштувань ШІ (без показу ключа)."""
    return {
        "provider": settings.AI_PROVIDER,
        "model": current_model(),
        "key_set": bool(settings.AI_API_KEY),
    }
