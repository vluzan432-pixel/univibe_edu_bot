"""Мінімальна аналітика у власній базі: події + зведення для адміна."""

import logging
from collections import Counter
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import Event, Favorite, Report, University, User, utcnow

log = logging.getLogger("univibe.analytics")


async def log_event(session: AsyncSession, user_id: int | None, name: str, meta: str = "") -> None:
    """Пише подію. Ніколи не ламає основний запит."""
    try:
        session.add(Event(user_id=user_id, name=name[:40], meta=str(meta)[:200]))
        await session.commit()
    except Exception:
        log.exception("Не вдалося записати подію")
        await session.rollback()


async def stats(session: AsyncSession) -> dict:
    now = utcnow()
    week, month = now - timedelta(days=7), now - timedelta(days=30)

    async def count(stmt) -> int:
        return int(await session.scalar(stmt) or 0)

    users_total = await count(select(func.count()).select_from(User))
    new_7d = await count(select(func.count()).select_from(User).where(User.created_at >= week))
    active_7d = await count(select(func.count()).select_from(User).where(User.last_seen >= week))
    active_1d = await count(select(func.count()).select_from(User).where(User.last_seen >= now - timedelta(days=1)))
    notify_on = await count(select(func.count()).select_from(User).where(User.notify.is_(True)))
    favorites = await count(select(func.count()).select_from(Favorite))
    open_reports = await count(select(func.count()).select_from(Report).where(Report.handled.is_(False)))

    rows = (
        await session.execute(
            select(Event.name, func.count()).where(Event.created_at >= week).group_by(Event.name)
        )
    ).all()
    events_7d = {name: int(c) for name, c in rows}

    asks = (
        await session.scalars(select(Event.meta).where(Event.name == "ask", Event.created_at >= month).limit(20000))
    ).all()
    by_question = Counter(m.split(":", 1)[1] for m in asks if ":" in m)
    by_uni = Counter(m.split(":", 1)[0] for m in asks if ":" in m)

    top_unis = []
    ids = [int(i) for i, _ in by_uni.most_common(5) if i.isdigit()]
    if ids:
        names = dict(
            (await session.execute(select(University.id, University.name).where(University.id.in_(ids)))).all()
        )
        top_unis = [{"id": int(i), "name": names.get(int(i), "?"), "asks": c} for i, c in by_uni.most_common(5) if i.isdigit()]

    quiz_started, quiz_done = events_7d.get("quiz_start", 0), events_7d.get("match", 0)
    return {
        "users": {"total": users_total, "new_7d": new_7d, "active_7d": active_7d, "active_24h": active_1d, "reminders_on": notify_on},
        "favorites_total": favorites,
        "open_reports": open_reports,
        "events_7d": events_7d,
        "quiz_funnel_7d": {
            "started": quiz_started,
            "finished": quiz_done,
            "finish_rate": round(quiz_done / quiz_started, 2) if quiz_started else None,
        },
        "top_questions_30d": by_question.most_common(6),
        "top_universities_30d": top_unis,
        "ai_errors_7d": events_7d.get("ai_error", 0),
    }
