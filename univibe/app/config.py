import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # --- Telegram / хостинг ---
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")
    # Render сам підставляє RENDER_EXTERNAL_URL, локально можна задати BASE_URL
    BASE_URL: str = (os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    # Нікнейм бота без @ (якщо порожньо, береться автоматично через getMe при старті)
    BOT_USERNAME: str = os.getenv("BOT_USERNAME", "").lstrip("@")
    # Коротка назва Mini App з @BotFather (/newapp). Потрібна для посилань t.me/бот/назва?startapp=...
    APP_SHORT_NAME: str = os.getenv("APP_SHORT_NAME", "")

    # --- База даних ---
    # Порожньо = локальний SQLite (на безкоштовному Render зникає при кожному деплої!)
    # Для постійного зберігання встав рядок підключення Neon/Supabase (PostgreSQL)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    CACHE_TTL_DAYS: int = int(os.getenv("CACHE_TTL_DAYS", "90"))

    # --- ШІ ---
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "gemini").lower()  # провайдер за замовчуванням
    AI_API_KEY: str = os.getenv("AI_API_KEY", "")  # ключ провайдера за замовчуванням
    AI_MODEL: str = os.getenv("AI_MODEL", "")  # старий спосіб: одна або кілька моделей через кому
    AI_BASE_URL: str = os.getenv("AI_BASE_URL", "")  # необов'язково (OpenAI-сумісні сервіси)
    # Новий спосіб: ланцюжок резервних моделей, наприклад
    # gemini:gemini-3.5-flash-lite@15,gemini:gemini-3.1-flash-lite@15,gemini:gemma-4-31b-it@30
    # формат: провайдер:модель@ліміт_запитів_на_хвилину (@ліміт необов'язковий)
    AI_CHAIN: str = os.getenv("AI_CHAIN", "")

    # --- Доступ ---
    # Секрет для тестів через /docs та адмінки (X-Admin-Token або ?token=). Порожньо = вимкнено
    ADMIN_TOKEN: str = os.getenv("ADMIN_TOKEN", "")
    # Telegram ID адміна: дозволяє команду /stats у боті (необов'язково)
    ADMIN_TG_ID: int = int(os.getenv("ADMIN_TG_ID", "0") or 0)
    AI_RATE_LIMIT_PER_MIN: int = int(os.getenv("AI_RATE_LIMIT_PER_MIN", "15"))
    # Денний ліміт запитів на одного користувача (0 = без ліміту). Захист бюджету ШІ.
    AI_DAILY_LIMIT_PER_USER: int = int(os.getenv("AI_DAILY_LIMIT_PER_USER", "150"))
    # Скільки різних користувачів мають поскаржитись на відповідь, щоб кеш скинувся і Котя відповіла заново
    REPORTS_TO_REFRESH: int = int(os.getenv("REPORTS_TO_REFRESH", "2"))

    def api_key(self, provider: str) -> str:
        """Ключ для провайдера: спершу GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY, потім AI_API_KEY."""
        specific = os.getenv(f"{provider.upper()}_API_KEY", "")
        if specific:
            return specific
        return self.AI_API_KEY if provider == self.AI_PROVIDER else ""


settings = Settings()
