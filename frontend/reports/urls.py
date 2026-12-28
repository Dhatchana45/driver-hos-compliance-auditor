
from django.urls import path
from . import views

urlpatterns = [
    path("", views.reports_dashboard_view, name="reports_dashboard"),
]

from django.urls import path
from . import views

urlpatterns = [
    path("", views.reports_dashboard_view, name="reports_dashboard"),
    path("download/", views.reports_download_view, name="reports_download"),
]
