"""Original generated editorial assets; illustrative food, not venue photographs.

Generated with the built-in image tool on 2026-12-01. Warm overhead light,
ivory ceramic, cream linen; 720px JPEG and 240px preview. No reference artwork.
Only exact dish matches are included; unsupported dishes retain labeled art.
"""
from pathlib import Path
import json

DISH_ASSETS = {
    'Paneer tikka': 'paneer-tikka', 'Chicken tikka': 'chicken-tikka',
    'Tandoori mushroom': 'tandoori-mushroom', 'Aloo chaat': 'aloo-chaat',
    'Butter chicken': 'butter-chicken', 'Palak paneer': 'palak-paneer',
    'Chana masala': 'chana-masala', 'Dal tadka': 'dal-tadka',
    'Chicken dumplings': 'dumplings', 'Hakka noodles': 'noodles',
    'Chocolate panna cotta': 'dessert', 'Classic smash burger': 'burger',
    'Margherita pizza': 'pizza', 'Masala dosa': 'dosa',
}
RESTAURANT_ASSETS = {
    'mango-tree-kitchen': 'butter-chicken', 'lantern-wok': 'dumplings',
    'little-napoli': 'pizza', 'bun-and-beyond': 'burger',
    'sora-sushi-bar': 'sushi', 'the-dosa-room': 'dosa',
    'ember-and-tandoor': 'paneer-tikka',
}

generated_manifest = Path(__file__).with_name('generated_dish_assets.json')
if generated_manifest.exists():
    DISH_ASSETS.update(json.loads(generated_manifest.read_text(encoding='utf-8')))
for restaurant, dish in {
    'sora-sushi-bar': 'Salmon maki',
    'pepper-coast-kitchen': 'Kerala fish curry',
    'greenhouse-salads': 'Avocado crunch salad',
    'mesa-lime': 'Black bean tacos',
}.items():
    if dish in DISH_ASSETS:
        RESTAURANT_ASSETS[restaurant] = DISH_ASSETS[dish]

def asset_url(asset):
    return f'/images/{asset if "/" in asset else "editorial/" + asset}.jpg'

def validate_asset(base_dir, asset):
    from PIL import Image
    root = Path(base_dir).parent / 'frontend' / 'public'
    for suffix in ('', '-preview'):
        target = root / asset_url(asset).lstrip('/').replace('.jpg', f'{suffix}.jpg')
        with Image.open(target) as image:
            image.verify()

def may_replace(current, original):
    # Exact legacy seed URLs only. A custom URL is never guessed to be broken.
    return not current or current == original
