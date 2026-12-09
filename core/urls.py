"""
URL-маршруты приложения core (doc/05-backend.md §1).

На этапе аутентификации определены: регистрация, вход, выход, профиль.
"""

from django.urls import path

from core import views

app_name = "core"

urlpatterns = [
    path("", views.index, name="index"),
    # Каталог и блюда (doc/05-backend.md §1)
    path("dishes/", views.dish_list, name="dish_list"),
    path("dish/<int:pk>/", views.dish_detail, name="dish_detail"),
    path("dish/<int:pk>/like/", views.dish_like, name="dish_like"),
    path("dish/<int:pk>/review/", views.dish_review, name="dish_review"),
    path("dish/<int:pk>/add-to-recipe/", views.recipe_add_dish, name="recipe_add_dish"),
    # Аутентификация (doc/05-backend.md §2.2)
    path("register/", views.register, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    # Профиль и свои блюда (doc/05-backend.md §2.3)
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("profile/my-dishes/", views.my_dishes, name="my_dishes"),
    path("profile/my-dishes/add/", views.dish_add, name="dish_add"),
    path("profile/my-dishes/<int:pk>/edit/", views.dish_edit, name="dish_edit"),
    path("profile/my-dishes/<int:pk>/delete/", views.dish_delete, name="dish_delete"),
    path("profile/my-recipe/", views.my_recipe, name="my_recipe"),
    path(
        "profile/my-recipe/item/<int:item_id>/remove/",
        views.recipe_remove_item,
        name="recipe_remove_item",
    ),
    # Калькулятор (doc/05-backend.md §2.5)
    path("calculator/", views.calculator, name="calculator"),
    path("calculator/result/", views.calculator_result, name="calculator_result"),
    path("calculator/result/save/", views.recipe_save, name="recipe_save"),
    # Карта и корзина (doc/05-backend.md §2.6)
    path("map/", views.map_view, name="map"),
    path("map/search/", views.map_search, name="map_search"),
    path("map/route/<int:store_id>/", views.map_route, name="map_route"),
]
