# 🎨 AglowSchalker — Artist Promotion & Lead Hunter Suite (100% Free Stack)

Полностью бесплатная автоматизированная система для старта и заработка 2D-художника **AglowSchalker** (`schalker.work@gmail.com`) на западном (Reddit, Bluesky, Cara, DeviantArt, ArtStation, VGen) и русскоязычном рынке (Telegram, Boosty, Kwork).

---

## 📦 Что уже готово и настроено под AglowSchalker:

1. **Единый профиль и прайс-матрица** — [`config/artist_profile.json`](file:///home/xonar/job/artist/config/artist_profile.json)
   - Никнейм: **`AglowSchalker`** (`aglowschalker` — единый на всех площадках, включая существующий DeviantArt)
   - Почта: `schalker.work@gmail.com`
   - Точный прайс из `прайс.png`: **Sketch** (`$5–$30`) / **Flat Color** (`$10–$60`) / **Full Render** (`$25–$75`)
   - Строгое ограничение: **SFW Only (без 18+)**, в том числе на уровне жёсткого фильтра вотчера заказов.

2. **Готовые файлы для загрузки на платформы (папка `assets/export/`)**:
   - `avatar_pfp.png` — аватарка 1000×1000 из `pfp.png`
   - `banner_1500x500.jpg` — готовый баннер 1500×500 для шапки Bluesky / Cara / Reddit / Boosty
   - `commission_sheet.jpg` — официальный прайс-лист
   - `reddit_for_hire_collage.jpg` — 2×2 коллаж из 4 лучших артов для постов `[For Hire]` на Reddit

3. **Портфолио, вотермарки и Sketch ➔ Final WIPs** — [`site/index.html`](file:///home/xonar/job/artist/site/index.html)
   - Отобраны и обработаны **22 чистых SFW-арта** + **2 наглядных WIP-сравнения (Sketch ➔ Final Render)** в галерее с защитной вотермаркой `© AglowSchalker • No AI / Do Not Repost`.
   - Интерактивный калькулятор с выбором **Render Style** (`Sketch` / `Flat Color` / `Full Render`), формата (`Up to Shoulder` .. `Full Body`), количества персонажей и допов, с кнопками отправки на `schalker.work@gmail.com` или в Telegram.

4. **Готовые тексты для копипаста, чек-лист регистрации и памятка художника**:
   - [`HANDOFF_GUIDE.md`](file:///home/xonar/job/artist/HANDOFF_GUIDE.md) — простая инструкция для художника (как отвечать на заказы и безопасно принимать оплату).
   - [`data/platform_checklist.md`](file:///home/xonar/job/artist/data/platform_checklist.md) — статус доступности `AglowSchalker` по всем платформам + ссылки.
   - [`data/profile_kit.md`](file:///home/xonar/job/artist/data/profile_kit.md) — готовые Bio (EN/RU), закреплённый пост `[For Hire]` и Terms of Service (ToS).
   - [`data/social_posts_queue.md`](file:///home/xonar/job/artist/data/social_posts_queue.md) — заголовки, сабреддиты и хэштеги под каждый загруженный арт.

---

## 🛠 Команды пульта (`artist_cli.py`)

| Команда | Что делает |
| :--- | :--- |
| `python3 artist_cli.py doctor` | Полная тихая проверка всех модулей (сайт, ИИ, ТГ, вотчер) без спама в ТГ |
| `python3 artist_cli.py setup` | Прогнать весь пайплайн обновления после изменения настроек или добавления новых артов |
| `python3 artist_cli.py check <ник>` | Проверить доступность никнейма по всем арт-платформам |
| `python3 artist_cli.py art` | Обработать картинки из `assets/raw_art/` (вотермарка + оптимизация + обновление сайта) |
| `python3 artist_cli.py profile` | Сгенерировать тексты профилей (EN/RU), прайс-лист и Terms of Service |
| `python3 artist_cli.py analyze` | Живая аналитика спроса и реальных бюджетов заказчиков на Reddit (без 18+) |
| `python3 artist_cli.py hunt` | Тихий поиск свежих SFW-заказов (добавьте `--send` для отправки в ТГ) |
| `python3 artist_cli.py post` | Предпросмотр авто-постинга портфолио в Bluesky/ТГ (`--publish` для отправки) |
| `python3 artist_cli.py watch` | Запустить бесконечный мониторинг заказов 24/7 с отправкой в Telegram |
| `python3 artist_cli.py serve` | Открыть сайт-портфолио с калькулятором локально на `http://localhost:8080` |

---

## 📲 Как подключить Telegram и бесплатный ИИ (за 2 минуты)

1. `cp .env.example .env`
2. В `@BotFather` создать бота -> вставить токен в `TELEGRAM_BOT_TOKEN`, а ID чата (группы с подругой) в `TELEGRAM_CHAT_ID`.
3. (Опционально) Получить бесплатный ключ Gemini API на `https://aistudio.google.com/app/apikey` -> вписать в `GEMINI_API_KEY`.

---

## 🌐 Как бесплатно выложить сайт-портфолио в интернет ($0 навсегда)

1. Зарегистрировать GitHub на **`aglowschalker`** (почта `schalker.work@gmail.com`).
2. Залить репозиторий на GitHub и включить **Settings -> Pages -> Deploy from a branch** (`main` / папка `/site`).
3. Сайт сразу откроется по адресу `https://aglowschalker.github.io/portfolio/` (или `<имя-репо>`), а [`.github/workflows/watcher_and_pages.yml`](file:///home/xonar/job/artist/.github/workflows/watcher_and_pages.yml) будет каждые 15 минут автоматически искать свежие заказы в облаке.
