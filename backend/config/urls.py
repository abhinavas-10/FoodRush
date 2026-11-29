from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from apps.restaurants.views import RestaurantViewSet
router = DefaultRouter()
router.register("restaurants", RestaurantViewSet, basename="restaurant")

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def current_user(request):
    return Response({"id": request.user.id, "username": request.user.username, "email": request.user.email, "role": request.user.role})

urlpatterns = [path("admin/", admin.site.urls), path("api/v1/auth/token/", TokenObtainPairView.as_view()), path("api/v1/auth/token/refresh/", TokenRefreshView.as_view()), path("api/v1/auth/me/", current_user), path("api/v1/", include(router.urls))]
