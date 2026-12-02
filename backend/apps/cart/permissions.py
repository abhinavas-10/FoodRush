from rest_framework.permissions import BasePermission
class IsCustomer(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == "customer")

class HasRole(BasePermission):
    roles = set()
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role in self.roles)

class IsRestaurantOwner(HasRole):
    roles = {"restaurant_owner", "owner", "admin"}

class IsDeliveryPartner(HasRole):
    roles = {"delivery_partner", "partner", "admin"}

class IsPlatformAdmin(HasRole):
    roles = {"admin"}
