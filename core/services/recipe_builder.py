"""
Сервис подбора рациона на день (doc/07-algorithms.md §2).

Алгоритм:
- обязательные приёмы: завтрак, обед, ужин (всегда присутствуют);
- окно подбора: ±MEAL_TOLERANCE (15%), при пустоте → ±MEAL_TOLERANCE_WIDE (30%),
  при полном отсутствии → ближайшее блюдо с пометкой approximate=True;
- если дефицит калорий > DEFICIT_THRESHOLD (10%) — добавляем перекус/напиток/
  десерт из резерва.
Бизнес-логика вынесена из views (doc/03-architecture.md).
"""

from core import constants
from core.models import Dish


def _pick(category, target_calories):
    """Подбирает лучшее блюдо категории под целевые калории.

    Возвращает (dish, approximate) или (None, False), если блюд нет.
    """
    candidates = list(Dish.objects.filter(category=category))
    if not candidates:
        return None, False

    target = max(int(target_calories), 1)

    def score(dish):
        # Сумма относительных отклонений КБЖУ (doc/07 §2.3 шаг e)
        return (
            abs(dish.calories - target) / target
        )

    # Шаг 1: узкое окно ±15%
    low = target * (1 - constants.MEAL_TOLERANCE)
    high = target * (1 + constants.MEAL_TOLERANCE)
    in_range = [d for d in candidates if low <= d.calories <= high]
    if in_range:
        return min(in_range, key=score), False

    # Шаг 2: широкое окно ±30%
    low = target * (1 - constants.MEAL_TOLERANCE_WIDE)
    high = target * (1 + constants.MEAL_TOLERANCE_WIDE)
    in_range = [d for d in candidates if low <= d.calories <= high]
    if in_range:
        return min(in_range, key=score), True

    # Шаг 3: ближайшее блюдо категории, пометка «~»
    return min(candidates, key=score), True


def build(targets):
    """Строит рацион на день под целевые КБЖУ.

    targets: dict с ключами calories, protein, fat, carbs.
    Возвращает {"slots": [...], "products": [...], "totals": {...}}.
    """
    target_calories = targets["calories"]
    slots = []

    # 1. Обязательные приёмы пищи (завтрак, обед, ужин)
    for category in ("BREAKFAST", "LUNCH", "DINNER"):
        share = constants.MEAL_SHARE[category]
        meal_target = target_calories * share
        dish, approximate = _pick(category, meal_target)
        if dish:
            slots.append({"category": category, "dish": dish, "approximate": approximate})

    # 2. Итоги по обязательным приёмам
    totals = _sum_totals(slots)

    # 3. Дефицит калорий → добавляем перекус/напиток/десерт из резерва
    deficit = target_calories - totals["calories"]
    if deficit > target_calories * constants.DEFICIT_THRESHOLD:
        for category in ("SNACK", "DRINK", "DESSERT"):
            if deficit <= target_calories * constants.DEFICIT_THRESHOLD:
                break
            dish, approximate = _pick(category, deficit)
            if dish:
                slots.append(
                    {"category": category, "dish": dish, "approximate": approximate}
                )
                deficit -= dish.calories

    totals = _sum_totals(slots)

    # 4. Агрегация продуктов для корзины
    products = _collect_products(slots)

    return {"slots": slots, "products": products, "totals": totals}


def _sum_totals(slots):
    """Суммирует КБЖУ по слотам рациона."""
    return {
        "calories": sum(s["dish"].calories for s in slots),
        "protein": sum(s["dish"].protein for s in slots),
        "fat": sum(s["dish"].fat for s in slots),
        "carbs": sum(s["dish"].carbs for s in slots),
    }


def _collect_products(slots):
    """Агрегирует ингредиенты всех блюд по продуктам (для карты, doc/07 §3.3).

    Возвращает список {"product": Product, "amount": суммарно г/мл}.
    """
    aggregated = {}
    for slot in slots:
        for item in slot["dish"].ingredients.select_related("product"):
            entry = aggregated.setdefault(
                item.product_id, {"product": item.product, "amount": 0}
            )
            entry["amount"] += item.amount
    return list(aggregated.values())
