from django.http import JsonResponse
from django.urls import include, path


def health(_request):
    return JsonResponse({"status": "ok", "service": "data-service"})


urlpatterns = [
    path("health", health),
    path("", include("clinical.urls")),
]

