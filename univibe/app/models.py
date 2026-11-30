from datetime import date as dt_date
from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# Telegram ID не влазять в 32 біти; в SQLite потрібен Integer
BigId = BigInteger().with_variant(Integer, "sqlite")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Country(Base):
    __tablename__ = "countries"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(2), unique=True)  # UA, PL, CZ, DE
    name: Mapped[str] = mapped_column(String(100))
    flag: Mapped[str] = mapped_column(String(8), default="")


class City(Base):
    __tablename__ = "cities"
    __table_args__ = (UniqueConstraint("country_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    country_id: Mapped[int] = mapped_column(ForeignKey("countries.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))

    country: Mapped[Country] = relationship()


class University(Base):
    __tablename__ = "universities"
    __table_args__ = (UniqueConstraint("city_id", "name"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    city_id: Mapped[int] = mapped_column(ForeignKey("cities.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    short_name: Mapped[str] = mapped_column(String(50), default="")
    kind: Mapped[str] = mapped_column(String(20), default="university")  # university | college
    website: Mapped[str | None] = mapped_column(String(200), nullable=True)

    city: Mapped[City] = relationship()


class AnswerCache(Base):
    """Кеш відповідей ШІ на питання про заклад, щоб не витрачати токени на повтори."""

    __tablename__ = "answer_cache"
    __table_args__ = (UniqueConstraint("university_id", "question_key", "lang"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    university_id: Mapped[int] = mapped_column(ForeignKey("universities.id"), index=True)
    question_key: Mapped[str] = mapped_column(String(40))
    lang: Mapped[str] = mapped_column(String(5), default="uk")
    answer: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class GenericCache(Base):
    """Кеш для порівнянь, чеклістів та іншого, що не прив'язане до одного питання про один заклад."""

    __tablename__ = "generic_cache"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(120), unique=True)  # compare:1-2-3, checklist:PL
    answer: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(100), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigId, primary_key=True, autoincrement=False)  # Telegram ID
    first_name: Mapped[str] = mapped_column(String(100), default="")
    username: Mapped[str | None] = mapped_column(String(100), nullable=True)
    notify: Mapped[bool] = mapped_column(Boolean, default=False)  # дозвіл на нагадування від бота
    profile: Mapped[str] = mapped_column(Text, default="")  # JSON з відповідями анкети
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Favorite(Base):
    __tablename__ = "favorites"
    __table_args__ = (UniqueConstraint("user_id", "university_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigId, index=True)
    university_id: Mapped[int] = mapped_column(ForeignKey("universities.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Report(Base):
    """Скарга користувача на неточну відповідь Коті."""

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigId, index=True)
    university_id: Mapped[int] = mapped_column(ForeignKey("universities.id"), index=True)
    question_key: Mapped[str] = mapped_column(String(40))
    comment: Mapped[str] = mapped_column(String(300), default="")
    handled: Mapped[bool] = mapped_column(Boolean, default=False)  # кеш уже скинуто
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Event(Base):
    """Простенька аналітика: що тиснуть, де кидають анкету, скільки помилок ШІ."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(BigId, nullable=True)
    name: Mapped[str] = mapped_column(String(40), index=True)
    meta: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class Deadline(Base):
    """Дедлайни вступної кампанії. Заповнює адмін (офіційні дати), ШІ їх не вигадує."""

    __tablename__ = "deadlines"

    id: Mapped[int] = mapped_column(primary_key=True)
    country_id: Mapped[int | None] = mapped_column(ForeignKey("countries.id"), nullable=True)  # None = для всіх
    title: Mapped[str] = mapped_column(String(200))
    due: Mapped[dt_date] = mapped_column(Date, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    url: Mapped[str | None] = mapped_column(String(300), nullable=True)

    country: Mapped[Country | None] = relationship()


class ReminderSent(Base):
    __tablename__ = "reminders_sent"
    __table_args__ = (UniqueConstraint("deadline_id", "user_id", "kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    deadline_id: Mapped[int] = mapped_column(ForeignKey("deadlines.id"))
    user_id: Mapped[int] = mapped_column(BigId)
    kind: Mapped[str] = mapped_column(String(10))  # week | day
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
