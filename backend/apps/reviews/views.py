from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from urllib.parse import urlparse
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.cart.permissions import IsCustomer, IsPlatformAdmin
from apps.orders.models import Order
from .models import Review, ReviewReport
from .serializers import ReviewSerializer

class ReviewListCreateView(APIView):
    def get_permissions(self): return [IsCustomer()] if self.request.method=="POST" else [AllowAny()]
    def get(self,request):
        qs = Review.objects.filter(
            is_published=True, restaurant__is_published=True, restaurant__is_suspended=False,
        ).select_related("customer", "restaurant", "menu_item").order_by("-created_at")
        restaurant=request.query_params.get("restaurant");item=request.query_params.get("item");rating=request.query_params.get("rating");sort=request.query_params.get("sort","recent")
        if restaurant:qs=qs.filter(restaurant_id=restaurant)
        if item:qs=qs.filter(menu_item_id=item)
        if rating:
            try: qs=qs.filter(rating=int(rating))
            except ValueError: raise ValidationError({"rating":"Rating must be between 1 and 5."})
        if sort=="highest":qs=qs.order_by("-rating","-created_at")
        elif sort=="lowest":qs=qs.order_by("rating","-created_at")
        try:page=max(1,int(request.query_params.get("page",1)))
        except ValueError:raise ValidationError({"page":"Page must be a positive integer."})
        total=qs.count();rows=qs[(page-1)*20:page*20]
        dist={str(x["rating"]):x["count"] for x in qs.values("rating").annotate(count=Count("id"))}
        return Response({"count":total,"page":page,"page_size":20,"average":qs.aggregate(avg=Avg("rating"))["avg"],"distribution":dist,"results":ReviewSerializer(rows,many=True).data})
    def post(self,request):
        order=get_object_or_404(Order.objects.prefetch_related("lines__menu_item"),pk=request.data.get("order_id"),customer=request.user,status=Order.Status.DELIVERED)
        try: rating=int(request.data.get("rating"))
        except (TypeError,ValueError): raise ValidationError({"rating":"Choose a rating from 1 to 5."})
        body=str(request.data.get("body",""));image=str(request.data.get("image_url",""))
        if rating<1 or rating>5 or len(body)>1200: raise ValidationError({"review":"Rating must be 1–5 and comment at most 1200 characters."})
        if image and (urlparse(image).scheme!="https" or urlparse(image).hostname!="res.cloudinary.com"):raise ValidationError({"image_url":"Review images must use the configured Cloudinary host."})
        menu_item=None
        if request.data.get("menu_item_id"):
            menu_item=next((line.menu_item for line in order.lines.all() if line.menu_item_id and str(line.menu_item_id)==str(request.data["menu_item_id"])),None)
            if not menu_item:raise ValidationError({"menu_item":"Review only an item in this delivered order."})
        try:
            with transaction.atomic(): review=Review.objects.create(order=order,customer=request.user,restaurant=order.restaurant,menu_item=menu_item,rating=rating,body=body,image_url=image)
        except IntegrityError: raise ValidationError({"order":"A review already exists for this order."})
        average=Review.objects.filter(restaurant=order.restaurant,is_published=True).aggregate(avg=Avg("rating"))["avg"]
        if average is not None:order.restaurant.rating=round(average,1);order.restaurant.save(update_fields=["rating","updated_at"])
        return Response(ReviewSerializer(review).data,status=201)

class ReviewOwnerReplyView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self,request,pk):
        review=get_object_or_404(Review.objects.select_related("restaurant"),pk=pk,is_published=True)
        if request.user.role not in {"restaurant_owner","owner","admin"} or (request.user.role!="admin" and review.restaurant.owner_id!=request.user.id):return Response({"detail":"Not permitted."},status=403)
        body=str(request.data.get("body","")).strip()
        if not body or len(body)>1200:raise ValidationError({"body":"Reply must be between 1 and 1200 characters."})
        review.owner_reply=body;review.replied_at=timezone.now();review.save(update_fields=["owner_reply","replied_at"])
        return Response(ReviewSerializer(review).data)

class ReviewReportView(APIView):
    permission_classes=[IsCustomer]
    def post(self,request,pk):
        review=get_object_or_404(Review,pk=pk,is_published=True);reason=str(request.data.get("reason","")).strip()
        if not reason or len(reason)>240:raise ValidationError({"reason":"Provide a reason up to 240 characters."})
        ReviewReport.objects.get_or_create(review=review,reporter=request.user,defaults={"reason":reason})
        review.is_reported=True;review.save(update_fields=["is_reported"])
        return Response(status=201)

class ReviewModerationView(APIView):
    permission_classes=[IsPlatformAdmin]
    def get(self,request):
        qs=Review.objects.filter(is_reported=True).select_related("customer","restaurant").prefetch_related("reports").order_by("created_at")
        return Response([{"id":r.id,"restaurant":r.restaurant.name,"customer":r.customer.username,"rating":r.rating,"body":r.body,"reports":[x.reason for x in r.reports.all()]} for r in qs[:100]])
    def patch(self,request,pk):
        review=get_object_or_404(Review.objects.select_related("restaurant"),pk=pk)
        if not isinstance(request.data.get("is_published"),bool):raise ValidationError({"is_published":"Use true or false."})
        review.is_published=request.data["is_published"];review.save(update_fields=["is_published"])
        average=Review.objects.filter(restaurant=review.restaurant,is_published=True).aggregate(avg=Avg("rating"))["avg"]
        review.restaurant.rating=round(average,1) if average is not None else 0.0
        review.restaurant.save(update_fields=["rating","updated_at"])
        return Response({"id":review.id,"is_published":review.is_published})
