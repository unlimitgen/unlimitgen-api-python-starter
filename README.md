# unlimitgen-api-python-starter

## Проверка без ключа

Проверьте структуру HTTP-запросов до подключения ключа.

```sh
python3 -B unlimitgen_api_starter.py --dry-run
```

![Фрагмент результата локальной проверки](offline-preview.png)

[Перейти к инструкции](https://unlimitgen.com/docs/compatibility?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=quickstart)

Минимальный Python-стартер для публичного HTTP API [UnlimitGen](https://unlimitgen.com?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide) без внешних зависимостей (только стандартная библиотека Python 3.10+).

> **English summary:** Zero-dependency Python 3.10+ CLI and offline self-check starter for the UnlimitGen HTTP API (`https://api.unlimitgen.com/v1`), covering `ug_` key format validation, `Idempotency-Key` UUID generation, `GET /v1/models?operation=chat`, `POST /v1/chat/completions`, `POST /v1/images/generations` with `nano-banana-3`, and hourly quota planning across Creator, Pro, and Business plans.

## Возможности

- Проверка формата API-ключа UnlimitGen (префикс `ug_`).
- Генерация уникального `Idempotency-Key` (UUIDv4) для каждого POST-запроса генерации.
- Сборка и проверка запросов к публичным маршрутам `https://api.unlimitgen.com/v1`:
  - `GET /v1/models?operation=chat`
  - `GET /v1/usage`
  - `POST /v1/chat/completions`
  - `POST /v1/images/generations` (по умолчанию с моделью **Nano Banana 3** — `nano-banana-3`)
  - `GET /v1/requests/{id}` и `GET /v1/files/{id}`
- Калькулятор часовой квоты и параллелизма для тарифов **Creator** (2 990 ₽), **Pro** (4 990 ₽) и **Business** (12 000 ₽).
- Безопасный режим `--dry-run` по умолчанию: ни одного сетевого вызова, результат в валидном JSON.

## Быстрый старт

### 1. Офлайн-проверка (без API-ключа и сетевых вызовов)

```bash
python3 -B unlimitgen_api_starter.py --dry-run
```

Скрипт проверит валидацию формата ключа, корректность эндпоинтов, генерацию `Idempotency-Key`, полезные нагрузки для чата и `nano-banana-3`, а также расчёт квот по тарифам `Creator`, `Pro` и `Business`, вернув JSON с `"ok": true` и `"network_calls": 0`.

### 2. Расчёт часовой квоты под свою задачу

```bash
python3 -B unlimitgen_api_starter.py --dry-run \
  --plan pro \
  --images 240 \
  --text-tokens 150000 \
  --speech-chars 80000 \
  --parallel 10
```

### 3. Живой запрос (только с явным `--live`)

Создайте API-ключ с префиксом `ug_` в кабинете `https://studio.unlimitgen.com/client/keys` и сохраните его в переменной окружения:

```bash
export UNLIMITGEN_API_KEY="<ваш_ключ_ug_>"
python3 -B unlimitgen_api_starter.py --live --action models --operation chat
```

> Не храните API-ключ в репозитории, скриптах или логах. Для повтора прерванной генерации сохраняйте `Idempotency-Key` и запрашивайте статус через `GET /v1/requests/{id}`.

## Совместимость с официальным OpenAI SDK

Если в проекте уже используется пакет `openai`, укажите `base_url="https://api.unlimitgen.com/v1"`, `max_retries=0` и передавайте собственный `Idempotency-Key` в `extra_headers`. Подробный пример — в [руководстве по совместимости](https://unlimitgen.com/docs/compatibility?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide).

## Документация и ссылки

- [Как пользоваться API UnlimitGen](https://unlimitgen.com/docs/api?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Справочник моделей](https://unlimitgen.com/docs/api/models?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Текстовый чат](https://unlimitgen.com/docs/api/chat?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Генерация изображений](https://unlimitgen.com/docs/api/images?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Статусы, файлы и квоты](https://unlimitgen.com/docs/api/requests?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Ошибки API](https://unlimitgen.com/docs/api/errors?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Спецификация OpenAPI 3.1](https://unlimitgen.com/openapi.json?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- [Тарифы UnlimitGen](https://unlimitgen.com/pricing?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide)
- Поддержка: [@Unlimitgen_bot](https://t.me/Unlimitgen_bot) ([unlimitgen.com/support](https://unlimitgen.com/support?utm_source=github&utm_medium=readme&utm_campaign=unlimitgen-api-python-starter&utm_content=guide))

## Лицензия

[MIT](./LICENSE) — Copyright (c) 2026 UnlimitGen.
