import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    # Секрет для перевірки, що запити на webhook приходять саме від Telegram
    WEBHOOK_SECRET: str = os.getenv("WEBHOOK_SECRET", "")
    # Render сам підставляє RENDER_EXTERNAL_URL, локально можна задати BASE_URL
    BASE_URL: str = (os.getenv("BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")


settings = Settings()
