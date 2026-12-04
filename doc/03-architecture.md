# 03. Архитектура и структура проекта FoodWay

---

## 1. Общий вид архитектуры

Классическое монолитное Django-приложение со слоем сервисов:

```
┌─────────────────────────────────────────────────────────────┐
│                      Браузер пользователя                     │
│         HTML/CSS/JS  +  fetch() к локальным /json            │
└───────────────▲─────────────────────────────▲────────────────┘
                │ HTTP (форма/GET)            │ JSON (лайки/карта)
┌───────────────┴─────────────────────────────┴────────────────┐
│                        Django (web)                           │
│  urls → views (тонкие) → services (логика) → models (ORM)    │
│  templates (рендер)        │                                   │
└───────────────┬────────────┼──────────────────┬───────────────┘
                │            │                  │
        ┌───────▼──────┐ ┌───▼──────────┐ ┌─────▼──────────────┐
        │ PostgreSQL   │ │ Яндекс API   │ │  MEDIA (фото)      │
        │  (volume)    │ │ карты/справ. │ │  volume media/     │
        └──────────────┘ └──────────────┘ └────────────────────┘
```

### Слои
- **urls** — маршрутизация (только маппинг URL → view).
- **views** — тонкие: принимают запрос, вызывают сервис, выбирают шаблон.
- **services** — вся бизнес-логика: расчёты, подбор рациона, запросы к API.
- **models** — схема данных и простые вычисляемые свойства.
- **forms** — валидация ввода (Django Forms).
- **templates / static** — представление.

Правило: **никакой бизнес-логики в views, templates и models** (см. `AGENTS.md` §4).

---

## 2. Структура папок (эталон)

```
foodway/
├── AGENTS.md                     # правила агента
├── README.md                     # README проекта (создаётся на этапе разработки)
├── docker-compose.yml
├── Dockerfile
├── .env.example                  # шаблон переменных окружения
├── .env                          # реальные секреты (в .gitignore)
├── .gitignore
├── requirements.txt
├── manage.py
│
├── foodway/                      # конфиг проекта
│   ├── __init__.py
│   ├── settings.py               # настройки (БД, media, static, env)
│   ├── urls.py                   # корневые URL (подключают core.urls, admin)
│   ├── wsgi.py
│   └── asgi.py
│
├── core/                         # единственное приложение
│   ├── __init__.py
│   ├── admin.py                  # регистрация моделей в Django Admin
│   ├── apps.py
│   ├── constants.py              # коэффициенты активности, проценты БЖУ, пороги
│   ├── forms.py                  # все Django-формы
│   ├── models.py                 # все модели
│   ├── urls.py                   # маршруты core
│   ├── views.py                  # все view-функции
│   │
│   ├── services/                 # бизнес-логика (отдельные модули)
│   │   ├── __init__.py
│   │   ├── calculator.py         # ИМТ, BMR, TDEE, суточные КБЖУ
│   │   ├── recipe_builder.py     # подбор рациона на день
│   │   └── store_service.py      # геокодер + Яндекс Справочник + расчёт корзины
│   │
│   ├── migrations/               # миграции (генерируются)
│   │   └── __init__.py
│   │
│   ├── templates/
│   │   ├── base.html             # каркас: <head>, шапка, подвал, блоки
│   │   ├── index.html            # главная
│   │   ├── dishes_list.html      # каталог с фильтрами
│   │   ├── dish_detail.html      # страница блюда + отзывы
│   │   ├── auth/
│   │   │   ├── login.html
│   │   │   └── register.html
│   │   ├── profile/
│   │   │   ├── profile.html
│   │   │   ├── edit.html
│   │   │   ├── my_dishes.html
│   │   │   ├── add_dish.html
│   │   │   └── my_recipe.html
│   │   ├── calculator/
│   │   │   ├── calculator.html
│   │   │   └── result.html
│   │   └── map/
│   │       ├── map.html
│   │       └── route.html
│   │
│   └── static/
│       └── core/
│           ├── css/
│           │   ├── base.css          # переменные, reset, типографика
│           │   ├── components.css    # кнопки, карточки, формы, бейджи
│           │   └── pages/            # точечные стили страниц
│           │       ├── home.css
│           │       ├── calculator.css
│           │       └── map.css
│           ├── js/
│           │   ├── likes.js          # лайк через fetch
│           │   ├── calculator.js     # пошаговый wizard + валидация
│           │   ├── add_dish.js       # динамическое добавление ингредиентов
│           │   └── map.js            # Яндекс.Карты, поиск, маршрут
│           └── images/
│               ├── logo.svg
│               └── placeholders/     # заглушки блюд/аватаров
│
├── media/                        # загруженные фото (volume в Docker)
│   ├── dishes/
│   └── avatars/
│
├── data/                         # фикстуры и сиды начальных данных
│   ├── dishes.json
│   ├── products.json
│   ├── stores.json
│   └── prices.json
│
└── doc/                          # эта документация
    ├── README.md
    ├── 01-overview.md ... 09-development-plan.md
    └── CHANGELOG.md
```

---

## 3. Правила размещения файлов

| Что добавляем | Куда кладём |
|---------------|-------------|
| Модель | `core/models.py` + миграция |
| View | `core/views.py` + маршрут в `core/urls.py` |
| Форма | `core/forms.py` |
| Расчёт/логика | `core/services/<модуль>.py` |
| Константа/порог | `core/constants.py` |
| Шаблон страницы | `core/templates/<раздел>/<page>.html` |
| Стиль | `core/static/core/css/...` |
| JS-модуль | `core/static/core/js/<назначение>.js` |
| Загружаемое фото | `media/...` (через `MEDIA_ROOT`) |
| Начальные данные | `data/*.json` (фикстуры) |

---

## 4. Приложение и настройки

- В проекте **одно** приложение — `core`. Дробить на несколько не требуется.
- Кастомная модель пользователя (`AUTH_USER_MODEL = 'core.User'`) задаётся
  до первых миграций (см. `04-database.md`).
- `STATIC_URL = 'static/'`, статика собирается через `collectstatic` в образе.
- `MEDIA_URL = 'media/'`, `MEDIA_ROOT = BASE_DIR / 'media'`.
- Язык/таймзона: `LANGUAGE_CODE = 'ru'`, `TIME_ZONE = 'Europe/Moscow'`.

---

## 5. Поток данных (пример: подбор рациона)

```
POST /calculator/result/ (или GET с параметрами)
  → views.calculator_result
     → services.calculator.compute_targets(params)   # целевые КБЖУ
     → services.recipe_builder.build(targets)        # блюда на день
        (читает Dish из БД)
  → рендер calculator/result.html
        ↓ (кнопка «Купить продукты»)
GET /map/
  → views.map
     → services.store_service.geocode(address)
     → services.store_service.nearby_stores(lat, lng)   # Яндекс Справочник
     → services.store_service.basket_cost(products, stores)  # цены из БД
  → рендер map/map.html (карта получает данные через data-атрибуты/JSON)
```

---

## 6. Точки расширения

- Замена источника цен: реализуется новый модуль в `services/` с тем же
  контрактом, остальной код не меняется.
- Добавление категории блюда: расширяется `choices` категории в `models.py`
  и константы рациона — с обновлением `04-database.md` и `07-algorithms.md`.
- Добавление страницы: новый шаблон + view + маршрут, без изменения слоёв.
