import json
import logging
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from .ai_service import AIError, extract_json, generate, split_mood
from .analytics import log_event
from .config import settings
from .db import get_session
from .knowledge import get_answer, get_generic, invalidate_answer
from .models import City, Country, Deadline, Favorite, Report, University, User, utcnow
from .prompts import (
    BUDGET_LABELS,
    CHECKLIST_SYSTEM,
    COMPARE_SYSTEM,
    DISCLAIMER,
    KOTYA_CHAT_SYSTEM,
    MATCH_SYSTEM,
    QUESTIONS,
    profile_context,
)
from .security import require_user, require_user_light

log = logging.getLogger("univibe.api")
router = APIRouter(prefix="/api")

AI_BUSY = "Котя зараз задумалась і не відповідає. Спробуй ще раз трохи пізніше."
CLIENT_EVENTS = {"quiz_start", "share"}  # події, які може надсилати фронтенд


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


def _iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _uid(user: dict) -> int:
    return int(user.get("id", 0))


async def _ensure_user(session: AsyncSession, user: dict) -> User:
    uid = _uid(user)
    row = await session.get(User, uid)
    if row:
        return row
    row = User(id=uid, first_name=str(user.get("first_name", ""))[:100], username=user.get("username"))
    session.add(row)
    try:
        await session.commit()
    except Exception:  # два паралельні запити створили одного користувача
        await session.rollback()
        row = await session.get(User, uid)
    return row


def _load_profile(row: User | None) -> dict:
    if not row or not row.profile:
        return {}
    try:
        data = json.loads(row.profile)
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


# ---------------- довідники ----------------


@router.get("/config")
async def public_config():
    """Дані для посилань «поділитися»: нікнейм бота й коротка назва Mini App."""
    return {"bot_username": settings.BOT_USERNAME, "app_short_name": settings.APP_SHORT_NAME}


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
    rows = (await session.scalars(stmt)).all()
    if q and q.strip():
        # Пошук у Python: SQLite не вміє ігнорувати регістр для кирилиці
        needle = q.strip().casefold()
        rows = [
            u
            for u in rows
            if needle in u.name.casefold() or needle in u.short_name.casefold() or needle in u.city.name.casefold()
        ][:50]
    return [_uni_dict(u) for u in rows]


@router.get("/universities/{university_id}")
async def get_university(university_id: int, session: AsyncSession = Depends(get_session)):
    uni = await session.scalar(_with_city().where(University.id == university_id))
    if not uni:
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    return _uni_dict(uni)


@router.get("/questions")
async def list_questions():
    """Кнопки-чіпси для картки закладу."""
    return [{"key": k, "label": v["label"], "emoji": v["emoji"]} for k, v in QUESTIONS.items()]


@router.get("/deadlines")
async def list_deadlines(session: AsyncSession = Depends(get_session)):
    """Найближчі дедлайни (їх вносить адмін з офіційних джерел)."""
    today = date.today()
    rows = (
        await session.scalars(
            select(Deadline)
            .options(joinedload(Deadline.country))
            .where(Deadline.due >= today)
            .order_by(Deadline.due)
            .limit(100)
        )
    ).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "date": d.due.isoformat(),
            "days_left": (d.due - today).days,
            "description": d.description,
            "url": d.url,
            "country": d.country.name if d.country else None,
            "flag": d.country.flag if d.country else "",
        }
        for d in rows
    ]


# ---------------- користувач: профіль, шортліст, події ----------------


@router.post("/me")
async def me(session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    """Викликається при старті Mini App: оновлює користувача й віддає профіль та шортліст."""
    row = await _ensure_user(session, user)
    row.last_seen = utcnow()
    if user.get("first_name"):
        row.first_name = str(user["first_name"])[:100]
    row.username = user.get("username") or row.username
    await session.commit()
    fav_ids = (await session.scalars(select(Favorite.university_id).where(Favorite.user_id == row.id))).all()
    return {
        "id": row.id,
        "first_name": row.first_name,
        "notify": row.notify,
        "profile": _load_profile(row),
        "favorites": list(fav_ids),
    }


class NotifyBody(BaseModel):
    enabled: bool


@router.put("/me/notify")
async def set_notify(body: NotifyBody, session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    row = await _ensure_user(session, user)
    row.notify = body.enabled
    await session.commit()
    return {"notify": row.notify}


@router.delete("/me/profile")
async def forget_profile(session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    row = await _ensure_user(session, user)
    row.profile = ""
    await session.commit()
    return {"ok": True}


@router.get("/favorites")
async def list_favorites(session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    rows = (
        await session.scalars(
            _with_city()
            .join(Favorite, Favorite.university_id == University.id)
            .where(Favorite.user_id == _uid(user))
            .order_by(Favorite.created_at.desc())
        )
    ).all()
    return [_uni_dict(u) for u in rows]


@router.put("/favorites/{university_id}")
async def add_favorite(university_id: int, session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    if not await session.get(University, university_id):
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    await _ensure_user(session, user)
    exists = await session.scalar(
        select(Favorite.id).where(Favorite.user_id == _uid(user), Favorite.university_id == university_id)
    )
    if not exists:
        count = await session.scalar(select(func.count()).select_from(Favorite).where(Favorite.user_id == _uid(user)))
        if (count or 0) >= 50:
            raise HTTPException(status_code=400, detail="У шортлісті вже 50 закладів, прибери зайві")
        session.add(Favorite(user_id=_uid(user), university_id=university_id))
        await session.commit()
    return {"favorite": True}


@router.delete("/favorites/{university_id}")
async def remove_favorite(university_id: int, session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    await session.execute(
        delete(Favorite).where(Favorite.user_id == _uid(user), Favorite.university_id == university_id)
    )
    await session.commit()
    return {"favorite": False}


class EventBody(BaseModel):
    name: str
    meta: str = Field(default="", max_length=100)


@router.post("/events")
async def client_event(body: EventBody, session: AsyncSession = Depends(get_session), user: dict = Depends(require_user_light)):
    if body.name in CLIENT_EVENTS:
        await log_event(session, _uid(user), body.name, body.meta)
    return {"ok": True}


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
        answer, cached, model, updated = await get_answer(session, uni, body.question_key)
    except AIError as e:
        log.error("AI error: %s", e)
        await log_event(session, _uid(user), "ai_error", "ask")
        raise HTTPException(status_code=502, detail=AI_BUSY)
    await log_event(session, _uid(user), "ask", f"{uni.id}:{body.question_key}")
    return {
        "question_key": body.question_key,
        "answer": answer,
        "cached": cached,
        "model": model,
        "updated_at": _iso(updated),
        "website": uni.website,
        "disclaimer": DISCLAIMER,
    }


class ReportBody(BaseModel):
    question_key: str
    comment: str = Field(default="", max_length=300)


@router.post("/universities/{university_id}/report")
async def report_answer(
    university_id: int,
    body: ReportBody,
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user_light),
):
    """Скарга на неточну відповідь. Коли поскаржаться кілька різних людей, кеш скидається й Котя відповість заново."""
    if body.question_key not in QUESTIONS:
        raise HTTPException(status_code=400, detail="Невідоме питання")
    if not await session.get(University, university_id):
        raise HTTPException(status_code=404, detail="Заклад не знайдено")
    uid = _uid(user)
    already = await session.scalar(
        select(Report.id).where(
            Report.user_id == uid,
            Report.university_id == university_id,
            Report.question_key == body.question_key,
            Report.handled.is_(False),
        )
    )
    if not already:
        session.add(
            Report(user_id=uid, university_id=university_id, question_key=body.question_key, comment=body.comment.strip())
        )
        await session.commit()
        await log_event(session, uid, "report", f"{university_id}:{body.question_key}")

    people = await session.scalar(
        select(func.count(func.distinct(Report.user_id))).where(
            Report.university_id == university_id,
            Report.question_key == body.question_key,
            Report.handled.is_(False),
        )
    )
    refreshed = False
    if (people or 0) >= settings.REPORTS_TO_REFRESH:
        await invalidate_answer(session, university_id, body.question_key)
        pending = (
            await session.scalars(
                select(Report).where(
                    Report.university_id == university_id,
                    Report.question_key == body.question_key,
                    Report.handled.is_(False),
                )
            )
        ).all()
        for r in pending:
            r.handled = True
        await session.commit()
        refreshed = True
    return {"ok": True, "refreshed": refreshed}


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


async def _chat(session: AsyncSession, user: dict, system: str, body: ChatBody, kind: str) -> dict:
    row = await session.get(User, _uid(user))
    system = system + profile_context(_load_profile(row))  # Котя пам'ятає анкету
    try:
        text, model = await generate(system, _build_messages(body), temperature=0.7)
    except AIError as e:
        log.error("AI error: %s", e)
        await log_event(session, _uid(user), "ai_error", kind)
        raise HTTPException(status_code=502, detail=AI_BUSY)
    await log_event(session, _uid(user), "chat", kind)
    mood, reply = split_mood(text)
    return {"reply": reply, "mood": mood, "model": model}


@router.post("/kotya/chat")
async def kotya_chat(body: ChatBody, session: AsyncSession = Depends(get_session), user: dict = Depends(require_user)):
    """Вільне питання до Коті про вступ."""
    return await _chat(session, user, KOTYA_CHAT_SYSTEM, body, "free")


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
    return await _chat(session, user, system, body, "uni")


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

    # Котя запам'ятовує анкету (користувач може стерти її в налаштуваннях)
    row = await _ensure_user(session, user)
    row.profile = json.dumps(
        {
            "country_id": body.country_id,
            "country": country_name if body.country_id else "",
            "interests": body.interests.strip(),
            "scores": body.scores.strip(),
            "budget": body.budget,
        },
        ensure_ascii=False,
    )
    await session.commit()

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
        await log_event(session, _uid(user), "ai_error", "match")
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
        await log_event(session, _uid(user), "ai_error", "match_empty")
        raise HTTPException(status_code=502, detail=AI_BUSY)

    await log_event(session, _uid(user), "match", str(body.country_id or ""))
    return {
        "summary": str(data.get("summary", ""))[:400] or "Ось що я для тебе підібрала!",
        "picks": picks,
        "model": model,
        "disclaimer": DISCLAIMER,
    }


# ---------------- порівняння та чекліст ----------------


class CompareBody(BaseModel):
    ids: list[int] = Field(min_length=2, max_length=3)


@router.post("/compare")
async def compare_universities(
    body: CompareBody,
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user),
):
    ids = sorted(set(body.ids))
    if len(ids) < 2:
        raise HTTPException(status_code=400, detail="Обери щонайменше два різні заклади")
    found = (await session.scalars(_with_city().where(University.id.in_(ids)))).all()
    if len(found) != len(ids):
        raise HTTPException(status_code=404, detail="Не всі заклади знайдено")
    unis = sorted(found, key=lambda u: u.id)

    async def make() -> tuple[str, str]:
        listing = "\n".join(
            f"{i + 1}. {u.name} ({'коледж' if u.kind == 'college' else 'університет'}), {u.city.name}, {u.city.country.name}"
            for i, u in enumerate(unis)
        )
        text, model = await generate(
            COMPARE_SYSTEM,
            [{"role": "user", "content": f"Порівняй ці заклади (порядок важливий):\n{listing}"}],
            max_tokens=3000,
            temperature=0.4,
            json_mode=True,
        )
        data = extract_json(text)
        rows = []
        for r in data.get("rows") or []:
            if not isinstance(r, dict) or not r.get("label"):
                continue
            vals = [str(v)[:180] for v in (r.get("values") or [])][: len(unis)]
            vals += ["—"] * (len(unis) - len(vals))
            rows.append({"label": str(r["label"])[:60], "values": vals})
        if not rows:
            raise AIError("Порожнє порівняння")
        out = {"summary": str(data.get("summary", ""))[:300], "rows": rows, "verdict": str(data.get("verdict", ""))[:500]}
        return json.dumps(out, ensure_ascii=False), model

    try:
        raw, cached, model = await get_generic(session, "compare:" + "-".join(str(i) for i in ids), make)
    except AIError as e:
        log.error("AI compare error: %s", e)
        await log_event(session, _uid(user), "ai_error", "compare")
        raise HTTPException(status_code=502, detail=AI_BUSY)
    await log_event(session, _uid(user), "compare", "-".join(str(i) for i in ids))
    return {"universities": [_uni_dict(u) for u in unis], **json.loads(raw), "cached": cached, "model": model, "disclaimer": DISCLAIMER}


@router.get("/checklist")
async def admission_checklist(
    country_id: int = Query(...),
    session: AsyncSession = Depends(get_session),
    user: dict = Depends(require_user),
):
    country = await session.get(Country, country_id)
    if not country:
        raise HTTPException(status_code=404, detail="Країну не знайдено")

    async def make() -> tuple[str, str]:
        text, model = await generate(
            CHECKLIST_SYSTEM,
            [{"role": "user", "content": f"Країна вступу: {country.name}. Абітурієнт з України."}],
            max_tokens=3000,
            temperature=0.4,
            json_mode=True,
        )
        data = extract_json(text)
        items = []
        for it in data.get("items") or []:
            if isinstance(it, dict) and it.get("title"):
                items.append({"title": str(it["title"])[:90], "detail": str(it.get("detail", ""))[:220]})
        if len(items) < 3:
            raise AIError("Чекліст занадто короткий")
        return json.dumps({"items": items[:12]}, ensure_ascii=False), model

    try:
        raw, cached, model = await get_generic(session, f"checklist:{country.code}", make)
    except AIError as e:
        log.error("AI checklist error: %s", e)
        await log_event(session, _uid(user), "ai_error", "checklist")
        raise HTTPException(status_code=502, detail=AI_BUSY)
    await log_event(session, _uid(user), "checklist", country.code)
    return {
        "country": {"id": country.id, "name": country.name, "flag": country.flag},
        **json.loads(raw),
        "cached": cached,
        "disclaimer": DISCLAIMER,
    }
