from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Tavolaro · administração técnica"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("relatorios.urls")),
]
