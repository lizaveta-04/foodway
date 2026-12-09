"""
Модели данных проекта FoodWay.

Полное описание полей и связей — в doc/04-database.md.
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models

from core import constants


class UserManager(BaseUserManager):
    """Менеджер пользователя с логином по email."""

    def create_user(self, email, first_name, last_name, password=None, **extra):
        """Создаёт и сохраняет обычного пользователя."""
        if not email:
            raise ValueError("Email обязателен")
        email = self.normalize_email(email)
        user = self.model(email=email, first_name=first_name, last_name=last_name, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, first_name, last_name, password=None, **extra):
        """Создаёт суперадминистратора."""
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        return self.create_user(email, first_name, last_name, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    """Пользователь FoodWay: логин — email, профиль и параметры тела."""

    email = models.EmailField("Email", unique=True)
    first_name = models.CharField("Имя", max_length=80)
    last_name = models.CharField("Фамилия", max_length=80)
    photo = models.ImageField("Фото профиля", upload_to="avatars/", blank=True, null=True)
    address = models.CharField("Адрес", max_length=255, blank=True)

    weight = models.DecimalField("Вес, кг", max_digits=5, decimal_places=2, blank=True, null=True)
    height = models.DecimalField("Рост, см", max_digits=5, decimal_places=1, blank=True, null=True)
    gender = models.CharField("Пол", max_length=1, choices=constants.GENDER_CHOICES, blank=True)
    age = models.PositiveSmallIntegerField("Возраст", blank=True, null=True)
    activity = models.CharField(
        "Активность", max_length=4, choices=constants.ACTIVITY_CHOICES, blank=True
    )
    goal = models.CharField("Цель", max_length=5, choices=constants.GOAL_CHOICES, blank=True)

    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Персонал", default=False)
    date_joined = models.DateTimeField("Дата регистрации", auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        """Полное имя пользователя."""
        return f"{self.first_name} {self.last_name}"


class Product(models.Model):
    """Справочник продуктов (doc/04-database.md §5)."""

    name = models.CharField("Название", max_length=120, unique=True)
    category = models.CharField("Группа", max_length=50)
    unit = models.CharField("Единица", max_length=3, choices=constants.UNIT_CHOICES, default="g")
    default_price = models.DecimalField(
        "Средняя цена за 100 г/мл", max_digits=8, decimal_places=2
    )

    class Meta:
        verbose_name = "Продукт"
        verbose_name_plural = "Продукты"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Dish(models.Model):
    """Блюдо (doc/04-database.md §3)."""

    name = models.CharField("Название", max_length=150)
    photo = models.ImageField("Фото блюда", upload_to="dishes/")
    category = models.CharField("Приём пищи", max_length=10, choices=constants.CATEGORY_CHOICES)
    calories = models.PositiveSmallIntegerField("Ккал на порцию")
    protein = models.PositiveSmallIntegerField("Белки, г")
    fat = models.PositiveSmallIntegerField("Жиры, г")
    carbs = models.PositiveSmallIntegerField("Углеводы, г")
    composition = models.TextField("Состав / приготовление")
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="dishes", verbose_name="Автор"
    )
    is_author_recipe = models.BooleanField("Блюдо от разработчиков", default=False)
    likes = models.ManyToManyField(
        User, through="DishLike", related_name="liked_dishes", verbose_name="Лайки"
    )
    created_at = models.DateTimeField("Дата", auto_now_add=True)

    class Meta:
        verbose_name = "Блюдо"
        verbose_name_plural = "Блюда"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["-calories"]),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        """URL страницы блюда (core:dish_detail)."""
        from django.urls import reverse

        return reverse("core:dish_detail", args=[self.pk])

    @property
    def likes_count(self):
        """Количество лайков."""
        return self.likes.count()

    @property
    def reviews_count(self):
        """Количество отзывов."""
        return self.reviews.count()


class DishLike(models.Model):
    """Лайк пользователя на блюдо (doc/04-database.md §4)."""

    dish = models.ForeignKey(Dish, on_delete=models.CASCADE, verbose_name="Блюдо")
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Пользователь")
    created_at = models.DateTimeField("Когда лайкнул", auto_now_add=True)

    class Meta:
        verbose_name = "Лайк"
        verbose_name_plural = "Лайки"
        constraints = [
            models.UniqueConstraint(fields=["dish", "user"], name="uniq_dish_like")
        ]

    def __str__(self):
        return f"{self.user} → {self.dish}"


class IngredientItem(models.Model):
    """Строка состава блюда: продукт и количество (doc/04-database.md §6)."""

    dish = models.ForeignKey(
        Dish, on_delete=models.CASCADE, related_name="ingredients", verbose_name="Блюдо"
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="used_in",
        verbose_name="Продукт",
    )
    amount = models.PositiveIntegerField("Количество, г/мл")

    class Meta:
        verbose_name = "Ингредиент"
        verbose_name_plural = "Ингредиенты"
        ordering = ["id"]
        indexes = [models.Index(fields=["dish"])]

    def __str__(self):
        return f"{self.product} — {self.amount}"


class Store(models.Model):
    """Магазин (doc/04-database.md §7)."""

    yandex_org_id = models.CharField("ID организации Яндекса", max_length=100, blank=True)
    name = models.CharField("Название", max_length=150)
    chain = models.CharField("Сеть", max_length=100)
    address = models.CharField("Адрес", max_length=255)
    lat = models.DecimalField("Широта", max_digits=9, decimal_places=6)
    lng = models.DecimalField("Долгота", max_digits=9, decimal_places=6)

    class Meta:
        verbose_name = "Магазин"
        verbose_name_plural = "Магазины"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["yandex_org_id"],
                name="uniq_store_yandex_id",
                condition=~models.Q(yandex_org_id=""),
            )
        ]

    def __str__(self):
        return self.name


class Price(models.Model):
    """Цена продукта в магазине (doc/04-database.md §8)."""

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="prices", verbose_name="Продукт"
    )
    store = models.ForeignKey(
        Store, on_delete=models.CASCADE, related_name="prices", verbose_name="Магазин"
    )
    price = models.DecimalField("Цена за 100 г/мл", max_digits=8, decimal_places=2)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        verbose_name = "Цена"
        verbose_name_plural = "Цены"
        ordering = ["product", "store"]
        constraints = [
            models.UniqueConstraint(fields=["product", "store"], name="uniq_price")
        ]

    def __str__(self):
        return f"{self.product} @ {self.store} = {self.price}"


class Review(models.Model):
    """Текстовый отзыв к блюду (doc/04-database.md §9)."""

    dish = models.ForeignKey(
        Dish, on_delete=models.CASCADE, related_name="reviews", verbose_name="Блюдо"
    )
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="reviews", verbose_name="Автор"
    )
    text = models.TextField("Текст отзыва")
    created_at = models.DateTimeField("Дата", auto_now_add=True)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Отзыв {self.user} на {self.dish}"


class DailyRecipe(models.Model):
    """Сохранённый рацион пользователя на день (doc/04-database.md §10)."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="recipes", verbose_name="Владелец"
    )
    date = models.DateField("Дата")
    target_calories = models.PositiveSmallIntegerField("Целевые ккал")
    target_protein = models.PositiveSmallIntegerField("Целевые белки, г")
    target_fat = models.PositiveSmallIntegerField("Целевые жиры, г")
    target_carbs = models.PositiveSmallIntegerField("Целевые углеводы, г")
    created_at = models.DateTimeField("Когда создан", auto_now_add=True)

    class Meta:
        verbose_name = "Рацион"
        verbose_name_plural = "Рационы"
        ordering = ["-date"]

    def __str__(self):
        return f"Рацион {self.user} на {self.date}"


class DailyRecipeItem(models.Model):
    """Блюдо в рационе (doc/04-database.md §11)."""

    recipe = models.ForeignKey(
        DailyRecipe, on_delete=models.CASCADE, related_name="items", verbose_name="Рацион"
    )
    dish = models.ForeignKey(
        Dish, on_delete=models.PROTECT, related_name="in_recipes", verbose_name="Блюдо"
    )
    meal = models.CharField("Приём пищи", max_length=10, choices=constants.CATEGORY_CHOICES)
    approximate = models.BooleanField("Пометка ~ (нет точного совпадения)", default=False)

    class Meta:
        verbose_name = "Слот рациона"
        verbose_name_plural = "Слоты рациона"
        ordering = ["id"]

    def __str__(self):
        return f"{self.meal}: {self.dish}"
