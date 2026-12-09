# 04. Модель данных FoodWay

Документ описывает схему PostgreSQL и Django-модели. Поля и связи менять
нельзя без обновления этого файла (см. `AGENTS.md` §10).

---

## 1. ER-диаграмма (сущности и связи)

```
User 1───< Dish (автор блюд)
User >───< Dish (лайки, M2M)
User 1───< Review (отзывы)
User 1───< DailyRecipe (рационы)

Dish 1───< IngredientItem >───1 Product
Dish 1───< Review

Product 1───< Price >───1 Store

DailyRecipe 1───< DailyRecipeItem >───1 Dish
```

Список таблиц: `users` (кастомная), `dishes`, `ingredient_items`,
`products`, `stores`, `prices`, `reviews`, `daily_recipes`,
`daily_recipe_items`, `dish_likes` (промежуточная M2M).

---

## 2. Модель User (кастомная, `AUTH_USER_MODEL = 'core.User'`)

Логин — email. Пароль — стандартный хеш Django.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `email` | `EmailField(unique=True)` | varchar, unique | ✔ | Логин (`USERNAME_FIELD`) |
| `first_name` | `CharField(max_length=80)` | varchar(80) | ✔ | Имя |
| `last_name` | `CharField(max_length=80)` | varchar(80) | ✔ | Фамилия |
| `photo` | `ImageField(upload_to='avatars/', null, blank)` | varchar | — | Аватар |
| `address` | `CharField(max_length=255, blank=True)` | varchar(255) | — | Адрес для карты |
| `weight` | `DecimalField(max_digits=5, dp=2, null, blank)` | numeric(5,2) | — | Вес, кг |
| `height` | `DecimalField(max_digits=5, dp=1, null, blank)` | numeric(5,1) | — | Рост, см |
| `gender` | `CharField(choices=Gender, blank=True)` | varchar(1) | — | М/Ж |
| `age` | `PositiveSmallIntegerField(null, blank)` | smallint | — | Возраст |
| `activity` | `CharField(choices=Activity, blank=True)` | varchar(4) | — | Уровень активности |
| `goal` | `CharField(choices=Goal, blank=True)` | varchar(5) | — | Цель |
| `is_staff`, `is_active`, `date_joined` | служебные Django | — | — | Права/статус |

`REQUIRED_FIELDS = ['first_name', 'last_name']` (email — `USERNAME_FIELD`).

**Choices (значения зафиксированы в `core/constants.py`):**

- `Gender`: `M` — Мужской, `F` — Женский.
- `Activity`: `SED` — малоподвижный; `L1` — 1–3 тренировки; `L2` — 3–5;
  `L3` — 5–7; `HIGH` — очень высокая.
- `Goal`: `LOSS` — похудение; `MAINT` — поддержание; `GAIN` — набор массы.

**Вычисляемое свойство:** `full_name` → `f"{first_name} {last_name}"`.

---

## 3. Модель Dish (блюдо)

`Meta.ordering = ['-created_at']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `name` | `CharField(max_length=150)` | varchar(150) | ✔ | Название |
| `photo` | `ImageField(upload_to='dishes/')` | varchar | ✔ | Фото блюда |
| `category` | `CharField(choices=Category)` | varchar(10) | ✔ | Приём пищи |
| `calories` | `PositiveSmallIntegerField()` | smallint | ✔ | Ккал на порцию |
| `protein` | `PositiveSmallIntegerField()` | smallint | ✔ | Белки, г |
| `fat` | `PositiveSmallIntegerField()` | smallint | ✔ | Жиры, г |
| `carbs` | `PositiveSmallIntegerField()` | smallint | ✔ | Углеводы, г |
| `composition` | `TextField()` | text | ✔ | Состав / приготовление |
| `author` | `FK(User, on_delete=CASCADE, related_name='dishes')` | int | ✔ | Автор |
| `is_author_recipe` | `BooleanField(default=False)` | bool | ✔ | Блюдо от разработчиков |
| `likes` | `M2M(User, related_name='liked_dishes', through='DishLike')` | — | — | Лайки |
| `created_at` | `DateTimeField(auto_now_add=True)` | timestamptz | ✔ | Дата |

**Category (6 значений):** `BREAKFAST` — Завтрак; `LUNCH` — Обед;
`DINNER` — Ужин; `SNACK` — Перекус; `DRINK` — Напиток; `DESSERT` — Десерт.

**Свойства:** `likes_count`, `reviews_count` (агрегаты для списков).

---

## 4. Модель DishLike (промежуточная M2M лайков)

Нужна, чтобы фиксировать дату лайка и обеспечить «один лайк на пользователя».

| Поле | Тип | Описание |
|------|-----|----------|
| `dish` | `FK(Dish, CASCADE)` | Блюдо |
| `user` | `FK(User, CASCADE)` | Пользователь |
| `created_at` | `DateTimeField(auto_now_add=True)` | Когда лайкнул |

`Meta.constraints`: `UniqueConstraint(fields=['dish','user'], name='uniq_dish_like')`.

---

## 5. Модель Product (справочник продуктов)

`Meta.ordering = ['name']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `name` | `CharField(max_length=120, unique=True)` | varchar(120) | ✔ | Название продукта |
| `category` | `CharField(max_length=50)` | varchar(50) | ✔ | Группа: «Мясо», «Крупы»… |
| `unit` | `CharField(choices=Unit, default='g')` | varchar(3) | ✔ | `g` (г) или `ml` (мл) |
| `default_price` | `DecimalField(max_digits=8, dp=2)` | numeric(8,2) | ✔ | Средняя цена за 100 г/мл (fallback) |

> Единицы измерения — только граммы и миллилитры (решение пользователя).
> Цена хранится **за 100 г/мл**, чтобы удобно масштабировать количество.

---

## 6. Модель IngredientItem (состав блюда)

Связывает блюдо и продукт с указанием количества.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `dish` | `FK(Dish, CASCADE, related_name='ingredients')` | int | ✔ | Блюдо |
| `product` | `FK(Product, PROTECT, related_name='used_in')` | int | ✔ | Продукт |
| `amount` | `PositiveIntegerField()` | int | ✔ | Количество, г/мл |

`Meta.ordering = ['id']`. `PROTECT` у продукта — чтобы нельзя было удалить
продукт, пока он используется в блюдах.

---

## 7. Модель Store (магазин)

Магазины заносятся администратором и/или подтягиваются из Яндекс Справочника.
`Meta.ordering = ['name']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `yandex_org_id` | `CharField(max_length=100, blank=True)` | varchar(100) | — | ID организации Яндекса |
| `name` | `CharField(max_length=150)` | varchar(150) | ✔ | Название магазина |
| `chain` | `CharField(max_length=100)` | varchar(100) | ✔ | Сеть («Пятёрочка»…) |
| `address` | `CharField(max_length=255)` | varchar(255) | ✔ | Адрес |
| `lat` | `DecimalField(max_digits=9, dp=6)` | numeric(9,6) | ✔ | Широта |
| `lng` | `DecimalField(max_digits=9, dp=6)` | numeric(9,6) | ✔ | Долгота |

`Meta.constraints`: `UniqueConstraint(fields=['yandex_org_id'], ...)` (для
непустых ID).

---

## 8. Модель Price (цена продукта в магазине)

`Meta.ordering = ['product', 'store']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `product` | `FK(Product, CASCADE, related_name='prices')` | int | ✔ | Продукт |
| `store` | `FK(Store, CASCADE, related_name='prices')` | int | ✔ | Магазин |
| `price` | `DecimalField(max_digits=8, dp=2)` | numeric(8,2) | ✔ | Цена за 100 г/мл |
| `updated_at` | `DateTimeField(auto_now=True)` | timestamptz | ✔ | Обновлено |

`Meta.constraints`: `UniqueConstraint(fields=['product','store'], name='uniq_price')`.

---

## 9. Модель Review (отзыв)

Только текст, без рейтинга (решение пользователя). `Meta.ordering = ['-created_at']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `dish` | `FK(Dish, CASCADE, related_name='reviews')` | int | ✔ | Блюдо |
| `user` | `FK(User, CASCADE, related_name='reviews')` | int | ✔ | Автор |
| `text` | `TextField()` | text | ✔ | Текст отзыва |
| `created_at` | `DateTimeField(auto_now_add=True)` | timestamptz | ✔ | Дата |

Ограничение формы: длина текста 5–1000 символов (проверяется в форме).

---

## 10. Модель DailyRecipe (рацион на день)

Сохранённый рацион пользователя. `Meta.ordering = ['-date']`.

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `user` | `FK(User, CASCADE, related_name='recipes')` | int | ✔ | Владелец |
| `date` | `DateField()` | date | ✔ | Дата рациона |
| `target_calories` | `PositiveSmallIntegerField()` | smallint | ✔ | Целевые ккал |
| `target_protein` | `PositiveSmallIntegerField()` | smallint | ✔ | Целевые белки, г |
| `target_fat` | `PositiveSmallIntegerField()` | smallint | ✔ | Целевые жиры, г |
| `target_carbs` | `PositiveSmallIntegerField()` | smallint | ✔ | Целевые углеводы, г |
| `created_at` | `DateTimeField(auto_now_add=True)` | timestamptz | ✔ | Когда создан |

---

## 11. Модель DailyRecipeItem (блюдо в рационе)

| Поле | Тип Django | Тип БД | Обяз. | Описание |
|------|-----------|--------|:----:|----------|
| `recipe` | `FK(DailyRecipe, CASCADE, related_name='items')` | int | ✔ | Рацион |
| `dish` | `FK(Dish, PROTECT, related_name='in_recipes')` | int | ✔ | Блюдо |
| `meal` | `CharField(choices=Category)` | varchar(10) | ✔ | Приём пищи слота |
| `approximate` | `BooleanField(default=False)` | bool | ✔ | Пометка `~` (нет точного совпадения) |

`Meta.ordering = ['id']`.

---

## 12. Индексы и производительность

- `Dish`: индекс на `category`, на `-calories` (фильтры каталога).
- `IngredientItem`: индекс на `dish`.
- `Price`: индекс на `(store, product)` через `UniqueConstraint`.
- Списки блюд отдаются с `select_related('author')` и
  `prefetch_related('likes', 'reviews', 'ingredients__product')`.

---

## 13. Стартовые данные (фикстуры, `data/*.json`)

| Файл | Что содержит | Объём на старте |
|------|--------------|-----------------|
| `products.json` | Справочник продуктов | ~30 продуктов |
| `dishes.json` | Блюда от разработчиков (`is_author_recipe=True`) | по 3 на категорию → 18 блюд |
| `stores.json` | Магазины (5 сетей) с координатами | 5 магазинов |
| `users.json` | Демо-аккаунт пользователя (`maria@test.ru`) | 1 пользователь |
| `prices.json` | Цены (product × store) | ~150 записей (30 × 5) |

Пример записи продукта:

```json
{
  "model": "core.product",
  "pk": 1,
  "fields": {"name": "Куриная грудка", "category": "Мясо",
             "unit": "g", "default_price": "38.90"}
}
```

> Замечание: `default_price` и `price` хранятся **за 100 г/мл**.
> Все цены справочные; в UI выводятся с `~`.

---

## 14. Порядок создания миграций

1. Задать `AUTH_USER_MODEL = 'core.User'` в `settings.py` **до** первой
   миграции.
2. Описать модели в `core/models.py`.
3. `python manage.py makemigrations core`
4. Проверить сгенерированный файл миграции.
5. `python manage.py migrate`
6. Загрузить фикстуры: `python manage.py loaddata data/*.json`.
7. Создать суперадмина: `python manage.py createsuperuser`.
