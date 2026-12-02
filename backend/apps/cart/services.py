from decimal import Decimal
from rest_framework.exceptions import ValidationError
from apps.menu.models import MenuOption

def selected_options(item, option_ids):
    if not isinstance(option_ids, list) or any(not isinstance(value, int) for value in option_ids):
        raise ValidationError({"selected_options": "Provide a list of option IDs."})
    if len(set(option_ids)) != len(option_ids):
        raise ValidationError({"selected_options": "Duplicate options are not allowed."})
    options = list(MenuOption.objects.filter(group__item=item, is_available=True, id__in=option_ids).select_related("group"))
    if len(options) != len(option_ids):
        raise ValidationError({"selected_options": "One or more options are unavailable for this item."})
    by_group = {}
    for option in options:
        by_group.setdefault(option.group_id, []).append(option)
    for group in item.option_groups.all():
        count = len(by_group.get(group.id, []))
        minimum = max(group.min_select, 1 if group.required else 0)
        if count < minimum or count > group.max_select:
            raise ValidationError({"selected_options": f"Choose between {minimum} and {group.max_select} options for {group.name}."})
    return options

def line_price(line):
    options = selected_options(line.item, line.selected_option_ids)
    return line.item.effective_price + sum((option.price_delta for option in options), Decimal("0.00")), options
