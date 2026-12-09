"""
Представления (views) приложения core.

Views тонкие: принимают запрос, вызывают сервис, выбирают шаблон.
Бизнес-логика — в core/services/ (doc/05-backend.md).
"""

from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from core import constants
from core.forms import (
    CalculatorForm,
    DishForm,
    IngredientFormSet,
    LoginForm,
    MapRequestForm,
    ProfileEditForm,
    RegisterForm,
    ReviewForm,
)
from core.models import DailyRecipe, DailyRecipeItem, Dish, Product, Store
from core.services import recipe_builder
from core.services import store_service
from core.services.calculator import compute_targets
from core.services.likes import toggle_like
from core.services.store_service import GeoError


def _dishes_queryset():
    """Базовый queryset блюд с предзагрузкой связей (doc/04-database.md §12)."""
    return Dish.objects.select_related("author").prefetch_related(
        "likes", "reviews", "ingredients__product"
    )


def index(request):
    """Главная: hero + лента последних/популярных блюд (doc/06 §8.1)."""
    dishes = _dishes_queryset().annotate(like_total=Count("likes"))[:12]
    return render(request, "index.html", {"dishes": dishes})


# ==================== Каталог и страницы блюд (doc/05-backend.md §2.1) ====================


def dish_list(request):
    """Каталог блюд с фильтром по категории и сортировкой."""
    dishes = _dishes_queryset()

    category = request.GET.get("category", "").strip()
    valid_categories = [c[0] for c in constants.CATEGORY_CHOICES]
    if category in valid_categories:
        dishes = dishes.filter(category=category)

    sort = request.GET.get("sort", "new")
    if sort == "likes":
        dishes = dishes.annotate(like_total=Count("likes")).order_by("-like_total")
    elif sort == "popular":
        dishes = dishes.annotate(like_total=Count("likes")).order_by("-like_total")
    elif sort == "cal_low":
        dishes = dishes.order_by("calories")
    elif sort == "cal_high":
        dishes = dishes.order_by("-calories")
    else:  # new
        sort = "new"
        dishes = dishes.order_by("-created_at")

    context = {
        "dishes": dishes,
        "categories": constants.CATEGORY_CHOICES,
        "current_category": category,
        "current_sort": sort,
    }
    return render(request, "dishes_list.html", context)


def dish_detail(request, pk):
    """Страница блюда: фото, КБЖУ, состав, лайки, отзывы (doc/06 §8.3)."""
    dish = get_object_or_404(
        Dish.objects.select_related("author").prefetch_related(
            "ingredients__product", "reviews__user", "likes"
        ),
        pk=pk,
    )
    is_liked = (
        request.user.is_authenticated
        and dish.likes.filter(pk=request.user.pk).exists()
    )
    context = {
        "dish": dish,
        "reviews": dish.reviews.all(),
        "is_liked": is_liked,
        "review_form": ReviewForm(),
    }
    return render(request, "dish_detail.html", context)


@login_required
@require_POST
def dish_like(request, pk):
    """Поставить/снять лайк. Возвращает JSON (doc/05-backend.md §2.1)."""
    dish = get_object_or_404(Dish, pk=pk)
    liked, count = toggle_like(request.user, dish)
    return JsonResponse({"liked": liked, "count": count})


@login_required
@require_POST
def dish_review(request, pk):
    """Добавить текстовый отзыв к блюду (doc/05-backend.md §2.1)."""
    dish = get_object_or_404(Dish, pk=pk)
    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)
        review.dish = dish
        review.user = request.user
        review.save()
        messages.success(request, "Отзыв добавлен.")
    else:
        messages.error(request, "Не удалось добавить отзыв. Проверьте текст.")
    return redirect(f"{dish.get_absolute_url()}#reviews")


# ==================== Аутентификация (doc/05-backend.md §2.2) ====================


def register(request):
    """Регистрация: создаёт пользователя, автологин, редирект на профиль."""
    if request.user.is_authenticated:
        return redirect("core:profile")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Регистрация прошла успешно. Добро пожаловать!")
            return redirect("core:profile")
    else:
        form = RegisterForm()
    return render(request, "auth/register.html", {"form": form})


def login_view(request):
    """Вход по email + пароль. Галочка «Запомнить меня» влияет на срок сессии."""
    if request.user.is_authenticated:
        return redirect("core:profile")
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if form.cleaned_data.get("remember"):
                # «Запомнить меня» — фиксированный срок (14 дней, settings.py)
                request.session.set_expiry(settings.SESSION_COOKIE_AGE)
            else:
                # Без галочки — сессия до закрытия браузера
                request.session.set_expiry(0)
            messages.success(request, "Вы успешно вошли в аккаунт.")
            return redirect("core:profile")
    else:
        form = LoginForm()
    return render(request, "auth/login.html", {"form": form})


@login_required
def logout_view(request):
    """Выход из аккаунта."""
    logout(request)
    messages.info(request, "Вы вышли из аккаунта.")
    return redirect("core:index")


# ==================== Профиль и свои блюда (doc/05-backend.md §2.3) ====================


@login_required
def profile(request):
    """Профиль: данные пользователя + табы «Мои блюда» / «Мой рацион»."""
    user = request.user
    my_dishes = Dish.objects.filter(author=user).select_related("author")
    context = {
        "user": user,
        "my_dishes": my_dishes[:6],
        "dishes_total": my_dishes.count(),
        "active_tab": "dishes",
    }
    return render(request, "profile/profile.html", context)


@login_required
def profile_edit(request):
    """Редактирование профиля (имя, фото, адрес, параметры тела)."""
    user = request.user
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, "Профиль обновлён.")
            return redirect("core:profile")
    else:
        form = ProfileEditForm(instance=user)
    return render(request, "profile/edit.html", {"form": form})


@login_required
def my_dishes(request):
    """Список блюд текущего пользователя."""
    dishes = Dish.objects.filter(author=request.user).select_related("author")
    return render(
        request, "profile/my_dishes.html", {"dishes": dishes, "active_tab": "dishes"}
    )


@login_required
def dish_add(request):
    """Добавление своего блюда с ингредиентами."""
    if request.method == "POST":
        form = DishForm(request.POST, request.FILES)
        formset = IngredientFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            dish = form.save(commit=False)
            dish.author = request.user
            dish.is_author_recipe = False
            dish.save()
            formset.instance = dish
            formset.save()
            messages.success(request, "Блюдо добавлено.")
            return redirect("core:my_dishes")
    else:
        form = DishForm()
        formset = IngredientFormSet()
    return render(request, "profile/add_dish.html", {"form": form, "formset": formset})


@login_required
def dish_edit(request, pk):
    """Редактирование своего блюда (только автор)."""
    dish = get_object_or_404(Dish, pk=pk, author=request.user)
    if request.method == "POST":
        form = DishForm(request.POST, request.FILES, instance=dish)
        formset = IngredientFormSet(request.POST, instance=dish)
        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, "Блюдо обновлено.")
            return redirect("core:my_dishes")
    else:
        form = DishForm(instance=dish)
        formset = IngredientFormSet(instance=dish)
    return render(
        request, "profile/add_dish.html", {"form": form, "formset": formset, "dish": dish}
    )


@login_required
@require_POST
def dish_delete(request, pk):
    """Удаление своего блюда (только автор)."""
    dish = get_object_or_404(Dish, pk=pk, author=request.user)
    dish.delete()
    messages.success(request, "Блюдо удалено.")
    return redirect("core:my_dishes")


@login_required
def my_recipe(request):
    """Мой рацион: последний сохранённый рацион пользователя (doc/05 §2.4)."""
    daily = (
        DailyRecipe.objects.filter(user=request.user)
        .prefetch_related("items__dish")
        .order_by("-date", "-created_at")
        .first()
    )
    totals = {"calories": 0, "protein": 0, "fat": 0, "carbs": 0}
    if daily:
        for item in daily.items.all():
            totals["calories"] += item.dish.calories
            totals["protein"] += item.dish.protein
            totals["fat"] += item.dish.fat
            totals["carbs"] += item.dish.carbs
    context = {"active_tab": "recipe", "daily": daily, "totals": totals}
    return render(request, "profile/my_recipe.html", context)


def _profile_targets(user):
    """Цели КБЖУ по профилю пользователя или None, если данных не хватает."""
    required = [user.weight, user.height, user.age, user.gender, user.activity, user.goal]
    if not all(required):
        return None
    return compute_targets(
        gender=user.gender,
        weight_kg=user.weight,
        height_cm=user.height,
        age=user.age,
        activity=user.activity,
        goal=user.goal,
    )


def _get_or_create_today_recipe(user, session):
    """Возвращает рацион пользователя на сегодня, создавая его при отсутствии.

    Цели берутся из последнего расчёта (сессия), затем из профиля; если
    данных нет — цели равны нулю (рацион собирается вручную).
    """
    today = date.today()
    daily = (
        DailyRecipe.objects.filter(user=user, date=today)
        .order_by("-created_at")
        .first()
    )
    if daily:
        return daily

    targets = session.get("calc", {}).get("targets") or _profile_targets(user)
    targets = targets or {"calories": 0, "protein": 0, "fat": 0, "carbs": 0}
    return DailyRecipe.objects.create(
        user=user,
        date=today,
        target_calories=targets.get("calories", 0),
        target_protein=targets.get("protein", 0),
        target_fat=targets.get("fat", 0),
        target_carbs=targets.get("carbs", 0),
    )


@login_required
@require_POST
def recipe_add_dish(request, pk):
    """Добавляет блюдо в рацион пользователя на сегодня (ручной конструктор)."""
    dish = get_object_or_404(Dish, pk=pk)
    daily = _get_or_create_today_recipe(request.user, request.session)
    if daily.items.filter(dish=dish).exists():
        messages.info(request, f"«{dish.name}» уже есть в рационе на сегодня.")
    else:
        DailyRecipeItem.objects.create(
            recipe=daily, dish=dish, meal=dish.category, approximate=False
        )
        messages.success(request, f"«{dish.name}» добавлено в рацион на сегодня.")
    return redirect("core:my_recipe")


@login_required
@require_POST
def recipe_remove_item(request, item_id):
    """Убирает блюдо из рациона пользователя."""
    item = get_object_or_404(DailyRecipeItem, pk=item_id, recipe__user=request.user)
    item.delete()
    messages.success(request, "Блюдо убрано из рациона.")
    return redirect("core:my_recipe")


# ==================== Калькулятор КБЖУ/ИМТ (doc/05-backend.md §2.5) ====================


@login_required
def calculator(request):
    """Калькулятор: GET — форма с подстановкой профиля; POST — расчёт в сессию."""
    user = request.user
    if request.method == "POST":
        form = CalculatorForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            # В сессию кладём JSON-сериализуемые значения
            request.session["calc"] = {
                "gender": data["gender"],
                "age": data["age"],
                "height": str(data["height"]),
                "weight": str(data["weight"]),
                "activity": data["activity"],
                "goal": data["goal"],
            }
            return redirect("core:calculator_result")
    else:
        # Подстановка данных из профиля (пользователь может изменить)
        initial = {}
        if user.gender:
            initial["gender"] = user.gender
        if user.age:
            initial["age"] = user.age
        if user.height:
            initial["height"] = user.height
        if user.weight:
            initial["weight"] = user.weight
        if user.activity:
            initial["activity"] = user.activity
        if user.goal:
            initial["goal"] = user.goal
        form = CalculatorForm(initial=initial)
    return render(request, "calculator/calculator.html", {"form": form})


@login_required
def calculator_result(request):
    """Результат: ИМТ + совет + суточные КБЖУ + рацион. Параметры — из сессии."""
    params = request.session.get("calc")
    if not params:
        messages.error(request, "Сначала заполните калькулятор.")
        return redirect("core:calculator")

    result = compute_targets(
        gender=params["gender"],
        weight_kg=Decimal(params["weight"]),
        height_cm=Decimal(params["height"]),
        age=params["age"],
        activity=params["activity"],
        goal=params["goal"],
    )

    recipe = recipe_builder.build(result)

    # Подписи категорий для шаблона (без кастомных фильтров)
    cat_labels = dict(constants.CATEGORY_CHOICES)
    for slot in recipe["slots"]:
        slot["category_label"] = cat_labels.get(slot["category"], slot["category"])

    # Список продуктов корзины кладём в сессию для страницы карты
    # (doc/05-backend.md §2.5.1, §2.6)
    params["products"] = [
        {
            "id": p["product"].id,
            "name": p["product"].name,
            "unit": p["product"].unit,
            "amount": p["amount"],
        }
        for p in recipe["products"]
    ]
    # Цели КБЖУ кладём в сессию — пригодятся при ручном добавлении блюд
    params["targets"] = {
        "calories": result["calories"],
        "protein": result["protein"],
        "fat": result["fat"],
        "carbs": result["carbs"],
    }
    request.session["calc"] = params

    context = {
        "result": result,
        "params": params,
        "recipe": recipe,
    }
    return render(request, "calculator/result.html", context)


@login_required
@require_POST
def recipe_save(request):
    """Сохраняет текущий рацион (из сессии) в профиль пользователя."""
    params = request.session.get("calc")
    if not params:
        messages.error(request, "Сначала рассчитайте рацион.")
        return redirect("core:calculator")

    result = compute_targets(
        gender=params["gender"],
        weight_kg=Decimal(params["weight"]),
        height_cm=Decimal(params["height"]),
        age=params["age"],
        activity=params["activity"],
        goal=params["goal"],
    )
    recipe = recipe_builder.build(result)

    if not recipe["slots"]:
        messages.error(request, "Не удалось собрать рацион: нет блюд в базе.")
        return redirect("core:calculator_result")

    daily = DailyRecipe.objects.create(
        user=request.user,
        date=date.today(),
        target_calories=result["calories"],
        target_protein=result["protein"],
        target_fat=result["fat"],
        target_carbs=result["carbs"],
    )
    for slot in recipe["slots"]:
        DailyRecipeItem.objects.create(
            recipe=daily,
            dish=slot["dish"],
            meal=slot["category"],
            approximate=slot["approximate"],
        )
    messages.success(request, "Рацион сохранён в профиль.")
    return redirect("core:my_recipe")


# ==================== Карта и корзина (doc/05-backend.md §2.6) ====================


def _basket_products(products_json):
    """Превращает JSON-список корзины в пары (Product, amount).

    products_json: [{"product_id": int, "amount": число}, ...].
    Несуществующие продукты пропускаются.
    """
    products = []
    for entry in products_json:
        product = Product.objects.filter(pk=entry["product_id"]).first()
        if product:
            products.append({"product": product, "amount": entry["amount"]})
    return products


def _session_products(request):
    """Корзина из сессии (продукты последнего расчёта) в формате сервиса."""
    calc = request.session.get("calc", {})
    products = []
    for p in calc.get("products", []):
        product = Product.objects.filter(pk=p["id"]).first()
        if product:
            products.append({"product": product, "amount": p["amount"]})
    return products


@login_required
def map_view(request):
    """Карта: адрес + корзина + магазины (doc/05-backend.md §2.6).

    GET — форма с адресом из профиля и продукты из сессии; расчёт делает
    map_search через fetch. POST — без JS: сохранить адрес и перерисовать.
    """
    user = request.user
    saved_address = request.session.get("map_address") or user.address
    if request.method == "POST":
        form = MapRequestForm(request.POST, profile_address=user.address)
        if form.is_valid():
            request.session["map_address"] = (
                form.cleaned_data["address"] or user.address
            )
            return redirect("core:map")
    else:
        form = MapRequestForm(
            initial={"address": saved_address}, profile_address=user.address
        )

    context = {
        "form": form,
        "products": request.session.get("calc", {}).get("products", []),
        "maps_api_key": settings.YANDEX_MAPS_API_KEY,
        "map_config": {
            "searchUrl": reverse("core:map_search"),
            "routePattern": reverse("core:map_route", args=[0]),
        },
    }
    return render(request, "map/map.html", context)


@login_required
@require_POST
def map_search(request):
    """JSON для map.js: геокодер → магазины → стоимость корзины (doc/07 §3).

    При недоступности геокодера — оффлайн-фолбэк: магазины из локальной БД,
    центр по первой точке Store (doc/05-backend.md §7).
    """
    address = request.POST.get("address", "").strip() or request.user.address
    form = MapRequestForm({"address": address, "products": request.POST.get("products", "")},
                          profile_address=request.user.address)
    if not form.is_valid():
        return JsonResponse(
            {"error": "Укажите адрес или добавьте его в профиль."}, status=400
        )

    products = _basket_products(form.cleaned_data["products"])

    # Запоминаем введённый адрес для страницы маршрута (кнопка работает через
    # fetch, форма в map_view не отправляется, doc/05-backend.md §2.6)
    resolved_address = form.cleaned_data["address"] or address
    if resolved_address:
        request.session["map_address"] = resolved_address

    offline = False
    notice = None
    store_rows = None
    try:
        lat, lng = store_service.geocode(resolved_address)
    except GeoError:
        # Оффлайн-фолбэк: центр по первому магазину, магазины из локальной БД
        offline = True
        notice = "Не удалось получить данные карты, попробуйте позже."
        store_rows = store_service.nearby_stores(None, None)
        if store_rows:
            lat, lng = store_rows[0]["lat"], store_rows[0]["lng"]
        else:
            return JsonResponse({"error": notice}, status=503)

    if store_rows is None:
        # Ближайшие магазины относительно введённого адреса
        store_rows = store_service.nearby_stores(lat, lng)
        within_radius = [
            row for row in store_rows
            if row.get("distance_km") is not None
            and row["distance_km"] * 1000 <= constants.STORE_RADIUS_M
        ]
        if store_rows and not within_radius:
            notice = "В радиусе 3 км магазинов сети не найдено — показаны ближайшие."

    stores = store_service.basket_cost(products, store_rows)
    return JsonResponse(
        {
            "center": [lat, lng],
            "offline": offline,
            "notice": notice,
            "radius_m": constants.STORE_RADIUS_M,
            "stores": stores,
        }
    )


@login_required
def map_route(request, store_id):
    """Страница маршрута «адрес пользователя → магазин» (doc/05 §2.6)."""
    store = get_object_or_404(Store, pk=store_id)
    address = request.session.get("map_address") or request.user.address

    # Стоимость корзины в этом магазине (из продуктов последнего расчёта)
    total = None
    products = _session_products(request)
    if products:
        for entry in store_service.basket_cost(products):
            if entry["id"] == store.pk:
                total = entry["total"]
                break

    # Координаты пользователя для прокладки маршрута (оффлайн — null)
    user_lat = user_lng = None
    try:
        user_lat, user_lng = store_service.geocode(address)
    except GeoError:
        pass

    context = {
        "store": store,
        "address": address,
        "total": total,
        "user_lat": user_lat,
        "user_lng": user_lng,
        "maps_api_key": settings.YANDEX_MAPS_API_KEY,
    }
    return render(request, "map/route.html", context)
