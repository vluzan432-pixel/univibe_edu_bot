import logging
from contextlib import asynccontextmanager
from pathlib import Path

from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .admin import router as admin_router
from .api import router as api_router
from .bot import bot, dp, setup_bot_ui
from .config import settings
from .db import SessionLocal, engine, init_db
from .seed import seed_if_needed

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("univibe")

WEBHOOK_PATH = "/webhook"
DIST_DIR = Path("webapp/dist")  # збірка React (її робить Render у buildCommand)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # База: створюємо таблиці й наповнюємо стартовими даними
    try:
        await init_db()
        async with SessionLocal() as session:
            await seed_if_needed(session)
        log.info("База готова")
    except Exception:
        log.exception("Помилка ініціалізації бази")

    if settings.BASE_URL and settings.BOT_TOKEN:
        url = f"{settings.BASE_URL}{WEBHOOK_PATH}"
        try:
            await bot.set_webhook(
                url=url,
                secret_token=settings.WEBHOOK_SECRET or None,
                drop_pending_updates=True,
                allowed_updates=dp.resolve_used_update_types(),
            )
            log.info("Webhook set: %s", url)
        except Exception:
            log.exception("Не вдалося встановити webhook")
        await setup_bot_ui()
        if not settings.BOT_USERNAME:
            try:
                settings.BOT_USERNAME = (await bot.get_me()).username or ""
            except Exception:
                log.exception("Не вдалося отримати нікнейм бота")
    else:
        log.warning("BASE_URL або BOT_TOKEN не задані, webhook не встановлено")
    yield
    # Webhook НЕ видаляємо при зупинці: Render часто перезапускає інстанс
    await bot.session.close()
    await engine.dispose()


app = FastAPI(title="UniVibe", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=800)
app.include_router(api_router)
app.include_router(admin_router)

_NO_CACHE_PREFIXES = ("/api", "/docs", "/openapi", "/redoc", "/health", "/webhook")


@app.middleware("http")
async def cache_headers(request: Request, call_next):
    """Файли у /assets мають хеш у назві, тож кешуємо їх назавжди.
    index.html завжди перевіряємо заново, інакше Telegram показує стару версію після деплою."""
    response = await call_next(request)
    if request.method == "GET" and response.status_code == 200 and "cache-control" not in response.headers:
        path = request.url.path
        if path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif not path.startswith(_NO_CACHE_PREFIXES):
            response.headers["Cache-Control"] = "no-cache"
    return response


@app.api_route("/health", methods=["GET", "HEAD"])
async def health():
    return {"status": "ok"}


@app.post(WEBHOOK_PATH)
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    if settings.WEBHOOK_SECRET and x_telegram_bot_api_secret_token != settings.WEBHOOK_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")
    update = Update.model_validate(await request.json(), context={"bot": bot})
    await dp.feed_update(bot, update)
    return {"ok": True}


# --- Mini App (має бути ПІСЛЯ всіх API-маршрутів) ---
if DIST_DIR.exists():
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="webapp")
else:
    PLACEHOLDER = """<!doctype html>
<html lang="uk"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<title>UniVibe</title>
<style>
  body{font-family:system-ui,sans-serif;display:grid;place-items:center;min-height:100vh;margin:0;
       background:var(--tg-theme-bg-color,#fff);color:var(--tg-theme-text-color,#000);text-align:center}
</style></head>
<body><div><div style="font-size:64px">🐱</div><h2 id="t">UniVibe</h2><p>Скоро тут буде магія</p></div>
<script>
  const tg = window.Telegram.WebApp; tg.ready(); tg.expand();
  const u = tg.initDataUnsafe && tg.initDataUnsafe.user;
  if (u) document.getElementById('t').textContent = 'Привіт, ' + u.first_name + '!';
</script></body></html>"""

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return PLACEHOLDER
