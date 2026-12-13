from rest_framework.permissions import BasePermission


class HasRole(BasePermission):
    roles: tuple = ()

    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and (u.role in self.roles or u.role == "admin"))


class IsManager(HasRole):
    roles = ("manager",)


class IsCourier(HasRole):
    roles = ("courier",)
