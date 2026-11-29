# UniVibe Mini App (React + Vite + Tailwind + Framer Motion)

Локально (потрібен Node 18+):
    cd webapp
    npm install
    npm run dev        # http://localhost:5173, /api проксіюється на :8000

Продакшн: збірку робить Render командою `npm run build`, результат webapp/dist роздає FastAPI.
Тест у браузері поза Telegram: додай до адреси ?admin=ТВІЙ_ADMIN_TOKEN
