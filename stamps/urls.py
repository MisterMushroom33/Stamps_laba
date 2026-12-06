from django.urls import path
from . import views

urlpatterns = [
    path('', views.stamp_list, name='stamp_list'),
    path('add/', views.stamp_add, name='stamp_add'),
    path('upload/', views.stamp_upload, name='stamp_upload'),
]

urlpatterns = [
    path('', views.stamp_list, name='stamp_list'),
    path('add/', views.stamp_add, name='stamp_add'),
    path('search/', views.stamp_search, name='stamp_search'),
    path('upload/', views.stamp_upload, name='stamp_upload'),
]