from collections import Counter
from django.db.models import Count, Q, Sum
from apps.menu.models import MenuItem
from apps.orders.models import Order, OrderLine
from apps.restaurants.models import Restaurant
from .models import ViewedMenuItem
from apps.menu.availability import item_is_scheduled_now

def recommend_items(user=None, limit=12, restaurant_id=None):
    items = list(MenuItem.objects.filter(is_available=True, category__is_active=True,
        category__restaurant__is_published=True, category__restaurant__is_suspended=False,
        category__restaurant__is_open=True).select_related("category__restaurant").order_by("id")[:500])
    items=[item for item in items if item_is_scheduled_now(item)]
    if restaurant_id:
        items = [i for i in items if i.category.restaurant_id == restaurant_id]
    if not items:
        return []
    purchased = set()
    viewed = set()
    cuisine_counts = Counter()
    item_counts = Counter()
    if user and user.is_authenticated:
        lines = OrderLine.objects.filter(order__customer=user, order__status=Order.Status.DELIVERED).select_related("menu_item__category__restaurant")
        for line in lines:
            if line.menu_item_id:
                item_counts[line.menu_item_id] += line.quantity
                purchased.add(line.menu_item_id)
                cuisine_counts[line.menu_item.category.restaurant.cuisine.lower()] += line.quantity
        viewed=set(ViewedMenuItem.objects.filter(user=user).values_list("item_id",flat=True))
    # Popularity is observed quantity on delivered orders. When history is sparse,
    # all currently available items remain eligible as explicit cold-start results.
    popularity = dict(OrderLine.objects.filter(order__status=Order.Status.DELIVERED, menu_item__isnull=False)
        .values("menu_item_id").annotate(units=Sum("quantity")).values_list("menu_item_id", "units"))
    preferences = getattr(user, "food_preferences", None) if user and user.is_authenticated else None
    favorite_cuisines = {str(c).lower() for c in (preferences.favorite_cuisines if preferences else [])}
    vectors = None
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        corpus = [f"{item.name} {item.description} {item.category.name} {item.category.restaurant.cuisine} {'vegetarian' if item.is_vegetarian else 'non vegetarian'} {' '.join(item.dietary_tags or [])}" for item in items]
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(corpus)
        vectors = cosine_similarity(matrix)
    except (ImportError, ValueError):
        pass
    # Scoring is a transparent ranking heuristic, not a trained accuracy claim.
    preferred_ids = {item.id for item in items if item.category.restaurant.cuisine.lower() in favorite_cuisines or cuisine_counts[item.category.restaurant.cuisine.lower()] > 0}
    ranked = []
    max_pop = max(popularity.values(), default=1) or 1
    for idx, item in enumerate(items):
        if item.id in purchased:
            continue
        score = (float(popularity.get(item.id, 0)) / max_pop) * 0.35
        if item.id in preferred_ids: score += 0.35
        if preferences and preferences.vegetarian is not None and preferences.vegetarian == item.is_vegetarian: score += 0.15
        if preferences and ((preferences.preferred_max_price and item.effective_price <= preferences.preferred_max_price) or (preferences.preferred_min_price and item.effective_price >= preferences.preferred_min_price)): score += 0.1
        if vectors is not None and (purchased or viewed):
            engaged=purchased|viewed
            neighbor_scores = [vectors[idx][j] for j, candidate in enumerate(items) if candidate.id in engaged]
            score += (max(neighbor_scores, default=0) * 0.25)
        ranked.append((score, item))
    if not ranked: ranked = [(float(popularity.get(i.id, 0)), i) for i in items]
    ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
    return [item for _, item in ranked[:limit]]

def similar_items(item, limit=8):
    candidates = list(MenuItem.objects.filter(is_available=True, category__is_active=True,
        category__restaurant__is_published=True, category__restaurant__is_open=True).exclude(pk=item.pk)
        .select_related("category__restaurant")[:300])
    candidates=[candidate for candidate in candidates if item_is_scheduled_now(candidate)]
    if not candidates: return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        docs = [f"{item.name} {item.description} {item.category.restaurant.cuisine} {' '.join(item.dietary_tags or [])}"] + [f"{x.name} {x.description} {x.category.restaurant.cuisine} {' '.join(x.dietary_tags or [])}" for x in candidates]
        scores = cosine_similarity(TfidfVectorizer(stop_words="english").fit_transform(docs))[0][1:]
        candidates = [x for _, x in sorted(zip(scores, candidates), key=lambda pair: -pair[0])]
    except (ImportError, ValueError):
        candidates.sort(key=lambda x: (x.category.restaurant.cuisine != item.category.restaurant.cuisine, abs(x.effective_price-item.effective_price)))
    return candidates[:limit]
