from functools import wraps

from flask_jwt_extended import get_jwt, get_jwt_identity, jwt_required

from ..extensions import db
from ..models import User
from .errors import AuthenticationError, ForbiddenError


def get_current_user() -> User:
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None or not user.is_active:
        raise AuthenticationError("This account is no longer active.", code="account_inactive")
    return user


def role_required(*allowed_roles: str):
    """Allow only JWTs whose 'role' claim is in allowed_roles. Must be used after JWT validation."""

    def decorator(view):
        @wraps(view)
        @jwt_required()
        def wrapper(*args, **kwargs):
            if get_jwt().get("role") not in allowed_roles:
                raise ForbiddenError("You do not have permission to perform this action.")
            return view(*args, **kwargs)

        return wrapper

    return decorator
