from django.contrib import admin
from .models import Cart, CartLine
admin.site.register([Cart, CartLine])
