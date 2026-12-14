from rest_framework.permissions import BasePermission
from accounts.models import User

MANAGEMENT_ROLES = [User.Role.ADMIN, User.Role.ANALYST]

def is_management_user(user):
    """Retorna True si el usuario es analista o administrador."""
    return bool(
        user
        and user.is_authenticated
        and getattr(user, "role", None) in MANAGEMENT_ROLES
    )


class IsAnalystOrAdminForUpdate(BasePermission):
    message = "No tiene permisos para realizar esta acción"

    def has_permission(self, request, view):
        if view.action in ["update", "partial_update"]:
            return is_management_user(request.user)
        return True

class IsAdminRole(BasePermission):
    """Gestión de usuarios: exclusiva del rol ``ADMIN``."""

    message = "Solo el administrador puede gestionar usuarios."

    def has_permission(self, request, _view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and getattr(user, "role", None) == User.Role.ADMIN
        )