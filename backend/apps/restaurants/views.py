from django.db.models import Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from apps.menu.models import MenuItem
from .models import Restaurant
from .serializers import RestaurantSerializer

class RestaurantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RestaurantSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"
    def get_queryset(self):
        queryset = Restaurant.objects.filter(is_published=True)
        cuisine = self.request.query_params.get("cuisine")
        search = self.request.query_params.get("search")
        if cuisine and cuisine.lower() != "all":
            queryset = queryset.filter(cuisine__iexact=cuisine)
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(cuisine__icontains=search) | Q(description__icontains=search))
        return queryset
    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        restaurant = self.get_object()
        response.data["menu"] = list(self.get_menu_queryset(restaurant).values("id", "name", "description", "price", "image_url", "is_vegetarian", "category__name"))
        return response

    def get_menu_queryset(self, restaurant):
        return MenuItem.objects.filter(category__restaurant=restaurant, is_available=True)

    @action(detail=True, methods=["get"], url_path="menu")
    def menu(self, request, slug=None):
        restaurant = self.get_object()
        items = self.get_menu_queryset(restaurant).values("id", "name", "description", "price", "image_url", "is_vegetarian", "category__name")
        return Response(list(items))
