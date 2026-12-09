"""
Сервис лайков блюд (doc/05-backend.md §2.1).
"""

from core.models import Dish, DishLike


def toggle_like(user, dish):
    """Ставит или снимает лайк. Возвращает (liked, count).

    liked — итоговое состояние (поставлен ли лайк после вызова),
    count — актуальное число лайков блюда.
    """
    existing = DishLike.objects.filter(dish=dish, user=user).first()
    if existing:
        existing.delete()
        liked = False
    else:
        DishLike.objects.create(dish=dish, user=user)
        liked = True
    count = DishLike.objects.filter(dish=dish).count()
    return liked, count
