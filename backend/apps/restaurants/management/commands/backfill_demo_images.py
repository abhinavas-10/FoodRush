from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from apps.menu.models import MenuItem
from apps.restaurants.models import Restaurant
from apps.restaurants.management.demo_catalog import CATALOG, DISH_PHOTOS
from apps.restaurants.management.demo_images import (
    DISH_ASSETS, RESTAURANT_ASSETS, asset_url, validate_asset, may_replace,
)
from .seed_demo import photo_url, MENU_ART, MARKER_TABLE

class Command(BaseCommand):
    help = 'Backfill only known demo image references; default is a dry run.'

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--confirm-disposable', action='store_true')

    def handle(self, *args, **options):
        expected = settings.BASE_DIR.resolve() / 'foodrush-demo.sqlite3'
        if not settings.DEBUG or connection.vendor != 'sqlite' or Path(str(connection.settings_dict['NAME'])).resolve() != expected:
            raise CommandError('Select config.demo_settings and the isolated foodrush-demo.sqlite3 database.')
        if MARKER_TABLE not in connection.introspection.table_names():
            raise CommandError('Existing disposable demo marker is required. No data was changed.')
        with connection.cursor() as cursor:
            cursor.execute(f'SELECT purpose FROM {MARKER_TABLE} WHERE id = 1')
            if cursor.fetchone() != ('disposable FoodRush demo',):
                raise CommandError('Invalid disposable database marker.')
        changes = []
        for name, slug, cuisine, area, minutes, photo, chapters in CATALOG:
            restaurant = Restaurant.objects.filter(slug=slug, address__startswith='[DEMO]').first()
            if not restaurant:
                continue
            candidates = [(restaurant, RESTAURANT_ASSETS.get(slug), photo_url(photo, 1000))]
            for chapter_index, (chapter, rows) in enumerate(chapters):
                for row in rows.strip().splitlines():
                    dish = row.split('|')[0]
                    original = photo_url(DISH_PHOTOS[dish], 720) if dish in DISH_PHOTOS else f'/images/demo/{MENU_ART[chapter_index]}.svg'
                    for item in MenuItem.objects.filter(category__restaurant=restaurant, category__name=chapter, name=dish):
                        candidates.append((item, DISH_ASSETS.get(dish), original))
            for record, asset, original in candidates:
                if asset and may_replace(record.image_url, original):
                    validate_asset(settings.BASE_DIR, asset)
                    changes.append((record, record.image_url, asset_url(asset)))
        self.stdout.write(f'Planned image updates: {len(changes)}')
        for record, old, new in changes:
            self.stdout.write(f'{record._meta.label} #{record.pk} {record.name}: {old} -> {new}')
        if options['dry_run'] or not options['confirm_disposable']:
            self.stdout.write('Dry run: no records changed.')
            return
        with transaction.atomic():
            updated = sum(type(record).objects.filter(pk=record.pk, image_url=old).update(image_url=new) for record, old, new in changes)
        self.stdout.write(f'Updated {updated} image references; all other fields preserved.')
