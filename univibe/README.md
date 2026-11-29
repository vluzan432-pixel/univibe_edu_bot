# UniVibe
Telegram Mini App для пошуку коледжів і університетів з ШІ-маскотом Котя.

## Етапи
1. Скелет, webhook, /health, деплой (готово)
2. База даних + ШІ-сервіс Коті (готово)
3. Фронтенд Mini App + анімований маскот Котя (папка webapp)

## Змінні середовища (Render -> Environment)
| Змінна | Призначення |
|---|---|
| BOT_TOKEN | токен від @BotFather |
| WEBHOOK_SECRET | літери, цифри, _ і - |
| DATABASE_URL | рядок підключення Neon/Supabase (PostgreSQL) |
| AI_PROVIDER | gemini / openai / anthropic |
| AI_API_KEY | ключ ШІ-провайдера |
| AI_MODEL | необов'язково, інакше модель за замовчуванням |
| ADMIN_TOKEN | твій секрет для тестів у /docs |

## API (див. /docs)
- GET /api/countries, /api/cities?country_id=, /api/universities?city_id=&q=, /api/questions
- POST /api/universities/{id}/ask  {"question_key": "cost"}  (потрібна авторизація)
- POST /api/kotya/chat  {"message": "..."}  (потрібна авторизація)

Авторизація: заголовок X-Telegram-Init-Data (з Mini App) або X-Admin-Token (для тестів).
