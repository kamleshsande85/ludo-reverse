from django.urls import path
from . import views
urlpatterns = [
    path('auth/register/', views.register),
    path('auth/login/', views.login),
    path('rooms/', views.create_room),
    path('rooms/<str:code>/join/', views.join_room),
]
