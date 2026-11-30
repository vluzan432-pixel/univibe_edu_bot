import html
import logging

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    BotCommand,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    MenuButtonWebApp,
    Message,
    WebAppInfo,
)

from .analytics import stats as collect_stats
from .config import settings
from .db import SessionLocal

log = logging.getLogger("univibe.bot")

bot = Bot(
    token=settings.BOT_TOKEN or "0:placeholder",
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()
router = Router()


def _open_markup() -> InlineKeyboardMarkup | None:
    if not settings.BASE_URL.startswith("https://"):
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎓 Відкрити UniVibe", web_app=WebAppInfo(url=settings.BASE_URL))]
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: Message):
    # екрануємо ім'я, інакше імена з < > ламають HTML-розмітку
    name = html.escape(message.from_user.first_name) if message.from_user else "друже"
    text = (
        f"Привіт, {name}! 🐱 Я Котя.\n"
        "Допоможу знайти коледж чи університет, розібратися з вимогами "
        "до вступу і підібрати варіанти під твої бали та бюджет."
    )
    await message.answer(text, reply_markup=_open_markup())


@router.message(Command("help"))
async def cmd_help(message: Message):
    text = (
        "Що я вмію 🐾\n"
        "• показати заклади за країною та містом\n"
        "• відповісти на головне: екзамени, ціна, гуртожиток, бали, плюси й мінуси\n"
        "• підібрати топ-3 під твої інтереси, бали й бюджет\n"
        "• відповісти на вільні питання про вступ\n\n"
        "Усе це в застосунку, тисни кнопку нижче."
    )
    await message.answer(text, reply_markup=_open_markup())


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Зведення для адміна (лише для ADMIN_TG_ID)."""
    if not settings.ADMIN_TG_ID or not message.from_user or message.from_user.id != settings.ADMIN_TG_ID:
        await fallback(message)
        return
    async with SessionLocal() as session:
        s = await collect_stats(session)
    u, f = s["users"], s["quiz_funnel_7d"]
    top_q = ", ".join(f"{k} ({c})" for k, c in s["top_questions_30d"]) or "—"
    top_u = "\n".join(f"• {x['name']} ({x['asks']})" for x in s["top_universities_30d"]) or "—"
    rate = f"{int(f['finish_rate'] * 100)}%" if f["finish_rate"] is not None else "—"
    text = (
        "📊 <b>UniVibe</b>\n"
        f"Користувачів: {u['total']} (нових за 7 днів: {u['new_7d']})\n"
        f"Активних: {u['active_24h']} за добу, {u['active_7d']} за тиждень\n"
        f"Нагадування увімкнено: {u['reminders_on']}\n"
        f"У шортлістах: {s['favorites_total']}\n"
        f"Анкета (7 днів): розпочато {f['started']}, завершено {f['finished']} ({rate})\n"
        f"Помилок ШІ (7 днів): {s['ai_errors_7d']}\n"
        f"Скарг без розгляду: {s['open_reports']}\n\n"
        f"Популярні питання: {html.escape(top_q)}\n"
        f"Топ закладів:\n{html.escape(top_u)}"
    )
    await message.answer(text)


# Має бути ОСТАННІМ: ловить усе інше, що юзер напише в чат бота
@router.message()
async def fallback(message: Message):
    await message.answer(
        "Я найкраще працюю в застосунку 🐱 Там я і підберу заклад, і відповім на питання.",
        reply_markup=_open_markup(),
    )


dp.include_router(router)


async def setup_bot_ui() -> None:
    """Команди, опис і кнопка меню (поруч із полем вводу). Викликається на старті, помилки не критичні."""
    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Привітатися з Котею"),
                BotCommand(command="help", description="Що я вмію"),
            ]
        )
        await bot.set_my_short_description("Котя допоможе обрати коледж чи університет і розібратися з вступом 🐱")
        await bot.set_my_description(
            "Я Котя, ШІ-помічник для абітурієнтів 🐱\n"
            "Підкажу заклади за країною та містом, розповім про вступ, ціни й гуртожитки "
            "та підберу топ-3 саме під тебе."
        )
        if settings.BASE_URL.startswith("https://"):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(text="UniVibe", web_app=WebAppInfo(url=settings.BASE_URL))
            )
        log.info("Інтерфейс бота налаштовано")
    except Exception:
        log.exception("Не вдалося налаштувати інтерфейс бота (не критично)")
