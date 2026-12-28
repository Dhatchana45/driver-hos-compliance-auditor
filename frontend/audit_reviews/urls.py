from django.urls import path
from . import views

urlpatterns = [
    path("", views.audit_review_list_view, name="audit_review_list"),
]