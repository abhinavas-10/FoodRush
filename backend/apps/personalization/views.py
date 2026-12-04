from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsCustomer
from apps.menu.models import MenuItem
from apps.restaurants.models import Restaurant
from .models import CustomerPreference, FavoriteMenuItem, FavoriteRestaurant, SavedDeliveryAddress, ViewedMenuItem
from .services import recommend_items, similar_items, visible_items

class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerPreference
        fields = ["favorite_cuisines", "vegetarian", "preferred_min_price", "preferred_max_price"]
    def validate_favorite_cuisines(self, value):
        if not isinstance(value, list) or len(value) > 20 or any(not isinstance(x, str) or len(x) > 50 for x in value): raise serializers.ValidationError("Provide up to 20 cuisine names.")
        return value
    def validate(self, attrs):
        low=attrs.get("preferred_min_price", getattr(self.instance,"preferred_min_price",None)); high=attrs.get("preferred_max_price", getattr(self.instance,"preferred_max_price",None))
        if low is not None and high is not None and low>high: raise serializers.ValidationError("Minimum price must not exceed maximum price.")
        return attrs

class PreferencesView(APIView):
    permission_classes=[IsCustomer]
    def get(self,request):
        obj,_=CustomerPreference.objects.get_or_create(user=request.user)
        return Response(PreferenceSerializer(obj).data)
    def patch(self,request):
        obj,_=CustomerPreference.objects.get_or_create(user=request.user)
        serializer=PreferenceSerializer(obj,data=request.data,partial=True);serializer.is_valid(raise_exception=True);serializer.save();return Response(serializer.data)
    def delete(self,request):
        CustomerPreference.objects.filter(user=request.user).delete();ViewedMenuItem.objects.filter(user=request.user).delete();return Response(status=204)

class FavoritesView(APIView):
    permission_classes=[IsCustomer]
    def get(self,request):
        restaurants = FavoriteRestaurant.objects.filter(user=request.user, restaurant__is_published=True, restaurant__is_suspended=False)
        items = FavoriteMenuItem.objects.filter(user=request.user, item__in=visible_items())
        return Response({
            "restaurants": list(restaurants.values("restaurant_id", "restaurant__name", "restaurant__slug", "restaurant__image_url")),
            "items": list(items.values("item_id", "item__name", "item__image_url")),
        })
    def post(self,request):
        kind=request.data.get("kind"); ident=request.data.get("id")
        if kind=="restaurant":
            obj=get_object_or_404(Restaurant,pk=ident,is_published=True,is_suspended=False);FavoriteRestaurant.objects.get_or_create(user=request.user,restaurant=obj)
        elif kind=="item":
            obj=get_object_or_404(visible_items(),pk=ident);FavoriteMenuItem.objects.get_or_create(user=request.user,item=obj)
        else: return Response({"detail":"kind must be restaurant or item"},status=400)
        return Response(status=201)
    def delete(self,request):
        kind=request.query_params.get("kind");ident=request.query_params.get("id")
        model=FavoriteRestaurant if kind=="restaurant" else FavoriteMenuItem if kind=="item" else None
        if model is None:return Response({"detail":"kind must be restaurant or item"},status=400)
        model.objects.filter(user=request.user,**({"restaurant_id":ident} if kind=="restaurant" else {"item_id":ident})).delete();return Response(status=204)

class ViewedItemView(APIView):
    permission_classes=[IsCustomer]
    def post(self,request):
        ids=request.data.get("item_ids",[request.data.get("item_id")])
        if not isinstance(ids,list) or not ids or len(ids)>50:raise ValidationError({"item_ids":"Provide 1 to 50 item IDs."})
        available=list(visible_items().filter(pk__in=ids))
        if len({str(x) for x in ids})!=len(available):raise ValidationError({"item_ids":"One or more menu items are unavailable."})
        for item in available:ViewedMenuItem.objects.update_or_create(user=request.user,item=item)
        old=ViewedMenuItem.objects.filter(user=request.user).order_by("-viewed_at").values_list("pk",flat=True)[50:]
        ViewedMenuItem.objects.filter(pk__in=list(old)).delete()
        return Response(status=204)
    def delete(self,request):
        ViewedMenuItem.objects.filter(user=request.user).delete();return Response(status=204)

class SavedAddressView(APIView):
    permission_classes=[IsCustomer]
    def get(self,request):
        rows=SavedDeliveryAddress.objects.filter(user=request.user)
        return Response([{"id":x.id,"label":x.label,"address":x.address,"latitude":str(x.latitude) if x.latitude is not None else None,"longitude":str(x.longitude) if x.longitude is not None else None,"is_default":x.is_default} for x in rows])
    def post(self,request):
        from decimal import Decimal
        label=str(request.data.get("label","")).strip();address=str(request.data.get("address"," ")).strip()
        if not label or len(label)>40 or len(address)<8 or len(address)>500:raise ValidationError({"address":"Provide a label and an address between 8 and 500 characters."})
        try:
            lat=Decimal(str(request.data["latitude"])) if request.data.get("latitude") not in (None,"") else None
            lng=Decimal(str(request.data["longitude"])) if request.data.get("longitude") not in (None,"") else None
            if (lat is None)!=(lng is None) or lat is not None and (lat < -90 or lat > 90 or lng < -180 or lng > 180):raise ValueError()
        except Exception:raise ValidationError({"location":"Coordinates must be a valid latitude and longitude pair."})
        from django.db import transaction
        with transaction.atomic():
            make_default=bool(request.data.get("is_default")) or not SavedDeliveryAddress.objects.filter(user=request.user).exists()
            if make_default:SavedDeliveryAddress.objects.filter(user=request.user).update(is_default=False)
            obj,_=SavedDeliveryAddress.objects.update_or_create(user=request.user,label=label,defaults={"address":address,"latitude":lat,"longitude":lng,"is_default":make_default})
        return Response({"id":obj.id,"label":obj.label,"address":obj.address,"latitude":str(obj.latitude) if obj.latitude is not None else None,"longitude":str(obj.longitude) if obj.longitude is not None else None,"is_default":obj.is_default},status=201)
    def delete(self,request):
        SavedDeliveryAddress.objects.filter(user=request.user,pk=request.query_params.get("id")).delete();return Response(status=204)

class RecommendationsView(APIView):
    permission_classes=[]
    def get(self,request):
        user=request.user if request.user.is_authenticated and request.user.role=="customer" else None
        from django.db.models import Count, Sum
        from apps.orders.models import Order, OrderLine
        from django.db.models import Q
        from apps.menu.availability import item_is_scheduled_now
        try:limit=max(1,min(int(request.query_params.get("limit",8)),30))
        except ValueError:raise ValidationError({"limit":"Use a number from 1 to 30."})
        def payload(rows):return [{"id":x.id,"name":x.name,"description":x.description,"image_url":x.image_url,"price":str(x.effective_price),"is_vegetarian":x.is_vegetarian,"dietary_tags":x.dietary_tags,"restaurant":x.category.restaurant.name,"restaurant_slug":x.category.restaurant.slug,"cuisine":x.category.restaurant.cuisine} for x in rows]
        personalized=payload(recommend_items(user=user,limit=limit))
        popular_ids=list(OrderLine.objects.filter(order__status=Order.Status.DELIVERED,menu_item__isnull=False).values("menu_item_id").annotate(units=Sum("quantity")).order_by("-units").values_list("menu_item_id",flat=True)[:limit])
        available=visible_items().filter(category__restaurant__is_open=True).select_related("category__restaurant")
        trending_rows={x.id:x for x in available.filter(id__in=popular_ids)}
        trending=payload([trending_rows[x] for x in popular_ids if x in trending_rows and item_is_scheduled_now(trending_rows[x])])
        budget=payload([x for x in available.filter(Q(discount_price__lte=200)|Q(discount_price__isnull=True,price__lte=200)).order_by("price")[:limit*3] if item_is_scheduled_now(x)][:limit])
        if user:
            purchased=list(OrderLine.objects.filter(order__customer=user,order__status=Order.Status.DELIVERED,menu_item__in=available).select_related("menu_item__category__restaurant").order_by("-order__created_at")[:5])
            previous=payload([line.menu_item for line in purchased if line.menu_item and line.menu_item.is_available])
            related=payload(similar_items(purchased[0].menu_item,limit) if purchased and purchased[0].menu_item else [])
        else:previous=[];related=[]
        restaurant_ids=list(Order.objects.filter(status=Order.Status.DELIVERED,restaurant__is_open=True).values("restaurant_id").annotate(n=Count("id")).order_by("-n").values_list("restaurant_id",flat=True)[:limit])
        places={x["id"]:x for x in Restaurant.objects.filter(id__in=restaurant_ids,is_published=True,is_suspended=False).values("id","name","slug","cuisine","rating","image_url")}
        popular_restaurants=[places[x] for x in restaurant_ids if x in places]
        result={"recommended_for_you":personalized,"based_on_previous_orders":previous,"trending_near_you":trending,"similar_dishes":related,"popular_restaurants":popular_restaurants,"budget_friendly":budget}
        section=request.query_params.get("section")
        return Response(result.get(section,[]) if section else result)

class SimilarItemsView(APIView):
    permission_classes=[]
    def get(self,request,item_id):
        item=get_object_or_404(visible_items(),pk=item_id)
        return Response([{"id":x.id,"name":x.name,"price":str(x.effective_price),"image_url":x.image_url,"restaurant":x.category.restaurant.name,"restaurant_slug":x.category.restaurant.slug} for x in similar_items(item)])
