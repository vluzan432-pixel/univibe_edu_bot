# UniVibe
Telegram Mini App для пошуку коледжів і університетів з ШІ-маскотом Котя.

## Етапи
1. Скелет, webhook, /health, деплой (готово)
2. База даних + ШІ-сервіс Коті (готово)
3. Фронтенд Mini App + анімований маскот Котя (готово)
4. Анкета «Підбери мені ВНЗ» + чат із Котею в картці закладу (цей архів)

## Змінні середовища (Render -> Environment)
| Змінна | Призначення |
|---|---|
| BOT_TOKEN | токен від @BotFather |
| WEBHOOK_SECRET | літери, цифри, _ і - |
| DATABASE_URL | рядок підключення Neon/Supabase (PostgreSQL) |
| AI_PROVIDER | gemini / openai / anthropic |
| AI_API_KEY | ключ ШІ-провайдера |
| AI_MODEL | модель (за замовчуванням gemini-3.5-flash-lite); можна кілька через кому, вони пробуються по черзі |
| ADMIN_TOKEN | твій секрет для тестів у /docs |

## API (див. /docs)
- GET /api/countries, /api/cities?country_id=, /api/universities?city_id=&q=, /api/questions
- POST /api/universities/{id}/ask  {"question_key": "cost"}  (потрібна авторизація)
- POST /api/match  {"country_id":1,"interests":"дизайн","scores":"","budget":"low"}  (топ-3 від Коті)
- POST /api/universities/{id}/chat  {"message": "...", "history": []}  (чат у контексті закладу)
- POST /api/kotya/chat  {"message": "..."}  (потрібна авторизація)

Авторизація: заголовок X-Telegram-Init-Data (з Mini App) або X-Admin-Token (для тестів).
