"""Serializers for administering groups"""
from typing import Optional

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.models.permission.group import Group


class GroupAdminSerializer(serializers.ModelSerializer):
    """A group and where it sits in the group tree"""
    id = serializers.IntegerField(read_only=True)
    name = serializers.CharField(required=True, max_length=50)
    parent_group = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
    )
    parent_group_name = serializers.SerializerMethodField()

    @staticmethod
    def get_parent_group_name(obj: Group) -> Optional[str]:
        parent = obj.parent_group
        return parent.name if parent is not None else None

    def validate_name(self, value: str) -> str:
        value = value.strip()
        duplicates = Group.objects.filter(is_deleted=False, name__iexact=value)
        if self.instance is not None:
            duplicates = duplicates.exclude(pk=self.instance.pk)

        if value == "":
            raise serializers.ValidationError(_("This field may not be blank."))
        if duplicates.exists():
            raise serializers.ValidationError(_("A group with this name already exists."))

        return value

    def validate_parent_group(self, value: Optional[Group]) -> Optional[Group]:
        """A group can not sit under itself or under one of its own descendants"""
        if value is None or self.instance is None:
            return value

        seen = set()
        parent: Optional[Group] = value
        while parent is not None and parent.pk not in seen:
            if parent.pk == self.instance.pk:
                raise serializers.ValidationError(_("A group can not be its own parent."))
            seen.add(parent.pk)
            parent = parent.parent_group

        return value

    class Meta:
        model = Group
        fields = ["id", "name", "parent_group", "parent_group_name"]
