from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from .config import settings

bot = Bot(
    token=settings.BOT_TOKEN or "0:placeholder",
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()
router = Router()
dp.include_router(router)


@router.message(CommandStart())
async def cmd_start(message: Message):
    name = message.from_user.first_name if message.from_user else "друже"
    text = (
        f"Привіт, {name}! 🐱 Я Котя.\n"
        "Допоможу знайти коледж чи університет, розібратися з вимогами "
        "до вступу і підібрати варіанти під твої бали та бюджет."
    )

    markup = None
    if settings.BASE_URL.startswith("https://"):
        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🎓 Відкрити UniVibe",
                        web_app=WebAppInfo(url=settings.BASE_URL),
                    )
                ]
            ]
        )

    await message.answer(text, reply_markup=markup)
