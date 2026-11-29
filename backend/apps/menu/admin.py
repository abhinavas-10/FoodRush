from django.contrib import admin
from .models import MenuCategory, MenuItem
admin.site.register([MenuCategory, MenuItem])
