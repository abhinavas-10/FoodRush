from django.db.models import F, Q
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError
from decimal import Decimal, InvalidOperation
from apps.menu.models import MenuItem
from .models import Restaurant
from .serializers import RestaurantSerializer

class RestaurantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RestaurantSerializer
    permission_classes = [AllowAny]
    lookup_field = "slug"
    def get_queryset(self):
        queryset = Restaurant.objects.filter(is_published=True, is_suspended=False)
        cuisine = self.request.query_params.get("cuisine")
        search = self.request.query_params.get("search")
        if cuisine and cuisine.lower() != "all":
            queryset = queryset.filter(cuisine__iexact=cuisine)
        if search:
            queryset = queryset.filter(Q(name__icontains=search) | Q(cuisine__icontains=search) | Q(description__icontains=search))
        if self.request.query_params.get("open") == "true": queryset=queryset.filter(is_open=True)
        if self.request.query_params.get("min_rating"):
            try:
                minimum=float(self.request.query_params["min_rating"])
                if not 0<=minimum<=5:raise ValueError()
                queryset=queryset.filter(rating__gte=minimum)
            except ValueError: raise ValidationError({"min_rating":"Use a rating from 0 through 5."})
        sort=self.request.query_params.get("sort")
        if sort=="rating":queryset=queryset.order_by("-rating","name")
        elif sort=="delivery_time":queryset=queryset.order_by("delivery_minutes","name")
        return queryset
    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        restaurant = self.get_object()
        response.data["menu"] = self.menu_payload(restaurant)
        return response

    def get_menu_queryset(self, restaurant):
        queryset=MenuItem.objects.filter(category__restaurant=restaurant, category__is_active=True, is_available=True).select_related("category").prefetch_related("option_groups__options")
        from django.utils import timezone
        now=timezone.localtime().time()
        same_day=Q(available_from__lte=F("available_until"))&Q(available_from__lte=now)&Q(available_until__gte=now)
        overnight=Q(available_from__gt=F("available_until"))&(Q(available_from__lte=now)|Q(available_until__gte=now))
        scheduled=(Q(available_from__isnull=True,available_until__isnull=True)|Q(available_from__isnull=True,available_until__gte=now)|Q(available_until__isnull=True,available_from__lte=now)|same_day|overnight)
        queryset=queryset.filter(scheduled)
        if self.request.query_params.get("vegetarian")=="true":queryset=queryset.filter(is_vegetarian=True)
        for key in ("min_price", "max_price"):
            value=self.request.query_params.get(key)
            if value:
                try:
                    number=Decimal(value)
                    if not number.is_finite() or number<0:raise InvalidOperation()
                    if key=="min_price":queryset=queryset.filter(Q(discount_price__gte=number)|Q(discount_price__isnull=True,price__gte=number))
                    else:queryset=queryset.filter(Q(discount_price__lte=number)|Q(discount_price__isnull=True,price__lte=number))
                except (InvalidOperation,ValueError): raise ValidationError({key:"Enter a non-negative price."})
        return queryset

    def menu_payload(self, restaurant):
        return [{"id": item.id, "name": item.name, "description": item.description, "price": str(item.price), "discount_price": str(item.discount_price) if item.discount_price is not None else None, "effective_price": str(item.effective_price), "image_url": item.image_url, "is_vegetarian": item.is_vegetarian, "dietary_tags":item.dietary_tags,"stock_quantity":item.stock_quantity,"category": item.category.name, "option_groups": [{"id": group.id, "name": group.name, "required": group.required, "min_select": group.min_select, "max_select": group.max_select, "options": [{"id": option.id, "name": option.name, "price_delta": str(option.price_delta)} for option in group.options.all() if option.is_available]} for group in item.option_groups.all()]} for item in self.get_menu_queryset(restaurant)]

    @action(detail=True, methods=["get"], url_path="menu")
    def menu(self, request, slug=None):
        restaurant = self.get_object()
        return Response(self.menu_payload(restaurant))
