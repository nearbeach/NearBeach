from functools import wraps
from typing import Sequence, Union

from rest_framework.exceptions import PermissionDenied

from NearBeach.utils.administration import MAXIMUM_LEVEL, has_administration_level
from NearBeach.utils.permission_cache import get_destination_permission


def admin_permission(fields: Union[str, Sequence[str]], min_permission_level: int):
    """
    Decorator for the administration endpoints (permission sets, groups, users).

    These objects belong to no group, so the object and destination decorators do not apply. Access comes from the
    `administration_*` fields of the user's permission sets instead: a superuser always passes, anyone else needs
    `min_permission_level` or more in at least one of `fields`.

    The view method also receives `user_level` - the highest level the user holds in `fields` (4 for a superuser).
    """
    field_list = [fields] if isinstance(fields, str) else list(fields)

    def decorator(func):
        @wraps(func)
        def inner(request, *args, **kwargs):
            # Works on a viewset method (request is the viewset) or a plain request
            user = getattr(request, "user", None)
            user = request.request.user if user is None else user

            if not has_administration_level(user, field_list, min_permission_level):
                raise PermissionDenied

            if user.is_superuser:
                user_level = MAXIMUM_LEVEL
            else:
                user_level = max(get_destination_permission(user, field) or 0 for field in field_list)

            return func(request, *args, **kwargs, user_level=user_level)

        return inner

    return decorator
