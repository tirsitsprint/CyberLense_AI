from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAnalystOrAdmin(BasePermission):
    """Allow safe reads for authenticated users; writes for analyst/admin only."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(getattr(user, "can_write", False))


class IsAdminRoleOrReadOnly(BasePermission):
    """Allow reads for authenticated users; mutations for admin role only."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(getattr(user, "is_admin_role", False))
