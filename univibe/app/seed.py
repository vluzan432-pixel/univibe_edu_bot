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
    # --- Україна: ще заклади ---
    ("UA", "Київ", "Київський національний економічний університет імені Вадима Гетьмана", "КНЕУ", "university", "https://kneu.edu.ua"),
    ("UA", "Київ", "Національний авіаційний університет", "НАУ", "university", "https://nau.edu.ua"),
    ("UA", "Київ", "Київський столичний університет імені Бориса Грінченка", "КУБГ", "university", "https://kubg.edu.ua"),
    ("UA", "Львів", "Український католицький університет", "УКУ", "university", "https://ucu.edu.ua"),
    ("UA", "Харків", "Харківський національний університет радіоелектроніки", "ХНУРЕ", "university", "https://nure.ua"),
    ("UA", "Дніпро", "Дніпровський національний університет імені Олеся Гончара", "ДНУ", "university", "https://dnu.dp.ua"),
    ("UA", "Дніпро", "Національний технічний університет «Дніпровська політехніка»", "НТУ ДП", "university", "https://nmu.org.ua"),
    ("UA", "Одеса", "Одеський національний університет імені І. І. Мечникова", "ОНУ", "university", "https://onu.edu.ua"),
    ("UA", "Одеса", "Національний університет «Одеська політехніка»", "ОП", "university", "https://op.edu.ua"),
    ("UA", "Вінниця", "Вінницький національний технічний університет", "ВНТУ", "university", "https://vntu.edu.ua"),
    ("UA", "Чернівці", "Чернівецький національний університет імені Юрія Федьковича", "ЧНУ", "university", "https://chnu.edu.ua"),
    # --- Польща ---
    ("PL", "Варшава", "Школа головна торгівлі (SGH)", "SGH", "university", "https://www.sgh.waw.pl"),
    ("PL", "Краків", "Краківський економічний університет", "UEK", "university", "https://www.uek.krakow.pl"),
    ("PL", "Краків", "Краківська політехніка", "PK", "university", "https://www.pk.edu.pl"),
    ("PL", "Вроцлав", "Вроцлавська політехніка", "PWr", "university", "https://pwr.edu.pl"),
    ("PL", "Вроцлав", "Вроцлавський університет", "UWr", "university", "https://uwr.edu.pl"),
    ("PL", "Гданськ", "Гданська політехніка", "PG", "university", "https://pg.edu.pl"),
    ("PL", "Гданськ", "Гданський університет", "UG", "university", "https://ug.edu.pl"),
    ("PL", "Познань", "Університет імені Адама Міцкевича в Познані", "UAM", "university", "https://amu.edu.pl"),
    ("PL", "Познань", "Познанська політехніка", "PUT", "university", "https://put.poznan.pl"),
    ("PL", "Лодзь", "Лодзька політехніка", "PŁ", "university", "https://p.lodz.pl"),
    ("PL", "Лодзь", "Лодзький університет", "UŁ", "university", "https://www.uni.lodz.pl"),
    # --- Чехія ---
    ("CZ", "Прага", "Вища школа економіки в Празі (VŠE)", "VŠE", "university", "https://www.vse.cz"),
    ("CZ", "Брно", "Брненський технічний університет (VUT)", "VUT", "university", "https://www.vut.cz"),
    ("CZ", "Брно", "Мендельський університет у Брно", "MENDELU", "university", "https://mendelu.cz"),
    ("CZ", "Острава", "Технічний університет Остравы (VŠB-TUO)", "VŠB", "university", "https://www.vsb.cz"),
    ("CZ", "Оломоуць", "Університет Палацького в Оломоуці", "UPOL", "university", "https://www.upol.cz"),
    # --- Німеччина ---
    ("DE", "Берлін", "Вільний університет Берліна (FU Berlin)", "FU", "university", "https://www.fu-berlin.de"),
    ("DE", "Гейдельберг", "Гейдельберзький університет", "Heidelberg", "university", "https://www.uni-heidelberg.de"),
    ("DE", "Аахен", "Рейнсько-Вестфальський технічний університет Аахена (RWTH)", "RWTH", "university", "https://www.rwth-aachen.de"),
    ("DE", "Гамбург", "Гамбурзький університет", "UHH", "university", "https://www.uni-hamburg.de"),
    ("DE", "Дрезден", "Технічний університет Дрездена (TU Dresden)", "TUD", "university", "https://tu-dresden.de"),
    ("DE", "Карлсруе", "Технологічний інститут Карлсруе (KIT)", "KIT", "university", "https://www.kit.edu"),
    ("DE", "Франкфурт-на-Майні", "Університет імені Йоганна Вольфганга Гете (Франкфурт)", "Goethe-Uni", "university", "https://www.uni-frankfurt.de"),
]

async def import_rows(session: AsyncSession, rows: list[dict]) -> dict:
    """Додає заклади (дублі пропускає). rows: {country_code, city, name, short_name, kind, website,
    country_name?, flag?}. Країну створює, лише якщо передано country_name. Використовує і стартовий сід, і адмінка."""
    added, skipped, errors = 0, 0, []
    countries: dict[str, Country] = {}
    cities: dict[tuple[int, str], City] = {}

    for r in rows:
        code = str(r.get("country_code", "")).upper()
        name = str(r.get("name", "")).strip()
        city_name = str(r.get("city", "")).strip()
        if not (code and name and city_name):
            errors.append(f"Пропущено рядок без країни, міста чи назви: {r}")
            continue

        country = countries.get(code)
        if not country:
            country = await session.scalar(select(Country).where(Country.code == code))
            if not country and r.get("country_name"):
                country = Country(code=code, name=r["country_name"], flag=r.get("flag", ""))
                session.add(country)
                await session.flush()
            if not country:
                errors.append(f"Невідома країна {code} для «{name}» (додай country_name і flag)")
                continue
            countries[code] = country

        ckey = (country.id, city_name)
        city = cities.get(ckey)
        if not city:
            city = await session.scalar(select(City).where(City.country_id == country.id, City.name == city_name))
            if not city:
                city = City(country_id=country.id, name=city_name)
                session.add(city)
                await session.flush()
            cities[ckey] = city

        exists = await session.scalar(select(University.id).where(University.city_id == city.id, University.name == name))
        if exists:
            skipped += 1
            continue
        kind = r.get("kind") if r.get("kind") in ("university", "college") else "university"
        session.add(
            University(
                city_id=city.id,
                name=name[:200],
                short_name=str(r.get("short_name") or "")[:50],
                kind=kind,
                website=(r.get("website") or None),
            )
        )
        await session.flush()
        added += 1

    await session.commit()
    return {"added": added, "skipped": skipped, "errors": errors}


async def seed_if_needed(session: AsyncSession) -> None:
    for code, name, flag in COUNTRIES:
        if not await session.scalar(select(Country).where(Country.code == code)):
            session.add(Country(code=code, name=name, flag=flag))
    await session.commit()

    rows = [
        {"country_code": c, "city": city, "name": n, "short_name": sh, "kind": k, "website": w}
        for c, city, n, sh, k, w in UNIVERSITIES
    ]
    await import_rows(session, rows)
