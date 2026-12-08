from rest_framework import permissions


class IsAdmin(permissions.BasePermission):
    """Allow access only to users whose role is 'admin'."""
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'admin'
        )


class IsAdminOrReadOnly(permissions.BasePermission):
    """Anyone can read (GET/HEAD/OPTIONS). Only admins can write."""
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == 'admin'
        )