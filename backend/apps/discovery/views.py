import re
from datetime import timedelta
from django.db import connection
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from apps.menu.models import MenuItem
from apps.restaurants.models import Restaurant
from apps.menu.availability import item_is_scheduled_now
from .models import SearchActivity

PRICE_RE=re.compile(r"(?:under|below|less than|under rs\.?|under ₹)\s*(\d+)",re.I)
VEG_TERMS=("vegetarian","veg","vegan")
PROTEIN_TERMS=("high protein","protein rich")

def normalize_query(raw): return " ".join((raw or "").strip().lower().split())[:180]

class SearchView(APIView):
    permission_classes=[AllowAny]
    throttle_scope="search"
    def get(self,request):
        raw=request.query_params.get("q","")
        query=normalize_query(raw)
        if not query:return Response({"restaurants":[],"items":[],"query":""})
        user=request.user if request.user.is_authenticated else None
        SearchActivity.objects.create(query=raw[:180],normalized_query=query,user=user)
        items=MenuItem.objects.filter(is_available=True,category__is_active=True,category__restaurant__is_published=True,category__restaurant__is_suspended=False).select_related("category__restaurant")
        restaurants=Restaurant.objects.filter(is_published=True,is_suspended=False)
        price=PRICE_RE.search(query)
        if price:
            items=items.filter(Q(discount_price__lte=price.group(1))|Q(discount_price__isnull=True,price__lte=price.group(1)))
            query=(query[:price.start()] + query[price.end():]).strip()
        vegan_requested="vegan" in query
        protein_requested=any(term in query for term in PROTEIN_TERMS)
        diet_match = re.search(r"\b(non[\s-]?veg(?:etarian)?|vegetarian|vegan|veg)\b", query)
        if diet_match:
            items = items.filter(is_vegetarian=not diet_match.group().startswith("non"))
            query = (query[:diet_match.start()] + " " + query[diet_match.end():]).strip()
        cuisine=next((c for c in restaurants.values_list("cuisine",flat=True).distinct() if c.lower() in query),None)
        if cuisine:
            items=items.filter(category__restaurant__cuisine__iexact=cuisine);restaurants=restaurants.filter(cuisine__iexact=cuisine)
        if "open" in query or "available" in query:
            restaurants=restaurants.filter(is_open=True);items=items.filter(category__restaurant__is_open=True)
        tokens=[t for t in re.findall(r"[\w]+",query) if t not in {"under","below","less","than","with","good","rating","restaurants","restaurant","food","meal","meals","budget","friendly","dinner","near","me","veg","vegetarian","vegan","high","protein"}]
        if tokens:
            predicate=Q()
            for token in tokens: predicate |= Q(name__icontains=token)|Q(description__icontains=token)|Q(category__name__icontains=token)|Q(category__restaurant__cuisine__icontains=token)
            item_rows=[]
            if connection.vendor=="postgresql":
                from django.contrib.postgres.search import SearchQuery, SearchRank, SearchVector
                search_query=SearchQuery(query,search_type="websearch")
                vector=SearchVector("name",weight="A")+SearchVector("category__name",weight="B")+SearchVector("category__restaurant__cuisine",weight="B")+SearchVector("description",weight="C")
                item_rows=list(items.annotate(_rank=SearchRank(vector,search_query)).filter(_rank__gt=0).order_by("-_rank")[:80])
            if not item_rows:item_rows=list(items.filter(predicate)[:80])
            rest_rows=list(restaurants.filter(Q(name__icontains=query)|Q(cuisine__icontains=query)|Q(description__icontains=query))[:50])
            try:
                from rapidfuzz import fuzz
                def score(row):
                    hay=f"{row.name} {row.description} {row.category.name} {row.category.restaurant.cuisine}".lower() if isinstance(row,MenuItem) else f"{row.name} {row.cuisine} {row.description}".lower()
                    return max(fuzz.partial_ratio(query,hay),*(fuzz.ratio(token,word) for token in tokens for word in hay.split()),0)
                if not item_rows:
                    candidates=list(items[:400]);item_rows=[row for row in candidates if score(row)>=65]
                if not rest_rows:
                    candidates=list(restaurants[:250]);rest_rows=[row for row in candidates if score(row)>=65]
                item_rows=sorted(item_rows,key=score,reverse=True)
                rest_rows=sorted(rest_rows,key=score,reverse=True)
            except ImportError:
                item_rows=sorted(item_rows,key=lambda row: sum(token in (row.name+" "+row.description).lower() for token in tokens),reverse=True)
        else:item_rows=list(items[:80]);rest_rows=list(restaurants[:30])
        if vegan_requested:item_rows=[x for x in item_rows if any(str(tag).lower() in {"vegan","plant-based"} for tag in x.dietary_tags or [])]
        if protein_requested:item_rows=[x for x in item_rows if any(str(tag).lower() in {"high-protein","protein-rich"} for tag in x.dietary_tags or [])]
        item_rows=[x for x in item_rows if item_is_scheduled_now(x) and x.category.restaurant.is_open]
        response_items=[{"id":x.id,"name":x.name,"description":x.description,"effective_price":str(x.effective_price),"is_vegetarian":x.is_vegetarian,"dietary_tags":x.dietary_tags,"image_url":x.image_url,"restaurant":x.category.restaurant.name,"restaurant_slug":x.category.restaurant.slug,"cuisine":x.category.restaurant.cuisine} for x in item_rows[:30]]
        response_rest=[{"id":x.id,"name":x.name,"slug":x.slug,"cuisine":x.cuisine,"rating":str(x.rating),"delivery_minutes":x.delivery_minutes,"image_url":x.image_url} for x in rest_rows[:20]]
        return Response({"query":raw,"items":response_items,"restaurants":response_rest})

class SearchSuggestionsView(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        prefix=normalize_query(request.query_params.get("q",""))
        rows=SearchActivity.objects.filter(normalized_query__startswith=prefix,created_at__gte=timezone.now()-timedelta(days=30)).values("normalized_query").annotate(count=Count("id")).order_by("-count")[:8]
        return Response([row["normalized_query"] for row in rows])

class RecentSearchesView(APIView):
    permission_classes=[IsAuthenticated]
    def get(self,request):
        if request.user.role!="customer":return Response({"detail":"Customer access required."},status=403)
        return Response(list(SearchActivity.objects.filter(user=request.user).order_by("-created_at").values("normalized_query","created_at")[:10]))
    def delete(self,request):
        if request.user.role!="customer":return Response({"detail":"Customer access required."},status=403)
        SearchActivity.objects.filter(user=request.user).delete();return Response(status=204)

class TrendingSearchesView(APIView):
    permission_classes=[AllowAny]
    def get(self,request):
        rows=SearchActivity.objects.filter(created_at__gte=timezone.now()-timedelta(days=7)).values("normalized_query").annotate(count=Count("id")).order_by("-count")[:10]
        return Response([{"query":row["normalized_query"],"searches":row["count"]} for row in rows])
