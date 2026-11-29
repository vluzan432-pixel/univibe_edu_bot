"""Стартові дані. Тут лише назви, міста й офіційні сайти.
Усі подробиці (ціни, бали, вимоги) Котя генерує за запитом і кешує в базі.
Список легко розширювати: додай рядок і задеплой, дублі пропускаються."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import City, Country, University

# (код, назва, прапор)
COUNTRIES = [
    ("UA", "Україна", "🇺🇦"),
    ("PL", "Польща", "🇵🇱"),
    ("CZ", "Чехія", "🇨🇿"),
    ("DE", "Німеччина", "🇩🇪"),
]

# (код країни, місто, назва закладу, скорочення, тип, сайт)
UNIVERSITIES = [
    ("UA", "Київ", "Київський національний університет імені Тараса Шевченка", "КНУ", "university", "https://knu.ua"),
    ("UA", "Київ", "КПІ імені Ігоря Сікорського", "КПІ", "university", "https://kpi.ua"),
    ("UA", "Київ", "Національний університет «Києво-Могилянська академія»", "НаУКМА", "university", "https://www.ukma.edu.ua"),
    ("UA", "Київ", "Київський національний університет культури і мистецтв", "КНУКіМ", "university", "https://knukim.edu.ua"),
    ("UA", "Львів", "Національний університет «Львівська політехніка»", "Львівська політехніка", "university", "https://lpnu.ua"),
    ("UA", "Львів", "Львівський національний університет імені Івана Франка", "ЛНУ", "university", "https://lnu.edu.ua"),
    ("UA", "Харків", "Харківський національний університет імені В. Н. Каразіна", "ХНУ", "university", "https://karazin.ua"),
    ("UA", "Харків", "Національний технічний університет «Харківський політехнічний інститут»", "ХПІ", "university", None),
    ("PL", "Варшава", "Варшавський університет", "UW", "university", "https://www.uw.edu.pl"),
    ("PL", "Варшава", "Варшавська політехніка", "PW", "university", "https://www.pw.edu.pl"),
    ("PL", "Краків", "Ягеллонський університет", "UJ", "university", "https://www.uj.edu.pl"),
    ("PL", "Краків", "Академія гірництва і металургії (AGH)", "AGH", "university", "https://www.agh.edu.pl"),
    ("CZ", "Прага", "Карлів університет", "UK", "university", "https://cuni.cz"),
    ("CZ", "Прага", "Чеський технічний університет (ČVUT)", "ČVUT", "university", "https://www.cvut.cz"),
    ("CZ", "Брно", "Масариків університет", "MUNI", "university", "https://www.muni.cz"),
    ("DE", "Мюнхен", "Технічний університет Мюнхена (TUM)", "TUM", "university", "https://www.tum.de"),
    ("DE", "Мюнхен", "Мюнхенський університет Людвіга-Максиміліана (LMU)", "LMU", "university", "https://www.lmu.de"),
    ("DE", "Берлін", "Університет імені Гумбольдтів", "HU", "university", "https://www.hu-berlin.de"),
    ("DE", "Берлін", "Берлінський технічний університет (TU Berlin)", "TU Berlin", "university", "https://www.tu.berlin"),
]


async def seed_if_needed(session: AsyncSession) -> None:
    countries: dict[str, Country] = {}
    for code, name, flag in COUNTRIES:
        row = await session.scalar(select(Country).where(Country.code == code))
        if not row:
            row = Country(code=code, name=name, flag=flag)
            session.add(row)
            await session.flush()
        countries[code] = row

    cities: dict[tuple[str, str], City] = {}
    for code, city_name, uni_name, short, kind, site in UNIVERSITIES:
        key = (code, city_name)
        if key not in cities:
            city = await session.scalar(
                select(City).where(City.country_id == countries[code].id, City.name == city_name)
            )
            if not city:
                city = City(country_id=countries[code].id, name=city_name)
                session.add(city)
                await session.flush()
            cities[key] = city
        city = cities[key]

        exists = await session.scalar(
            select(University.id).where(University.city_id == city.id, University.name == uni_name)
        )
        if not exists:
            session.add(University(city_id=city.id, name=uni_name, short_name=short, kind=kind, website=site))

    await session.commit()
