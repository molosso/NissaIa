from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok", "service": "auth-service"})


urlpatterns = [
    path("health", health),
    path("api/auth/", include("users.urls")),
]

