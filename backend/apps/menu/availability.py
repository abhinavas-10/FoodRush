from django.utils import timezone

def item_is_scheduled_now(item, now=None):
    now=(now or timezone.localtime()).time()
    start=item.available_from;end=item.available_until
    if start is None and end is None:return True
    if start is None:return now<=end
    if end is None:return now>=start
    if start<=end:return start<=now<=end
    return now>=start or now<=end
