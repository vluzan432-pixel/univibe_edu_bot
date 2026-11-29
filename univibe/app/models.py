from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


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
