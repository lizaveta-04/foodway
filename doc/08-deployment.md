# 08. Развёртывание и запуск FoodWay (Docker)

Источник истины по конфигурации запуска (см. `AGENTS.md` §10).

---

## 1. Состав окружения

`docker-compose` поднимает два сервиса:

| Сервис | Образ | Роль |
|--------|-------|------|
| `db` | `postgres:16` | База данных |
| `web` | локальный build из `Dockerfile` | Django-приложение (runserver для dev) |

Volumes:
- `postgres_data` — данные БД (переживают перезапуск).
- `./media:/app/media` — загруженные фото блюд/аватаров.

Порт: `web` → `8000` на хосте.

---

## 2. `.env.example` (эталон переменных)

```
# Django
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL
POSTGRES_DB=foodway
POSTGRES_USER=foodway
POSTGRES_PASSWORD=foodway
POSTGRES_HOST=db
POSTGRES_PORT=5432

# Яндекс API
YANDEX_MAPS_API_KEY=
YANDEX_DIRECTORY_API_KEY=
YANDEX_GEOCODER_API_KEY=
```

Реальный `.env` копируется из `.env.example` и **не попадает в git**
(в `.gitignore`). Значения — только отсюда (`AGENTS.md` §4).

---

## 3. Dockerfile (эталон)

```dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Системные зависимости для psycopg и Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev build-essential libjpeg-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Статика в образ (media — через volume, не в образ)
RUN python manage.py collectstatic --noinput || true

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```

---

## 4. docker-compose.yml (эталон)

```yaml
services:
  db:
    image: postgres:16
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER}"]
      interval: 10s
      timeout: 5s
      retries: 5

  web:
    build: .
    restart: unless-stopped
    env_file: .env
    command: >
      sh -c "python manage.py migrate &&
             python manage.py loaddata data/products.json data/stores.json data/dishes.json data/users.json data/prices.json &&
             python manage.py runserver 0.0.0.0:8000"
    volumes:
      - .:/app
      - ./media:/app/media
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  postgres_data:
```

> Порядок фикстур важен: `products` и `stores` должны загружаться до `prices`
> (у `Price` есть внешние ключи на продукт и магазин). Поэтому используется
> явный список файлов, а не glob `data/*.json`, который сортируется по
> алфавиту и загружал `dishes`/`prices` раньше `products`/`stores`, что на
> чистой базе давало ошибку внешнего ключа. `users` загружается после `dishes`
> (блюда-фикстуры несут своего автора `developer@foodway.local`), а
> `data/users.json` добавляет демо-аккаунт `maria@test.ru`.

> Для разработки используется `runserver`. Для «боевого» запуска (если
> потребуется) — заменить `command` на `gunicorn foodway.wsgi:application`
> и добавить nginx; это выход за рамки MVP и требует обновления документа.

---

## 5. settings.py — чтение конфигурации

```python
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
DEBUG = os.getenv("DJANGO_DEBUG", "0") == "1"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost").split(",")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB"),
        "USER": os.getenv("POSTGRES_USER"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD"),
        "HOST": os.getenv("POSTGRES_HOST", "db"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "core.User"          # до первой миграции!
LANGUAGE_CODE = "ru"
TIME_ZONE = "Europe/Moscow"
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
LOGIN_URL = "core:login"
LOGIN_REDIRECT_URL = "core:profile"
LOGOUT_REDIRECT_URL = "core:index"
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14   # «Запомнить меня» = 14 дней

YANDEX_MAPS_API_KEY = os.getenv("YANDEX_MAPS_API_KEY")
YANDEX_DIRECTORY_API_KEY = os.getenv("YANDEX_DIRECTORY_API_KEY")
YANDEX_GEOCODER_API_KEY = os.getenv("YANDEX_GEOCODER_API_KEY")
```

---

## 6. .gitignore (минимально)

```
.env
__pycache__/
*.pyc
/staticfiles/
media/
db.sqlite3
```

`media/` игнорируется (загруженное), но папка и `.gitkeep` подкаталогов
создаются в репозитории.

---

## 7. Пошаговый запуск (для пользователя)

```bash
# 1. Копируем переменные и вписываем ключи Яндекса
cp .env.example .env        # Windows: copy .env.example .env
#   открыть .env и заполнить YANDEX_*_API_KEY, DJANGO_SECRET_KEY

# 2. Собрать и поднять контейнеры
docker compose up --build

# 3. Первый запуск: создать суперадмина (в отдельном терминале)
docker compose exec web python manage.py createsuperuser

# 4. Открыть в браузере
#    http://localhost:8000/         — сайт
#    http://localhost:8000/admin/    — админка
```

Миграции и загрузка фикстур выполняются автоматически в `command` сервиса
`web` (см. §4).

---

## 8. Полезные команды

| Задача | Команда |
|--------|---------|
| Перезапустить без пересборки | `docker compose up` |
| Пересобрать образ | `docker compose up --build` |
| Миграции после правки моделей | `docker compose exec web python manage.py makemigrations core` → `migrate` |
| Перезагрузить фикстуры | `docker compose exec web python manage.py loaddata data/products.json data/stores.json data/dishes.json data/users.json data/prices.json` |
| Shell Django | `docker compose exec web python manage.py shell` |
| Остановить | `docker compose down` |
| Остановить и удалить данные БД | `docker compose down -v` (осторожно!) |

---

## 9. Получение ключей Яндекса

1. Зарегистрироваться на Яндекс.Карты для разработчиков (developer).
2. Создать проект, получить:
   - ключ **JavaScript API и HTTP Геокодер** (`YANDEX_MAPS_API_KEY`,
     `YANDEX_GEOCODER_API_KEY`);
   - ключ **Яндекс Справочник API** (`YANDEX_DIRECTORY_API_KEY`).
3. Вписать в `.env`. Бесплатных лимитов более чем достаточно для демо.

---

## 10. Чек-лист приёмки развёртывания

- [ ] `docker compose up --build` поднимает `db` и `web` без ошибок.
- [ ] Миграции применились, фикстуры загрузились (блюда видны на `/`).
- [ ] `/admin/` открывается, суперадмин создаётся.
- [ ] Загрузка фото блюда сохраняет файл в `media/dishes/` и отдаёт по `/media/`.
- [ ] Карта рендерится с валидным ключом; поиск магазинов возвращает точки.
- [ ] При пустых ключах приложение не падает, а показывает заготовку/ошибку.
