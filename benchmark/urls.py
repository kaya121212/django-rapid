"""URL configuration for benchmark."""

from django.urls import path
from .django_app import views

urlpatterns = [
    path('users/', views.users_list),
    path('posts/', views.posts_list),
    path('products/', views.products_list),
    path('mixed/', views.mixed_data),
    path('create-user/', views.create_user),
    path('create-user-api/', views.create_user_api),
    path('users-plain/', views.users_plain),
    path('users-msgspec-direct/', views.users_msgspec_direct),
]
