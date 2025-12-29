from django.urls import path
from . import views

app_name = 'journal'

urlpatterns = [
    path('calendar/', views.calendar_view, name='calendar'),
    path('stats/', views.stats_view, name='stats'),
    path('hourly-analysis/', views.hourly_analysis, name='hourly_analysis'),
]
