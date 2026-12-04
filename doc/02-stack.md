# 02. Стек технологий FoodWay

Документ фиксирует технологии и версии зависимостей. Отступления запрещены
без согласования (см. `AGENTS.md`, раздел 3).

---

## 1. Сводная таблица слоёв

| Слой | Технология | Версия | Назначение |
|------|------------|--------|-----------|
| Язык | Python | 3.11+ | Backend |
| Веб-фреймворк | Django | 5.0.x | Логика, ORM, шаблоны, админка |
| API-надстройка | Django REST Framework | 3.15.x | JSON-эндпоинты (лайки, карта) |
| Шаблонизатор | Django Templates | встроенный | Рендеринг страниц |
| Фронтенд | HTML5 + CSS3 + Vanilla JS | ES2020 | Интерактив без сборщиков |
| База данных | PostgreSQL | 16.x | Хранение данных |
| Драйвер БД | psycopg | 3.1.x | Подключение Python ↔ PostgreSQL |
| Кэширование/сессии | встроенный (LocMem/DB) | — | На MVP без Redis |
| Контейнеризация | Docker + Docker Compose | Compose v2 | Запуск и изоляция |
| Внешний API | Яндекс.Карты JS API | 2.1 | Карта, маршруты |
| Внешний API | Яндекс Справочник API | v2 | Поиск магазинов |
| Внешний API | Яндекс Geocoder HTTP API | 1.x | Адрес → координаты |
| HTTP-клиент (Python) | requests | 2.31.x | Запросы к Яндекс API |
| Переменные окружения | python-dotenv | 1.0.x | Чтение `.env` |
| Шрифты | Google Fonts (Montserrat, Inter, JetBrains Mono) | — | Типографика |
| Иконки | Lucide Icons | — | UI-иконки |

---

## 2. Обоснование выбора

### Python + Django
- Встроенные аутентификация, админка, ORM и миграции ускоряют разработку.
- Для CRUD-приложения с пользователями и каталогом — оптимальный выбор.
- Flask/FastAPI потребовали бы писать эти механизмы вручную.

### Django Templates + Vanilla JS
- Классический серверный рендеринг (решение пользователя).
- Не требует Node.js, Webpack, сборки — проще разворачивать и защищать.
- Интерактив (лайки, wizard калькулятора, карта) — через `fetch` и немного JS.

### PostgreSQL
- Надёжная СУБД, поддерживает JSON, ограничения, транзакции.
- Единый выбор по требованиям проекта.

### Docker + docker-compose
- Воспроизводимый запуск: один `docker compose up` поднимает web и БД.
- `media/` и данные БД выносятся в volumes.

### Яндекс API (вместо ценников ритейлеров)
- Официальные, легальные, с бесплатным тарифом.
- Карты + справочник магазинов + геокодер закрывают геолокационную часть темы.
- Цены — в собственной БД (справочные, с `~`).

---

## 3. requirements.txt (эталонный состав)

```
Django==5.0.6
djangorestframework==3.15.1
psycopg[binary]==3.1.19
requests==2.31.0
python-dotenv==1.0.1
Pillow==10.3.0
```

> `Pillow` нужен для `ImageField` (фото блюд, аватары).
> Версии фиксируются; обновление — только по согласованию и с обновлением
> этого документа.

---

## 4. Google Fonts (подключение)

Подключаются в `base.html` одним тегом:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Montserrat:wght@600;700&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
```

Назначение шрифтов — в `06-frontend.md`.

---

## 5. Иконки (Lucide)

Используются inline-SVG (копируются из библиотеки Lucide) или через CDN:

```html
<script src="https://unpkg.com/lucide@latest"></script>
```

Запрещено подключать иконочные шрифты (Font Awesome) без согласования.

---

## 6. Переменные окружения (связь с 08-deployment.md)

| Переменная | Назначение |
|------------|-----------|
| `DJANGO_SECRET_KEY` | Секретный ключ Django |
| `DJANGO_DEBUG` | Режим отладки (`1`/`0`) |
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | Параметры БД |
| `POSTGRES_HOST` / `POSTGRES_PORT` | Хост/порт БД из контейнера web |
| `YANDEX_MAPS_API_KEY` | Ключ Яндекс.Карт JS API |
| `YANDEX_DIRECTORY_API_KEY` | Ключ Яндекс Справочника |
| `YANDEX_GEOCODER_API_KEY` | Ключ геокодера |

Значения — только из `.env`. Файл `.env` в git не попадает, эталон —
`.env.example`.

---

## 7. Чего в стеке нет (осознанно)

- Node.js / npm / сборщиков (Webpack, Vite).
- CSS-фреймворков (Bootstrap, Tailwind).
- ORM-альтернатив (SQLAlchemy).
- Celery/Redis (на MVP не нужны; асинхронные задачи не предусмотрены).
- Docker-реестра и CI (вне рамок учебного проекта, если не потребуется).
