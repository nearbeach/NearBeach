from functools import wraps

from django.db.models import Max
from rest_framework.exceptions import NotFound, PermissionDenied

from NearBeach.models.misc.misc import ObjectTemplateGroup, ScheduledObject
from NearBeach.models.user import UserGroup


def get_scheduled_object_level(user, scheduled_object_id=None):
    """Highest `schedule_object` level the user holds, or None.

    With an id, only groups attached to that scheduled object's template count. Without one, any group counts.
    """
    user_groups = UserGroup.objects.filter(
        is_deleted=False,
        permission_set__is_deleted=False,
        username=user,
    )
    if scheduled_object_id is not None:
        user_groups = user_groups.filter(
            group_id__in=ObjectTemplateGroup.objects.filter(
                is_deleted=False,
                object_template_id__in=ScheduledObject.objects.filter(
                    is_deleted=False,
                    pk=scheduled_object_id,
                ).values("object_template_id"),
            ).values("group_id")
        )

    return user_groups.aggregate(Max("permission_set__schedule_object"))["permission_set__schedule_object__max"]


def scheduled_object_permission(min_permission_level):
    """Permission check for the ScheduledObject viewset.

    Scheduled objects keep their group access on the template (`ObjectTemplateGroup`), not on `ObjectAssignment`,
    so the shared `@object_permission` cannot be used. With a `pk` this is an object check (404 if missing,
    403 if the user has no group on it, or too low a level); without one, it is a destination check.
    """
    def decorator(func):
        @wraps(func)
        def inner(self, request, *args, **kwargs):
            pk = kwargs.get("pk")
            if pk is not None and not ScheduledObject.objects.filter(is_deleted=False, pk=pk).exists():
                raise NotFound

            level = get_scheduled_object_level(request.user, pk)
            if level is None or level < min_permission_level:
                raise PermissionDenied

            return func(self, request, *args, **kwargs, user_level=level)
        return inner
    return decorator
