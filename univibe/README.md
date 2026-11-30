# UniVibe
Telegram Mini App для пошуку коледжів і університетів з ШІ-маскотом Котя.

## Етапи
1. Скелет, webhook, /health, деплой (готово)
2. База даних + ШІ-сервіс Коті (готово)
3. Фронтенд Mini App + анімований маскот Котя (готово)
4. Анкета «Підбери мені ВНЗ» + чат із Котею в картці закладу (готово)
5. Полірування, вібрація, меню бота, кеш, ліміти, вільний чат, тест у Telegram (цей архів)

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
| AI_DAILY_LIMIT_PER_USER | (необов'язково) денний ліміт ШІ-запитів на юзера, за замовчуванням 150, 0 = без ліміту |

## API (див. /docs)
- GET /api/countries, /api/cities?country_id=, /api/universities?city_id=&q=, /api/questions
- POST /api/universities/{id}/ask  {"question_key": "cost"}  (потрібна авторизація)
- POST /api/match  {"country_id":1,"interests":"дизайн","scores":"","budget":"low"}  (топ-3 від Коті)
- POST /api/universities/{id}/chat  {"message": "...", "history": []}  (чат у контексті закладу)
- POST /api/kotya/chat  {"message": "..."}  (потрібна авторизація)

Авторизація: заголовок X-Telegram-Init-Data (з Mini App) або X-Admin-Token (для тестів).


## Етап 6: ланцюжок ШІ-моделей, шортліст, порівняння, чекліст, дедлайни, аналітика

### Змінні середовища (нові)
| Змінна | Що це |
|---|---|
| AI_CHAIN | Ланцюжок моделей: `gemini:gemini-3.5-flash-lite@15,gemini:gemini-3.1-flash-lite@15,gemini:gemma-4-31b-it@30`. `@N` це ліміт запитів за хвилину (необов'язково). Якщо порожньо, працює старе AI_MODEL |
| GEMINI_API_KEY / OPENAI_API_KEY / ANTHROPIC_API_KEY | Ключі по провайдерах (якщо не задані, береться AI_API_KEY для провайдера AI_PROVIDER) |
| APP_SHORT_NAME | Коротка назва Mini App з @BotFather `/newapp`, для посилань «поділитися» |
| BOT_USERNAME | Нікнейм бота (необов'язково, береться автоматично) |
| ADMIN_TG_ID | Твій Telegram ID: дозволяє команду `/stats` у боті |
| REPORTS_TO_REFRESH | Скільки різних людей мають поскаржитись, щоб відповідь згенерувалась заново (за замовчуванням 2) |

### Адмінка (додай `?token=ТВІЙ_ADMIN_TOKEN` або заголовок `X-Admin-Token`)
- `GET /api/admin/stats`: користувачі, активність, воронка анкети, топ питань і закладів
- `GET /api/admin/reports`: скарги на відповіді
- `GET /api/admin/ai/status`: стан ланцюжка моделей (хто на паузі через ліміт)
- `POST /api/admin/ai/probe`: тестовий запит до кожної моделі (перевірка ключів і назв)
- `POST /api/admin/ai/reset`: зняти всі паузи
- `POST /api/admin/universities`: масовий імпорт закладів (JSON-масив)
- `POST /api/admin/deadlines`, `DELETE /api/admin/deadlines/{id}`: дедлайни вступної кампанії
- `GET /api/admin/cron/remind`: розсилка нагадувань (cron раз на день)
- `GET /api/admin/cron/warm`: прогрів кешу відповідей (cron кожні 10 хв, поки `remaining` не стане 0)
