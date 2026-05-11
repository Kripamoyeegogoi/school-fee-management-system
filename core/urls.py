from django.urls import path
from . import views

urlpatterns = [
    path('', views.DashboardView.as_view(), name='dashboard'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('settings/', views.SettingsView.as_view(), name='settings'),
    path('settings/year/<int:pk>/delete/', views.AcademicYearDeleteView.as_view(), name='year-delete'),
    path('settings/year/<int:pk>/set-active/', views.AcademicYearSetActiveView.as_view(), name='year-set-active'),
]
