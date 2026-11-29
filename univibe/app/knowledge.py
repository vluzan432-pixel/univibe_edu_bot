"""Відповіді на питання про заклад: спочатку кеш у базі, потім ШІ."""

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .ai_service import AIError, generate
from .config import settings
from .models import AnswerCache, University, utcnow
from .prompts import KOTYA_FACTS_SYSTEM, QUESTIONS

LANG = "uk"
_locks: dict[tuple[int, str], asyncio.Lock] = {}


def _is_fresh(row: AnswerCache) -> bool:
    updated = row.updated_at
    if updated.tzinfo is None:  # SQLite повертає дату без часової зони
        updated = updated.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - updated < timedelta(days=settings.CACHE_TTL_DAYS)


async def get_answer(session: AsyncSession, uni: University, question_key: str) -> tuple[str, bool, str]:
    """Повертає (текст, з_кешу, модель). Кидає AIError, якщо відповіді немає ні в кеші, ні від ШІ."""
    q = QUESTIONS[question_key]
    lock = _locks.setdefault((uni.id, question_key), asyncio.Lock())

    async with lock:  # однакові запити одночасно не дублюють виклик ШІ
        row = await session.scalar(
            select(AnswerCache).where(
                AnswerCache.university_id == uni.id,
                AnswerCache.question_key == question_key,
                AnswerCache.lang == LANG,
            )
        )
        if row and _is_fresh(row):
            return row.answer, True, row.model

        prompt = (
            f"Заклад: {uni.name} ({'коледж' if uni.kind == 'college' else 'університет'}).\n"
            f"Місто: {uni.city.name}. Країна: {uni.city.country.name}.\n"
            f"Питання абітурієнта: {q['label']}\n"
            f"Завдання: {q['instruction']}"
        )
        try:
            text, model = await generate(KOTYA_FACTS_SYSTEM, [{"role": "user", "content": prompt}])
        except AIError:
            if row:  # краще застаріла відповідь, ніж помилка
                return row.answer, True, row.model
            raise

        if row:
            row.answer, row.model, row.updated_at = text, model, utcnow()
        else:
            session.add(AnswerCache(university_id=uni.id, question_key=question_key, lang=LANG, answer=text, model=model))
        await session.commit()
        return text, False, model
