"""
Регистрация моделей в Django Admin (doc/05-backend.md §5).
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from core.models import (
    DailyRecipe,
    DailyRecipeItem,
    Dish,
    DishLike,
    IngredientItem,
    Price,
    Product,
    Review,
    Store,
    User,
)


# ==================== User ====================

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Админка пользователя с логином по email."""

    list_display = ("email", "last_name", "first_name", "is_staff")
    ordering = ("email",)
    search_fields = ("email", "last_name", "first_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Личные данные", {"fields": ("first_name", "last_name", "photo", "address")}),
        (
            "Параметры тела",
            {"fields": ("weight", "height", "gender", "age", "activity", "goal")},
        ),
        (
            "Права",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "first_name", "last_name", "password1", "password2"),
            },
        ),
    )


# ==================== Dish ====================

class IngredientItemInline(admin.TabularInline):
    """Состав блюда в админке (doc/05-backend.md §5)."""
    model = IngredientItem
    extra = 1
    autocomplete_fields = ("product",)


@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "calories", "author", "is_author_recipe", "created_at")
    list_filter = ("category", "is_author_recipe")
    search_fields = ("name",)
    inlines = [IngredientItemInline]


# ==================== Product ====================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "unit", "default_price")
    search_fields = ("name",)


# ==================== Store ====================

@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("name", "chain", "address")
    search_fields = ("name", "chain")


# ==================== Price ====================

class PriceInline(admin.TabularInline):
    model = Price
    extra = 0
    autocomplete_fields = ("product",)


@admin.register(Price)
class PriceAdmin(admin.ModelAdmin):
    list_display = ("product", "store", "price", "updated_at")
    list_filter = ("store", "product")
    autocomplete_fields = ("product", "store")


# ==================== Review ====================

class ReviewInline(admin.TabularInline):
    model = Review
    extra = 0


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("dish", "user", "created_at")
    list_filter = ("dish",)
    search_fields = ("text",)


# ==================== DailyRecipe ====================

class DailyRecipeItemInline(admin.TabularInline):
    model = DailyRecipeItem
    extra = 0
    autocomplete_fields = ("dish",)


@admin.register(DailyRecipe)
class DailyRecipeAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "target_calories", "target_protein", "target_fat", "target_carbs", "created_at")
    list_filter = ("date",)
    inlines = [DailyRecipeItemInline]


# ==================== DishLike ====================

@admin.register(DishLike)
class DishLikeAdmin(admin.ModelAdmin):
    list_display = ("dish", "user", "created_at")
    list_filter = ("dish",)
