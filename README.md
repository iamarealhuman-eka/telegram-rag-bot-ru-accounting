# Telegram RAG Bot for Russian Accounting Standards (PBU / FSBU)

Telegram bot with a **hybrid Retrieval-Augmented Generation** pipeline: local FAISS knowledge base over Russian PBU / FSBU accounting standards, GPT‑4o‑mini answer generation with conversation memory, GPT‑4o‑mini Vision for OCR on user-sent images, and an automatic **DuckDuckGo fallback to official legal sources** (Consultant, pravo.gov.ru, Garant, Kontur.Normativ) for time-sensitive regulatory questions.

Ships in **two interchangeable implementations** of the same architecture:

- `bot_openai/` — direct OpenAI SDK
- `bot_proxy/` — raw HTTP against any OpenAI-compatible endpoint (ProxyAPI, local vLLM, LM Studio, etc.)

> Russian version below · [Русская версия ниже](#русская-версия)

---

## Why this project

Russian accounting standards (ПБУ / ФСБУ) change every year — models trained even a few months ago hallucinate on effective dates, replacement standards, and orders of the Ministry of Finance. A pure LLM cannot be trusted here; a pure RAG over a static snapshot goes stale within weeks.

This bot solves the problem with a three-layer strategy:

1. **Local FAISS index** over a curated knowledge base (a PBU 2026 registry + domain samples) — fast, cheap, always-on.
2. **Explicit staleness disclaimer** injected into every answer via the system prompt.
3. **On-demand web enrichment**: a keyword detector routes any PBU / FSBU / accounting question to DuckDuckGo, filters for six official legal domains, and appends verified links to the answer.

The result: a bot that answers immediately from its own base, but always shows the user where to verify the current wording.

---

## Features

| Feature | Detail |
|---|---|
| RAG over your `.txt` documents | Auto-chunked (~6000 chars), FAISS `IndexFlatL2`, `text-embedding-3-small` (1536-dim) |
| Vision / OCR | Send a photo, optionally with a caption — the bot extracts text and answers via RAG |
| Conversation memory | Last 10 turns per user; `/clear` to reset |
| Official-source enrichment | Auto-triggers on PBU/FSBU/bookkeeping keywords, whitelists 6 legal domains |
| Two API modes | OpenAI SDK **or** any OpenAI-compatible HTTP endpoint |
| Structured logging | All queries, retrievals, and API calls are logged (locally, not committed) |
| Commands | `/start`, `/help`, `/ask`, `/ingest`, `/stats`, `/clear`, `/test` (proxy only) |

## Architecture

```
User → Telegram (aiogram 3.x)
         │
         ▼
    RAG Pipeline
         │
   ┌─────┴──────────────────────────────┐
   ▼                                    ▼
Retriever                          Web search
   │                                    │  (PBU-related only)
   ▼                                    ▼
FAISS VectorStore              DuckDuckGo → whitelist
(IndexFlatL2, 1536d)                     │
   │                                    │
   └─────────┬──────────────────────────┘
             ▼
        Prompt assembly (system + history + context)
             │
             ▼
   OpenAI SDK  ─or─  HTTP → OpenAI-compatible endpoint
             │
             ▼
        Answer + official sources → Telegram
```

## Project layout

```
rag_bot/
├── bot_openai/              # Version 1 — OpenAI SDK
│   ├── bot.py               # aiogram handlers
│   ├── config.py            # env loading + prompts
│   └── rag/
│       ├── embedder.py      # OpenAI embeddings
│       ├── vectorstore.py   # FAISS
│       ├── retriever.py     # Top-K search + context assembly
│       ├── pipeline.py      # Full RAG orchestration
│       └── web_search.py    # DuckDuckGo → official-source filter
│
├── bot_proxy/               # Version 2 — HTTP to any OpenAI-compatible endpoint
│   └── … same layout, HTTP-based
│
├── data/
│   └── docs/                # Your knowledge base (.txt files)
│       ├── pbu_2026.txt     # Russian PBU registry as of Feb 2026
│       └── sample1..5.txt   # Domain samples
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/iamarealhuman-eka/telegram-rag-bot-ru-accounting.git
cd telegram-rag-bot-ru-accounting

python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate

pip install -r bot_openai/requirements.txt   # or bot_proxy/requirements.txt
```

## Configure

Copy `.env.example` to `.env` in the repo root and fill in the values:

```bash
cp .env.example .env
```

| Variable | Required by | Description |
|---|---|---|
| `TELEGRAM_TOKEN` | both | Bot token from [@BotFather](https://t.me/BotFather) |
| `OPENAI_API_KEY` | `bot_openai` | https://platform.openai.com/api-keys |
| `PROXY_API_URL` | `bot_proxy` | Any OpenAI-compatible base URL, e.g. `https://api.proxyapi.ru/openai/v1` |
| `PROXY_API_KEY` | `bot_proxy` | Auth token for the endpoint above |
| `ENABLE_OFFICIAL_SOURCES_SEARCH` | both | `true` / `false` — enable DuckDuckGo enrichment for PBU questions |

The root `.env` is picked up by both bots; if you also place a `.env` inside `bot_openai/` or `bot_proxy/`, it overrides the root file for that bot only.

## Run

```bash
# OpenAI SDK version
cd bot_openai
python bot.py

# — or — OpenAI-compatible HTTP version
cd bot_proxy
python bot.py
```

On first run, send `/ingest` in Telegram to build the FAISS index from `data/docs/`.

## Usage

- Free-text question → RAG over your base + conversation memory.
- `/ask <question>` → explicit RAG query.
- Send a photo (optionally with a caption) → Vision extracts text; if there was a caption, the bot also answers via RAG.
- `/stats` → index size, models in use, your history length.
- `/clear` → wipe your conversation history.
- `/test` (proxy version only) → health-check the OpenAI-compatible endpoint.

## Security notes

- `.env`, `*.faiss`, `metadata.json` and `*.log` are all in `.gitignore` — do not commit them.
- Vision uses a Telegram `getFile` URL that contains your bot token, sent to the OpenAI/proxy endpoint. This is the standard python-telegram-bot Vision pattern; treat your `TELEGRAM_TOKEN` accordingly.
- Bot logs contain user IDs and query texts — do not publish `bot.log`.
- The `/ingest` command is currently open to everyone. For production, gate it by `message.from_user.id` in an admin allowlist.
- `duckduckgo-search` performs public web queries — no key required, but be aware of rate limits.

## Credits

This project is built on top of the **[MrGAN12009/prompt_rag_memory_system](https://github.com/MrGAN12009/prompt_rag_memory_system)** template (Telegram RAG skeleton with two API modes). All original components — architecture split into `bot_openai` / `bot_proxy`, FAISS wrapper, aiogram handlers, Vision flow — come from that upstream template.

**My additions in this repository:**

- `rag/web_search.py` — DuckDuckGo-based enrichment for PBU-related queries with an official-source whitelist (`consultant.ru`, `pravo.gov.ru`, `normativ.kontur.ru`, `garant.ru`, `klerk.ru`, `minfin.gov.ru`).
- `ENABLE_OFFICIAL_SOURCES_SEARCH` config flag and integration into both pipelines.
- Domain-specific knowledge base: `pbu_2026.txt` (Russian PBU registry with status as of Feb 2026) plus additional samples.
- System prompt engineering: explicit staleness disclaimer for accounting/regulatory topics.
- Path fix for `.env` loading (single repo-root `.env`).
- Hardened `.gitignore` and bilingual documentation.

## License

Educational / portfolio project. See upstream template for its own terms.

---

## Русская версия

Telegram-бот с **гибридным Retrieval-Augmented Generation**: локальная база знаний на FAISS по российским стандартам бухучёта ПБУ/ФСБУ, генерация ответов GPT‑4o‑mini с памятью диалога, распознавание текста на изображениях через GPT‑4o‑mini Vision, а также **автоматическая догрузка ссылок на официальные правовые источники** (КонсультантПлюс, pravo.gov.ru, Гарант, Контур.Норматив) через DuckDuckGo для вопросов, чувствительных к дате.

Поставляется в **двух взаимозаменяемых реализациях** одной архитектуры:

- `bot_openai/` — официальный OpenAI SDK
- `bot_proxy/` — HTTP к любому OpenAI-совместимому endpoint (ProxyAPI, локальный vLLM, LM Studio и т.п.)

### Зачем это нужно

Российские стандарты бухучёта (ПБУ / ФСБУ) обновляются каждый год. Модели, обученные даже пару месяцев назад, галлюцинируют на датах вступления в силу, номерах приказов Минфина и заменяющих ФСБУ. Голому LLM здесь доверять нельзя, а чистый RAG по статичному снапшоту устаревает за недели.

Бот закрывает эту проблему тремя слоями:

1. **Локальный FAISS-индекс** по кураторной базе знаний (реестр ПБУ на 2026 + примеры) — быстро, дёшево, всегда доступно.
2. **Явная оговорка про устаревание** в системном промпте на каждый ответ.
3. **Догрузка ответа из веба по требованию**: детектор ключевых слов маршрутизирует любой вопрос про ПБУ / ФСБУ / бухучёт в DuckDuckGo, фильтрует по 6 официальным правовым доменам и добавляет проверенные ссылки к ответу.

Итог: бот отвечает сразу из своей базы, но всегда показывает пользователю, где сверить актуальную редакцию.

### Возможности

| Возможность | Детали |
|---|---|
| RAG по вашим `.txt` документам | Авточанкинг (~6000 симв.), FAISS `IndexFlatL2`, `text-embedding-3-small` (1536-мерн.) |
| Vision / OCR | Отправьте фото (можно с подписью) — бот извлечёт текст и ответит через RAG |
| Память диалога | Последние 10 пар на пользователя; `/clear` для сброса |
| Догрузка официальных источников | Триггерится по ключевым словам ПБУ/ФСБУ/бухучёт, whitelist из 6 правовых доменов |
| Два режима API | OpenAI SDK **или** любой OpenAI-совместимый HTTP endpoint |
| Структурное логирование | Все запросы, поиски и вызовы API логируются (локально, не коммитятся) |
| Команды | `/start`, `/help`, `/ask`, `/ingest`, `/stats`, `/clear`, `/test` (только proxy) |

### Структура

```
rag_bot/
├── bot_openai/              # Версия 1 — OpenAI SDK
│   ├── bot.py               # Хендлеры aiogram
│   ├── config.py            # Загрузка env + промпты
│   └── rag/
│       ├── embedder.py      # OpenAI эмбеддинги
│       ├── vectorstore.py   # FAISS
│       ├── retriever.py     # Top-K поиск + сборка контекста
│       ├── pipeline.py      # Оркестрация RAG
│       └── web_search.py    # DuckDuckGo → фильтр по официальным источникам
│
├── bot_proxy/               # Версия 2 — HTTP к OpenAI-совместимому endpoint
│   └── … та же структура, на HTTP
│
├── data/
│   └── docs/                # Ваша база знаний (.txt файлы)
│       ├── pbu_2026.txt     # Реестр ПБУ РФ на февраль 2026
│       └── sample1..5.txt   # Доменные примеры
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

### Установка

Требуется Python 3.10+.

```bash
git clone https://github.com/iamarealhuman-eka/telegram-rag-bot-ru-accounting.git
cd telegram-rag-bot-ru-accounting

python -m venv venv
# Windows PowerShell
.\venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate

pip install -r bot_openai/requirements.txt   # или bot_proxy/requirements.txt
```

### Настройка

Скопируйте `.env.example` в `.env` в корне репозитория и заполните значения:

```bash
cp .env.example .env
```

| Переменная | Нужна для | Описание |
|---|---|---|
| `TELEGRAM_TOKEN` | обеих | Токен бота от [@BotFather](https://t.me/BotFather) |
| `OPENAI_API_KEY` | `bot_openai` | https://platform.openai.com/api-keys |
| `PROXY_API_URL` | `bot_proxy` | Любой OpenAI-совместимый base URL, например `https://api.proxyapi.ru/openai/v1` |
| `PROXY_API_KEY` | `bot_proxy` | Токен для endpoint выше |
| `ENABLE_OFFICIAL_SOURCES_SEARCH` | обеих | `true` / `false` — включить догрузку ссылок из официальных источников |

Корневой `.env` подхватывают обе версии. Если положить `.env` внутрь `bot_openai/` или `bot_proxy/`, он переопределит корневой только для этой версии.

### Запуск

```bash
# Версия на OpenAI SDK
cd bot_openai
python bot.py

# — или — версия на HTTP к OpenAI-совместимому endpoint
cd bot_proxy
python bot.py
```

При первом запуске в Telegram выполните `/ingest`, чтобы построить FAISS-индекс из `data/docs/`.

### Использование

- Свободный текст → RAG по базе + учёт истории диалога.
- `/ask <вопрос>` → явный RAG-запрос.
- Отправьте фото (можно с подписью) → Vision извлекает текст; если была подпись, бот ещё и ответит через RAG.
- `/stats` → размер индекса, используемые модели, длина вашей истории.
- `/clear` → очистить историю диалога.
- `/test` (только proxy) → проверка доступности endpoint.

### Безопасность

- `.env`, `*.faiss`, `metadata.json`, `*.log` — все в `.gitignore`, не коммитьте.
- Vision использует Telegram `getFile` URL, содержащий токен бота — он отправляется на OpenAI/proxy endpoint. Это стандартный паттерн python-telegram-bot Vision; относитесь к `TELEGRAM_TOKEN` соответствующе.
- Логи бота содержат user_id и тексты запросов — не публикуйте `bot.log`.
- Команда `/ingest` сейчас открыта всем. В продакшне ограничьте её белым списком `message.from_user.id`.
- `duckduckgo-search` делает публичные веб-запросы — ключей не нужно, но помните про rate limits.

### Благодарности

Проект построен на базе шаблона **[MrGAN12009/prompt_rag_memory_system](https://github.com/MrGAN12009/prompt_rag_memory_system)** (Telegram-RAG скелет с двумя режимами API). Оттуда — вся исходная архитектура: разделение на `bot_openai` / `bot_proxy`, обёртка над FAISS, хендлеры aiogram, поток Vision.

**Что добавил я в этот репозиторий:**

- `rag/web_search.py` — догрузка ссылок для вопросов по ПБУ через DuckDuckGo с whitelist официальных источников (`consultant.ru`, `pravo.gov.ru`, `normativ.kontur.ru`, `garant.ru`, `klerk.ru`, `minfin.gov.ru`).
- Флаг конфигурации `ENABLE_OFFICIAL_SOURCES_SEARCH` и интеграцию в оба пайплайна.
- Доменная база знаний: `pbu_2026.txt` (реестр ПБУ РФ со статусами на февраль 2026) плюс дополнительные примеры.
- Prompt engineering: явная оговорка про устаревание для тем бухучёта и нормативки.
- Фикс путей `.env` (один общий `.env` в корне репо).
- Ужесточённый `.gitignore` и двуязычная документация.

### Лицензия

Учебный / портфолио-проект. См. условия исходного шаблона в его репозитории.
