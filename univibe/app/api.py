import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from .ai_service import AIError, current_model, generate, split_mood
from .config import settings
from .db import get_session
from .knowledge import get_answer
from .models import City, Country, University
from .prompts import DISCLAIMER, KOTYA_CHAT_SYSTEM, QUESTIONS
from .security import require_user

log = logging.getLogger("univibe.api")
router = APIRouter(prefix="/api")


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
    stmt = select(University).options(joinedload(University.city).joinedload(City.country)).order_by(University.name)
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
    uni = await session.scalar(
        select(University)
        .options(joinedload(University.city).joinedload(City.country))
        .where(University.id == university_id)
    )
    if not uni:
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    try:
        answer, cached, model = await get_answer(session, uni, body.question_key)
    except AIError as e:
        log.error("AI error: %s", e)
        raise HTTPException(status_code=502, detail="Котя зараз задумалась і не відповідає. Спробуй ще раз трохи пізніше.")
    return {
        "question_key": body.question_key,
        "answer": answer,
        "cached": cached,
        "model": model,
        "website": uni.website,
        "disclaimer": DISCLAIMER,
    }


class ChatMessage(BaseModel):
    role: str
    content: str = Field(max_length=2000)


class ChatBody(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    history: list[ChatMessage] = []


@router.post("/kotya/chat")
async def kotya_chat(body: ChatBody, user: dict = Depends(require_user)):
    """Вільне питання до Коті. Історію (до 10 останніх повідомлень) передає фронтенд."""
    history = [
        {"role": "assistant" if m.role == "assistant" else "user", "content": m.content}
        for m in body.history[-10:]
    ]
    while history and history[0]["role"] == "assistant":
        history.pop(0)
    messages = [*history, {"role": "user", "content": body.message}]
    try:
        text, model = await generate(KOTYA_CHAT_SYSTEM, messages, temperature=0.7)
    except AIError as e:
        log.error("AI error: %s", e)
        raise HTTPException(status_code=502, detail="Котя зараз задумалась і не відповідає. Спробуй ще раз трохи пізніше.")
    mood, reply = split_mood(text)
    return {"reply": reply, "mood": mood, "model": model}


@router.get("/ai/status")
async def ai_status(user: dict = Depends(require_user)):
    """Перевірка налаштувань ШІ (без показу ключа)."""
    return {
        "provider": settings.AI_PROVIDER,
        "model": current_model(),
        "key_set": bool(settings.AI_API_KEY),
    }
