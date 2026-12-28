from django.urls import path
from . import views

urlpatterns = [
    path("", views.notification_list_view, name="notification_list"),
    path("<int:notification_id>/", views.notification_detail_view, name="notification_detail"),
    path("<int:notification_id>/read/", views.mark_notification_read_view, name="notification_read"),
    path("read-all/", views.mark_all_notifications_read_view, name="notification_read_all"),
]
