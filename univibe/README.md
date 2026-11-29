# UniVibe
Telegram Mini App для пошуку коледжів і університетів з ШІ-маскотом Котя.

## Етап 1: запуск
1. Створи бота в @BotFather, збережи токен.
2. Залий проєкт на GitHub (файл .env не заливати).
3. Render: New -> Blueprint -> обери репозиторій. Задай BOT_TOKEN і WEBHOOK_SECRET
   (WEBHOOK_SECRET: лише літери, цифри, _ і -).
4. cron-job.org: GET https://<твій-сервіс>.onrender.com/health кожні 10 хвилин.

## Локальний запуск (за бажанням)
    pip install -r requirements.txt
    cp .env.example .env   # заповни BOT_TOKEN
    uvicorn app.main:app --reload
