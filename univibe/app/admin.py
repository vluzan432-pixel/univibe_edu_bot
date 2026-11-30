"""Адмінка й cron-ендпоінти. Доступ: заголовок X-Admin-Token або ?token=ТВІЙ_ADMIN_TOKEN."""

import asyncio
import html
import json
import logging
from datetime import date as Date
from datetime import timedelta

from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from . import ai_service
from .ai_service import AIError
from .analytics import stats
from .api import _uni_dict, _with_city
from .bot import bot
from .config import settings
from .db import get_session
from .knowledge import get_answer
from .models import AnswerCache, Country, Deadline, ReminderSent, Report, University, User
from .prompts import QUESTIONS
from .security import require_admin
from .seed import import_rows

log = logging.getLogger("univibe.admin")
router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])


# ---------------- статистика та скарги ----------------


@router.get("/stats")
async def admin_stats(session: AsyncSession = Depends(get_session)):
    return await stats(session)


@router.get("/reports")
async def admin_reports(limit: int = Query(default=50, le=200), session: AsyncSession = Depends(get_session)):
    rows = (
        await session.execute(
            select(Report, University.name)
            .join(University, University.id == Report.university_id)
            .order_by(Report.created_at.desc())
            .limit(limit)
        )
    ).all()
    return [
        {
            "id": r.id,
            "university": name,
            "university_id": r.university_id,
            "question_key": r.question_key,
            "comment": r.comment,
            "handled": r.handled,
            "created_at": r.created_at.isoformat(),
        }
        for r, name in rows
    ]


# ---------------- ШІ: стан ланцюжка моделей ----------------


@router.get("/ai/status")
async def ai_status():
    """Які моделі в ланцюжку, чи є ключі, хто зараз на паузі через ліміти."""
    return {"chain": ai_service.chain_status()}


@router.post("/ai/probe")
async def ai_probe():
    """Крихітний тестовий запит до кожної моделі ланцюжка: перевіряє ключі й назви моделей."""
    return {"results": await ai_service.probe()}


@router.post("/ai/reset")
async def ai_reset():
    ai_service.reset_cooldowns()
    return {"ok": True}


# ---------------- імпорт закладів ----------------


class UniIn(BaseModel):
    country_code: str = Field(min_length=2, max_length=2)
    city: str = Field(max_length=100)
    name: str = Field(max_length=200)
    short_name: str = Field(default="", max_length=50)
    kind: str = "university"
    website: str | None = Field(default=None, max_length=200)
    country_name: str | None = None  # потрібно лише для нової країни
    flag: str = ""


@router.post("/universities")
async def import_universities(rows: list[UniIn], session: AsyncSession = Depends(get_session)):
    """Масовий імпорт без редеплою: масив об'єктів (наприклад, експорт з реєстру ЄДЕБО, переформатований у JSON)."""
    if len(rows) > 2000:
        raise HTTPException(status_code=400, detail="Не більше 2000 рядків за раз")
    return await import_rows(session, [r.model_dump() for r in rows])


# ---------------- дедлайни ----------------


class DeadlineIn(BaseModel):
    title: str = Field(max_length=200)
    date: Date
    country_code: str | None = None  # порожньо = для всіх
    description: str = ""
    url: str | None = Field(default=None, max_length=300)


@router.post("/deadlines")
async def add_deadline(body: DeadlineIn, session: AsyncSession = Depends(get_session)):
    country_id = None
    if body.country_code:
        country = await session.scalar(select(Country).where(Country.code == body.country_code.upper()))
        if not country:
            raise HTTPException(status_code=404, detail="Невідомий код країни")
        country_id = country.id
    d = Deadline(country_id=country_id, title=body.title, due=body.date, description=body.description, url=body.url)
    session.add(d)
    await session.commit()
    return {"id": d.id}


@router.delete("/deadlines/{deadline_id}")
async def delete_deadline(deadline_id: int, session: AsyncSession = Depends(get_session)):
    d = await session.get(Deadline, deadline_id)
    if not d:
        raise HTTPException(status_code=404, detail="Не знайдено")
    await session.delete(d)
    await session.commit()
    return {"ok": True}


# ---------------- cron: нагадування ----------------


@router.api_route("/cron/remind", methods=["GET", "POST"])
async def cron_remind(session: AsyncSession = Depends(get_session)):
    """Раз на день (cron-job.org): шле нагадування про дедлайни тим, хто їх увімкнув."""
    today = Date.today()
    deadlines = (
        await session.scalars(
            select(Deadline)
            .options(joinedload(Deadline.country))
            .where(Deadline.due >= today, Deadline.due <= today + timedelta(days=7))
        )
    ).all()
    if not deadlines:
        return {"sent": 0, "deadlines": 0}

    users = (await session.scalars(select(User).where(User.notify.is_(True)))).all()
    done = {
        (r.deadline_id, r.user_id, r.kind)
        for r in (
            await session.scalars(select(ReminderSent).where(ReminderSent.deadline_id.in_([d.id for d in deadlines])))
        ).all()
    }
    markup = None
    if settings.BASE_URL.startswith("https://"):
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🎓 Відкрити UniVibe", web_app=WebAppInfo(url=settings.BASE_URL))]]
        )

    sent = 0
    for d in deadlines:
        left = (d.due - today).days
        kind = "day" if left <= 1 else "week"
        when = "сьогодні" if left == 0 else "завтра" if left == 1 else f"через {left} дн."
        text = f"📅 <b>{html.escape(d.title)}</b>\nДедлайн {when} ({d.due:%d.%m.%Y})."
        if d.description:
            text += f"\n{html.escape(d.description)}"
        if d.url:
            text += f"\n{html.escape(d.url)}"
        for u in users:
            # якщо в анкеті є країна і вона інша, не турбуємо
            if d.country_id is not None and u.profile:
                try:
                    pc = json.loads(u.profile).get("country_id")
                except ValueError:
                    pc = None
                if pc and pc != d.country_id:
                    continue
            if (d.id, u.id, kind) in done:
                continue
            try:
                await bot.send_message(u.id, text, reply_markup=markup, disable_web_page_preview=True)
                sent += 1
            except TelegramForbiddenError:
                u.notify = False  # користувач заблокував бота
            except Exception:
                log.exception("Не вдалося надіслати нагадування %s", u.id)
                continue
            session.add(ReminderSent(deadline_id=d.id, user_id=u.id, kind=kind))
            done.add((d.id, u.id, kind))
            await asyncio.sleep(0.05)  # ліміт Telegram ~30 повідомлень за секунду
    await session.commit()
    return {"sent": sent, "deadlines": len(deadlines)}


# ---------------- cron: прогрів кешу ----------------


@router.api_route("/cron/warm", methods=["GET", "POST"])
async def cron_warm(limit: int = Query(default=4, ge=1, le=15), session: AsyncSession = Depends(get_session)):
    """Заздалегідь генерує відповіді на питання про заклади, поки є вільні ліміти ШІ.
    Викликай кожні 10 хвилин, доки remaining не стане 0. Одна відповідь = один запит до ШІ."""
    unis = (await session.scalars(_with_city().order_by(University.id))).all()
    have = {
        (uid, key)
        for uid, key in (await session.execute(select(AnswerCache.university_id, AnswerCache.question_key))).all()
    }
    todo = [(u, k) for u in unis for k in QUESTIONS if (u.id, k) not in have]
    generated, error = 0, None
    for uni, key in todo[:limit]:
        try:
            await get_answer(session, uni, key)
            generated += 1
        except AIError as e:
            error = str(e)
            break  # ліміти вичерпані: не мучимо моделі
    return {"generated": generated, "remaining": len(todo) - generated, "stopped_because": error}
