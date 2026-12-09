"""
Формы проекта FoodWay (doc/05-backend.md §3).

На этапе аутентификации — RegisterForm и LoginForm.
Остальные формы добавляются на последующих этапах.
"""

import json

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from core import constants
from core.models import Dish, IngredientItem, Product, Review, User


class RegisterForm(UserCreationForm):
    """Форма регистрации пользователя (логин — email)."""

    first_name = forms.CharField(label="Имя", max_length=80)
    last_name = forms.CharField(label="Фамилия", max_length=80)
    email = forms.EmailField(label="Email")

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")


class LoginForm(AuthenticationForm):
    """Форма входа: email, пароль и «Запомнить меня»."""

    remember = forms.BooleanField(label="Запомнить меня", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Поле логина по email (USERNAME_FIELD = email)
        self.fields["username"].label = "Email"


class ReviewForm(forms.ModelForm):
    """Форма текстового отзыва к блюду (doc/05-backend.md §3)."""

    class Meta:
        model = Review
        fields = ("text",)
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Напишите отзыв...",
                    "aria-label": "Текст отзыва",
                }
            )
        }

    def clean_text(self):
        """Проверяет длину текста: 5–1000 символов."""
        text = self.cleaned_data["text"].strip()
        if len(text) < 5:
            raise forms.ValidationError("Отзыв слишком короткий (минимум 5 символов).")
        if len(text) > 1000:
            raise forms.ValidationError("Отзыв слишком длинный (максимум 1000 символов).")
        return text


# ==================== Профиль и блюда (Этап 5) ====================


class ProfileEditForm(forms.ModelForm):
    """Редактирование профиля пользователя (doc/05-backend.md §3)."""

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "photo",
            "address",
            "weight",
            "height",
            "gender",
            "age",
            "activity",
            "goal",
        )
        widgets = {
            "first_name": forms.TextInput(attrs={"placeholder": "Имя"}),
            "last_name": forms.TextInput(attrs={"placeholder": "Фамилия"}),
            "address": forms.TextInput(attrs={"placeholder": "ул. Ленина, 5"}),
            "weight": forms.NumberInput(attrs={"placeholder": "75", "min": 20, "max": 400}),
            "height": forms.NumberInput(attrs={"placeholder": "180", "min": 80, "max": 270}),
            "gender": forms.Select(),
            "age": forms.NumberInput(attrs={"placeholder": "28", "min": 10, "max": 120}),
            "activity": forms.Select(),
            "goal": forms.Select(),
        }


class IngredientForm(forms.ModelForm):
    """Строка ингредиента блюда (модель IngredientItem)."""

    class Meta:
        model = IngredientItem
        fields = ("product", "amount")
        widgets = {
            "product": forms.Select(attrs={"class": "form-select", "aria-label": "Продукт"}),
            "amount": forms.NumberInput(
                attrs={"placeholder": "150", "min": 1, "aria-label": "Количество, г/мл"}
            ),
        }

    def clean_amount(self):
        """Количество должно быть не меньше 1 г/мл."""
        amount = self.cleaned_data.get("amount")
        if amount is not None and amount < 1:
            raise forms.ValidationError("Количество должно быть не меньше 1 г/мл.")
        return amount


IngredientFormSet = forms.inlineformset_factory(
    Dish,
    IngredientItem,
    form=IngredientForm,
    fields=("product", "amount"),
    extra=1,
    can_delete=True,
)


class DishForm(forms.ModelForm):
    """Форма создания/редактирования блюда (doc/05-backend.md §3)."""

    class Meta:
        model = Dish
        fields = ("name", "category", "photo", "calories", "protein", "fat", "carbs", "composition")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Название блюда"}),
            "category": forms.Select(),
            "composition": forms.Textarea(attrs={"rows": 5, "placeholder": "Описание/приготовление..."}),
            "calories": forms.NumberInput(attrs={"placeholder": "320"}),
            "protein": forms.NumberInput(attrs={"placeholder": "12"}),
            "fat": forms.NumberInput(attrs={"placeholder": "8"}),
            "carbs": forms.NumberInput(attrs={"placeholder": "52"}),
        }

    def clean_photo(self):
        """Проверка типа и размера фото (doc/05-backend.md §5)."""
        photo = self.cleaned_data.get("photo")
        if photo:
            # Проверка формата
            allowed_formats = ["image/jpeg", "image/png", "image/webp"]
            if photo.content_type not in allowed_formats:
                raise forms.ValidationError(
                    "Разрешены только JPG, PNG, WEBP."
                )
            # Проверка размера: 5 МБ
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Размер файла не должен превышать 5 МБ.")
        return photo


class CalculatorForm(forms.Form):
    """Форма калькулятора КБЖУ/ИМТ (doc/05-backend.md §3).

    Все поля обязательны: без полного заполнения результат не выдаётся
    (решение пользователя).
    """

    gender = forms.ChoiceField(
        label="Пол",
        choices=constants.GENDER_CHOICES,
        widget=forms.RadioSelect(attrs={"required": True, "data-label": "Пол"}),
    )
    age = forms.IntegerField(
        label="Возраст", min_value=10, max_value=120,
        widget=forms.NumberInput(attrs={"placeholder": "25", "required": True, "data-label": "возраст"}),
    )
    height = forms.DecimalField(
        label="Рост, см", max_digits=5, decimal_places=1, min_value=80, max_value=270,
        widget=forms.NumberInput(attrs={"placeholder": "170", "required": True, "data-label": "рост"}),
    )
    weight = forms.DecimalField(
        label="Вес, кг", max_digits=5, decimal_places=2, min_value=20, max_value=400,
        widget=forms.NumberInput(attrs={"placeholder": "65", "required": True, "data-label": "вес"}),
    )
    activity = forms.ChoiceField(
        label="Уровень активности",
        choices=constants.ACTIVITY_CHOICES,
        widget=forms.RadioSelect(attrs={"required": True, "data-label": "уровень активности"}),
    )
    goal = forms.ChoiceField(
        label="Цель",
        choices=constants.GOAL_CHOICES,
        widget=forms.RadioSelect(attrs={"required": True, "data-label": "цель"}),
    )


class MapRequestForm(forms.Form):
    """Форма карты: адрес и список продуктов корзины (doc/05-backend.md §3).

    Адрес обязателен, если у пользователя не заполнен адрес профиля.
    Продукты передаются скрытым полем как JSON-строка [{product_id, amount}];
    валидация формата выполняется в clean_products.
    """

    address = forms.CharField(
        label="Адрес",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "ул. Ленина, 5"}),
    )
    products = forms.CharField(required=False, widget=forms.HiddenInput())

    def __init__(self, *args, profile_address="", **kwargs):
        super().__init__(*args, **kwargs)
        # Если адрес профиля есть — поле необязательно; иначе обязательно
        self.profile_address = profile_address
        self.fields["address"].required = not profile_address

    def clean_products(self):
        """Разбирает JSON со списком продуктов в список {product_id, amount}."""
        raw = self.cleaned_data.get("products") or "[]"
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            raise forms.ValidationError("Некорректный список продуктов.")
        if not isinstance(data, list):
            raise forms.ValidationError("Некорректный список продуктов.")

        result = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            try:
                product_id = int(entry["product_id"])
                amount = float(entry["amount"])
            except (KeyError, ValueError, TypeError):
                continue
            if amount > 0:
                result.append({"product_id": product_id, "amount": amount})
        return result
