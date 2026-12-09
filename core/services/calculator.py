"""
Сервис расчёта ИМТ и суточных КБЖУ (doc/07-algorithms.md §1).

Все формулы и пороги соответствуют документации. Менять значения без
обновления doc/07-algorithms.md нельзя.
"""

from decimal import Decimal

from core import constants


def compute_bmi(height_cm, weight_kg):
    """Индекс массы тела: вес_кг / (рост_м)², округлённый до 0.1."""
    height_m = Decimal(str(height_cm)) / Decimal("100")
    if height_m <= 0:
        return 0.0
    bmi = Decimal(str(weight_kg)) / (height_m ** 2)
    return float(round(bmi, 1))


def interpret_bmi(bmi):
    """Возвращает (status, advice, tone) для значения ИМТ.

    tone — one of: 'success', 'warning', 'danger' (для цвета в UI).
    Категории ВОЗ (doc/07-algorithms.md §1.2).
    """
    if bmi < 18.5:
        return (
            "Недостаточный вес",
            "Наберите массу: увеличьте калорийность рациона.",
            "warning",
        )
    if bmi < 25.0:
        return (
            "Норма",
            "Вес в норме. Поддерживайте баланс и активность.",
            "success",
        )
    if bmi < 30.0:
        return (
            "Избыточный вес",
            "Снизьте калорийность, добавьте активность.",
            "warning",
        )
    if bmi < 35.0:
        return ("Ожирение I", "Рекомендуется консультация специалиста.", "danger")
    if bmi < 40.0:
        return ("Ожирение II", "Рекомендуется консультация специалиста.", "danger")
    return (
        "Ожирение III",
        "Настоятельно рекомендуется консультация врача.",
        "danger",
    )


def compute_bmr(gender, weight_kg, height_cm, age):
    """Базовый обмен по формуле Миффлина-Сан Жеора (doc/07 §1.3)."""
    base = Decimal("10") * Decimal(str(weight_kg))
    base += Decimal("6.25") * Decimal(str(height_cm))
    base -= Decimal("5") * Decimal(str(age))
    if gender == "M":
        base += Decimal("5")
    else:
        base -= Decimal("161")
    return float(base)


def compute_tdee(bmr, activity):
    """Суточный расход энергии: BMR × коэффициент активности (doc/07 §1.4)."""
    coeff = Decimal(str(constants.ACTIVITY_COEFF.get(activity, 1.2)))
    return float(Decimal(str(bmr)) * coeff)


def compute_targets(gender, weight_kg, height_cm, age, activity, goal):
    """Итоговые целевые калории, БЖУ, ИМТ и совет (doc/07 §1.5–1.7)."""
    bmi = compute_bmi(height_cm, weight_kg)
    status, advice, tone = interpret_bmi(bmi)

    bmr = compute_bmr(gender, weight_kg, height_cm, age)
    tdee = compute_tdee(bmr, activity)

    factor = Decimal(str(constants.GOAL_FACTOR.get(goal, 1.0)))
    target_calories = Decimal(str(tdee)) * factor

    protein_g = target_calories * Decimal(str(constants.MACRO_SPLIT["protein"]))
    protein_g /= Decimal(str(constants.KCAL_PER_G["protein"]))
    fat_g = target_calories * Decimal(str(constants.MACRO_SPLIT["fat"]))
    fat_g /= Decimal(str(constants.KCAL_PER_G["fat"]))
    carbs_g = target_calories * Decimal(str(constants.MACRO_SPLIT["carbs"]))
    carbs_g /= Decimal(str(constants.KCAL_PER_G["carbs"]))

    return {
        "bmi": bmi,
        "bmi_status": status,
        "bmi_tone": tone,
        "advice": advice,
        "calories": int(round(target_calories)),
        "protein": int(round(protein_g)),
        "fat": int(round(fat_g)),
        "carbs": int(round(carbs_g)),
    }
