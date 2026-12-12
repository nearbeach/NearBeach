"""Shared rules for the administration areas (permission sets, groups, users)"""
from typing import Dict, Iterable, List, Mapping

from django.contrib.auth.models import User

from NearBeach.utils.permission_cache import get_destination_permission

# The built-in group and permission set created at setup. They stay as they are, so there is always a way back in
ADMINISTRATION_GROUP_ID = 1
ADMINISTRATION_PERMISSION_SET_ID = 1

ADMINISTRATION_FIELDS = (
    "administration_assign_user_to_group",
    "administration_create_group",
    "administration_create_permission_set",
    "administration_create_user",
)
MAXIMUM_LEVEL = 4


def get_administration_levels(user: User) -> Dict[str, int]:
    """The user's highest level for each administration field - a superuser holds the maximum of every one"""
    if user.is_superuser:
        return {field: MAXIMUM_LEVEL for field in ADMINISTRATION_FIELDS}

    return {field: get_destination_permission(user, field) or 0 for field in ADMINISTRATION_FIELDS}


def levels_above_user(user: User, wanted: Mapping[str, int]) -> List[str]:
    """
    Administration fields in `wanted` that are higher than the user holds themselves.

    Stops an administrator handing out (or giving themselves) more administration power than they have.
    """
    held = get_administration_levels(user)

    return [field for field, level in wanted.items() if field in held and level > held[field]]


def has_administration_level(user: User, fields: Iterable[str], minimum_level: int) -> bool:
    """True for a superuser, or a user holding `minimum_level` or more in any of the fields"""
    if user.is_superuser:
        return True

    return any((get_destination_permission(user, field) or 0) >= minimum_level for field in fields)
