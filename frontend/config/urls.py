"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from accounts import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.login_view, name="login"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("logout/", views.logout_view, name="logout"),
    path("drivers/", include("drivers.urls")),
    path(
    "driver-registrations/",
    include("driver_registrations.urls"),
),
    path("carriers/", include("carriers.urls")),
    path("evidence/", include("evidence.urls")),
    path("audit-reviews/", include("audit_reviews.urls")),
    path("hos-timeline/", include("hos_timeline.urls")),
    path("hos-audits/", include("hos_audits.urls")),
    path("schedules/", include("hos_schedule_ui.urls")),
    path("hos-logs/", include("hos_logs.urls")),
    path("notifications/", include("notifications.urls")),
    path("reports/", include("reports.urls")),
    path("profile/", views.profile_view, name="profile"),
path(
    "change-password/",
    views.change_password_view,
    name="change_password",
),

path("gps-devices/", include("gps_devices.urls")),
]
