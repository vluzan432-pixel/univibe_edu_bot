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

from .config import settings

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
