from django.urls import path
from . import views

urlpatterns = [
    path('', views.stamp_list, name='stamp_list'),
    path('add/', views.stamp_add, name='stamp_add'),
    path('search/', views.stamp_search, name='stamp_search'),
    path('<int:pk>/edit/', views.stamp_edit, name='stamp_edit'),
    path('<int:pk>/delete/', views.stamp_delete, name='stamp_delete'),
    path('upload/', views.stamp_upload, name='stamp_upload'),
]