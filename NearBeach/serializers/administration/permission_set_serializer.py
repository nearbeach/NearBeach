"""Serializers for administering permission sets"""
from typing import Any, Dict

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.models.permission.permission_set import PermissionSet

PERMISSION_SET_FIELDS = [
    "id",
    "name",
    # Administration
    "administration_assign_user_to_group",
    "administration_create_group",
    "administration_create_permission_set",
    "administration_create_user",
    # Levels
    "customer",
    "kanban_board",
    "organisation",
    "project",
    "request_for_change",
    "requirement",
    "schedule_object",
    "sprint",
    "task",
    "tag",
    # Additive
    "document",
    "kanban_note",
    "project_note",
    "task_note",
    "requirement_note",
    "requirement_item_note",
    "organisation_note",
]


LEVEL_FIELDS = [
    "administration_assign_user_to_group",
    "administration_create_group",
    "administration_create_permission_set",
    "administration_create_user",
    "customer",
    "kanban_board",
    "organisation",
    "project",
    "request_for_change",
    "requirement",
    "schedule_object",
    "sprint",
    "task",
    "tag",
]
# 0 no permission, 1 has permission
BOOLEAN_FIELDS = [
    "document",
    "kanban_note",
    "project_note",
    "task_note",
    "requirement_note",
    "requirement_item_note",
    "organisation_note",
]


class PermissionSetSerializer(serializers.ModelSerializer):
    """A permission set and every level it holds"""
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(required=True, max_length=255)

    def get_fields(self) -> Dict[str, Any]:
        """Plain 0-4 / 0-1 integers (like the permissions in the initial data) rather than a choice list per field"""
        fields = super().get_fields()
        for name in LEVEL_FIELDS:
            fields[name] = serializers.IntegerField(min_value=0, max_value=4, required=False)
        for name in BOOLEAN_FIELDS:
            fields[name] = serializers.IntegerField(min_value=0, max_value=1, required=False)

        return fields

    def validate_name(self, value: str) -> str:
        """Names are how people pick a set, so two live sets can not share one"""
        value = value.strip()
        duplicates = PermissionSet.objects.filter(is_deleted=False, name__iexact=value)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)

        if value == "":
            raise serializers.ValidationError(_("This field may not be blank."))
        if duplicates.exists():
            raise serializers.ValidationError(_("A permission set with this name already exists."))

        return value

    class Meta:
        model = PermissionSet
        fields = PERMISSION_SET_FIELDS
