import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # --- Telegram / хостинг ---
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")
    # Render сам підставляє RENDER_EXTERNAL_URL, локально можна задати BASE_URL
    BASE_URL: str = (os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")

    # --- База даних ---
    # Порожньо = локальний SQLite (на безкоштовному Render зникає при кожному деплої!)
    # Для постійного зберігання встав рядок підключення Neon/Supabase (PostgreSQL)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    CACHE_TTL_DAYS: int = int(os.getenv("CACHE_TTL_DAYS", "90"))

    # --- ШІ ---
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "gemini").lower()  # gemini | openai | anthropic
    AI_API_KEY: str = os.getenv("AI_API_KEY", "")
    AI_MODEL: str = os.getenv("AI_MODEL", "")  # порожньо = модель за замовчуванням для провайдера
    AI_BASE_URL: str = os.getenv("AI_BASE_URL", "")  # необов'язково (OpenAI-сумісні сервіси)

    # --- Доступ ---
    # Секрет для тестів через /docs (заголовок X-Admin-Token). Порожньо = вимкнено
    ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "")
    AI_RATE_LIMIT_PER_MIN: int = int(os.getenv("AI_RATE_LIMIT_PER_MIN", "15"))
    # Денний ліміт запитів на одного користувача (0 = без ліміту). Захист бюджету ШІ.
    AI_DAILY_LIMIT_PER_USER: int = int(os.getenv("AI_DAILY_LIMIT_PER_USER", "150"))


settings = Settings()
