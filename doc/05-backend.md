# 05. Backend FoodWay

Документ описывает URL-маршруты, views, формы, сервисы и админку.
Формулы и алгоритмы — в `07-algorithms.md`. Маршруты менять нельзя без
обновления этого файла (см. `AGENTS.md` §10).

---

## 1. URL-карта

Корневые маршруты (`foodway/urls.py`):

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

Маршруты приложения (`core/urls.py`, `app_name = 'core'`):

| # | URL | name | Метод | Доступ | View |
|---|-----|------|:-----:|--------|------|
| 1 | `/` | `index` | GET | Все | `index` |
| 2 | `/dishes/` | `dish_list` | GET | Все | `dish_list` |
| 3 | `/dish/<int:pk>/` | `dish_detail` | GET | Все | `dish_detail` |
| 4 | `/dish/<int:pk>/like/` | `dish_like` | POST | Автор. | `dish_like` (JSON) |
| 5 | `/dish/<int:pk>/review/` | `dish_review` | POST | Автор. | `dish_review` |
| 5a | `/dish/<int:pk>/add-to-recipe/` | `recipe_add_dish` | POST | Автор. | `recipe_add_dish` |
| 6 | `/register/` | `register` | GET/POST | Гость | `register` |
| 7 | `/login/` | `login` | GET/POST | Гость | `login_view` |
| 8 | `/logout/` | `logout` | POST | Автор. | `logout_view` |
| 9 | `/profile/` | `profile` | GET | Автор. | `profile` |
| 10 | `/profile/edit/` | `profile_edit` | GET/POST | Автор. | `profile_edit` |
| 11 | `/profile/my-dishes/` | `my_dishes` | GET | Автор. | `my_dishes` |
| 12 | `/profile/my-dishes/add/` | `dish_add` | GET/POST | Автор. | `dish_add` |
| 13 | `/profile/my-dishes/<int:pk>/edit/` | `dish_edit` | GET/POST | Автор.* | `dish_edit` |
| 14 | `/profile/my-dishes/<int:pk>/delete/` | `dish_delete` | POST | Автор.* | `dish_delete` |
| 15 | `/profile/my-recipe/` | `my_recipe` | GET | Автор. | `my_recipe` |
| 15a | `/profile/my-recipe/item/<int:item_id>/remove/` | `recipe_remove_item` | POST | Автор. | `recipe_remove_item` |
| 16 | `/calculator/` | `calculator` | GET/POST | Автор. | `calculator` |
| 17 | `/calculator/result/` | `calculator_result` | POST | Автор. | `calculator_result` |
| 18 | `/calculator/result/save/` | `recipe_save` | POST | Автор. | `recipe_save` |
| 19 | `/map/` | `map` | GET/POST | Автор. | `map_view` |
| 20 | `/map/search/` | `map_search` | POST | Автор. | `map_search` (JSON) |
| 21 | `/map/route/<int:store_id>/` | `map_route` | GET | Автор. | `map_route` |

\* «Автор.» — только автор блюда (`get_object_or_404` + проверка `author=request.user`).

---

## 2. Views (тонкие, без бизнес-логики)

Все views — функциональные, с декораторами `@login_required` там, где нужно.

### 2.1 Каталог и блюда
- **`index`** — контекст: 8–12 последних/популярных блюд. Шаблон `index.html`.
- **`dish_list`** — GET-параметры: `sort` (`popular`|`likes`|`new`|`cal_low`|`cal_high`), `category`. Контекст: отфильтрованный queryset + текущие фильтры. Шаблон `dishes_list.html`.
- **`dish_detail`** — `get_object_or_404(Dish)`, prefetch ингредиентов и отзывов. Контекст: блюдо, отзывы, `is_liked` для текущего пользователя. Шаблон `dish_detail.html`.
- **`dish_like`** — POST, `@require_POST`. Вызывает `toggle_like(user, dish)`; возвращает `JsonResponse({'liked': bool, 'count': int})`.
- **`dish_review`** — POST, форма `ReviewForm`; при успехе — редирект на страницу блюда с якорем отзывов.
- **`recipe_add_dish`** — POST (кнопка «Добавить в рацион» на странице блюда).
  Добавляет блюдо в рацион пользователя **на сегодня** (`DailyRecipe` за
  `date.today()`, при отсутствии — создаётся; цели из последнего расчёта или
  профиля). Повторное добавление того же блюда — сообщение без дубля.
  Редирект на `my_recipe`.

### 2.2 Аутентификация
- **`register`** — `UserCreationForm`-наследник (`RegisterForm`). Гость создаёт аккаунт, автологин, редирект на профиль.
- **`login_view`** — `AuthenticationForm` + поле «Запомнить меня». Если снято — `request.session.set_expiry(0)` (сессия до закрытия браузера); если отмечено — `settings.SESSION_COOKIE_AGE` (14 дней).
- **`logout_view`** — POST, `logout()`, редирект на `index`.

### 2.3 Профиль
- **`profile`** — данные пользователя + сводка «Мои блюда» / «Мой рацион» (табы). Шаблон `profile/profile.html`.
- **`profile_edit`** — `ProfileEditForm` (имя, фамилия, фото, адрес, вес, рост, пол, возраст, активность, цель). Сохранение → редирект на профиль с сообщением.
- **`my_dishes`** — `Dish.objects.filter(author=request.user)`. Шаблон `profile/my_dishes.html`.
- **`dish_add`** — `DishForm` + inline-ингредиенты (`IngredientFormSet`). На POST создаёт блюдо и состав, `author=request.user`, `is_author_recipe=False`.
- **`dish_edit` / `dish_delete`** — только свои блюда (`author=user`).

### 2.4 Рацион
- **`my_recipe`** — рацион пользователя на текущую дату (`DailyRecipe` +
  `DailyRecipeItem`); если на сегодня нет — последний сохранённый; иначе
  подсказка. Показывает фактические итоги КБЖУ по блюдам, цель и кнопки
  «Убрать»/«Пересчитать»/«Купить продукты». Шаблон `profile/my_recipe.html`.
- **`recipe_remove_item`** — POST, удаляет слот из своего рациона (только
  владелец: `recipe__user=request.user`). Редирект на `my_recipe`.

### 2.5 Калькулятор
- **`calculator`** — GET: форма с подстановкой данных профиля (если заполнены). POST: валидация, редирект на `calculator_result` через сессию (см. §2.5.1).
- **`calculator_result`** — POST. Читает параметры (из формы/сессии), вызывает `calculator.compute_targets()` и `recipe_builder.build()`. Контекст: ИМТ+интерпретация, цели, рацион, список продуктов. Шаблон `calculator/result.html`.
- **`recipe_save`** — POST: сохраняет текущий расчёт (из сессии) как `DailyRecipe` пользователя.

#### 2.5.1 Передача расчёта между запросами
Параметры расчёта и сам результат кладутся в `request.session['calc']`
(JSON-сериализуемый dict). Это позволяет:
- не светить физиологические данные в URL;
- кнопке «Купить продукты» передать список продуктов на `/map`;
- кнопке «Сохранить рацион» взять рацион из сессии;
- при ручном добавлении блюда («Добавить в рацион») подставить цели КБЖУ
  в создаваемый `DailyRecipe` (`calc.targets`).

### 2.6 Карта
- **`map_view`** — GET: форма адреса (подстановка из профиля) + список продуктов
  из сессии (`calc.products`), если пришли из расчёта. Базовый рендер карты.
  POST: принимает список продуктов и адрес, вызывает сервисы, редирект с результатом
  либо сразу рендер. Шаблон `map/map.html`.
- **`map_search`** — POST, `@require_POST`. Вход: `address`, `products` (id+amount).
  Вызывает `store_service` (геокодер → ближайшие магазины → расчёт корзины).
  Возвращает `JsonResponse` со списком магазинов: координаты, название, адрес,
  `total` (~), флаг `cheapest`, состав корзины. Вызывается из `map.js` через `fetch`.
- **`map_route`** — GET: страница с картой и построенным маршрутом от адреса
  пользователя до `store_id`. Шаблон `map/route.html`.

---

## 3. Формы (`core/forms.py`)

| Форма | Назначение | Поля / проверка |
|-------|-----------|-----------------|
| `RegisterForm` | Регистрация | first_name, last_name, email, password1, password2. Валидация уникальности email, совпадения паролей |
| `LoginForm` | Вход | email, password, remember (BooleanField, required=False) |
| `ProfileEditForm` | Профиль | first_name, last_name, photo, address, weight, height, gender, age, activity, goal. Диапазоны: вес 20–400, рост 80–270, возраст 10–120 |
| `DishForm` | Блюдо | name, category, photo, calories, protein, fat, carbs, composition. Фото: `.jpg/.jpeg/.png/.webp`, ≤ 5 МБ |
| `IngredientForm` | Строка ингредиента | product (ModelChoiceField), amount (≥ 1) |
| `IngredientFormSet` | inline-набор | `inline_formset` для IngredientItem |
| `ReviewForm` | Отзыв | text (5–1000 символов) |
| `CalculatorForm` | Калькулятор | gender, age, height, weight, activity, goal — все обязательны (иначе ошибка, решение пользователя) |
| `MapRequestForm` | Карта | address (обязателен, если нет в профиле), products (скрытое поле/список) |

Валидация размера и типа фото — в `DishForm.clean_photo()` (см. `AGENTS.md` §5).

---

## 4. Сервисы (`core/services/`)

### 4.1 `calculator.py`
- `compute_bmi(height_cm, weight_kg) -> float`
- `interpret_bmi(bmi) -> (status, advice)` — категории и совет.
- `compute_bmr(gender, weight, height, age) -> float` — Mifflin-St Jeor.
- `compute_tdee(bmr, activity) -> float` — × коэффициент активности.
- `compute_targets(gender, weight, height, age, activity, goal) -> dict` —
  итоговые `{calories, protein, fat, carbs}` + `bmi` + `advice`.
- Константы коэффициентов и процентов — в `core/constants.py`.

### 4.2 `recipe_builder.py`
- `build(targets) -> dict` — возвращает `{slots: [...], products: [...], totals}`.
  Алгоритм — в `07-algorithms.md` §2. Каждый слот: блюдо, тип приёма, флаг `approximate`.
- `_pick(category, target, tolerance) -> (dish, approximate)` — подбор блюда по
  категории и целевым КБЖУ.
- `_collect_products(dishes) -> list` — агрегация ингредиентов по `Product`
  с суммарным `amount` (для карты).

### 4.3 `store_service.py`
- `geocode(address) -> (lat, lng)` — Яндекс Geocoder HTTP API.
- `nearby_stores(lat, lng, radius_m=3000) -> list` — Яндекс Справочник API;
  сопоставление с таблицей `Store` по `chain`/`yandex_org_id`.
- `basket_cost(products, stores) -> list` — для каждого магазина считает сумму
  по `Price` (fallback на `Product.default_price`, если цены нет → пометка `~`);
  возвращает список, отсортированный по возрастанию суммы, с флагом `cheapest`.
- Все ключи API — из `settings` (env). Все внешние вызовы — через `requests`
  с `timeout` и обработкой ошибок (при недоступности API — понятная ошибка в UI).

---

## 5. Django Admin (`core/admin.py`)

| Модель | list_display | filter_horizontal / inline |
|--------|--------------|----------------------------|
| `User` | email, last_name, first_name, is_staff | — |
| `Dish` | name, category, calories, author, is_author_recipe | фильтр `category` |
| `Product` | name, category, unit, default_price | — |
| `Store` | name, chain, address | — |
| `Price` | product, store, price, updated_at | — |
| `Review` | dish, user, created_at | — |
| `DailyRecipe` | user, date, target_calories | inline `DailyRecipeItem` |

Инлайн `IngredientItemInline` на странице `Dish` — для быстрого редактирования
состава администратором.

---

## 6. Сообщения и обработка ошибок

- Успех/ошибка — через `django.contrib.messages` (зелёный/красный баннер).
- Недоступно API Яндекса → сообщение «Не удалось получить данные карты,
  попробуйте позже», карта показывает заготовку.
- Нет блюд для точного подбора → рацион с `approximate=True` и пометкой `~`.

---

## 7. Безопасность

- Все POST-эндпоинты защищены CSRF (Django по умолчанию).
- `dish_like`, `map_search` — только POST, `@require_POST`.
- Доступ к чужому блюду на редактирование — 404 (`author` в фильтре).
- Секреты и ключи API — только из `.env` (`settings.py` читает через dotenv).
