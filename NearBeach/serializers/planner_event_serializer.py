"""Serializer for PlannerEvent - a block of time booked against one object"""

from typing import Any, Dict, Optional

from django.contrib.auth.models import User
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.models.calendar_sync import PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.utils.api.get_parent_object import get_parent_object
from NearBeach.utils.permission_cache import get_object_permission

# The fields that can hold the linked object - exactly one must be set
LINK_FIELDS = ("project", "task", "requirement", "requirement_item")


class PlannerEventSerializer(serializers.ModelSerializer[PlannerEvent]):
    """Planner event as sent to, and received from, the calendar"""

    invitees = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=User.objects.filter(is_active=True),
        required=False,
    )
    object_destination = serializers.SerializerMethodField()
    object_id = serializers.SerializerMethodField()
    object_title = serializers.SerializerMethodField()
    sync_status = serializers.SerializerMethodField()

    class Meta:
        model = PlannerEvent
        fields = [
            "id",
            "title",
            "notes",
            "start_date",
            "end_date",
            "all_day",
            "project",
            "task",
            "requirement",
            "requirement_item",
            "invitees",
            "send_invite",
            "object_destination",
            "object_id",
            "object_title",
            "sync_status",
        ]
        read_only_fields = ["id"]

    @staticmethod
    def _linked(instance: PlannerEvent) -> Optional[tuple[str, Any]]:
        for name in LINK_FIELDS:
            linked = getattr(instance, name)
            if linked is not None:
                return name, linked
        return None

    def get_object_destination(self, instance: PlannerEvent) -> Optional[str]:
        linked = self._linked(instance)
        return linked[0] if linked else None

    def get_object_id(self, instance: PlannerEvent) -> Optional[int]:
        linked = self._linked(instance)
        return int(linked[1].pk) if linked else None

    def get_object_title(self, instance: PlannerEvent) -> Optional[str]:
        linked = self._linked(instance)
        return str(linked[1].title) if linked else None

    @staticmethod
    def get_sync_status(instance: PlannerEvent) -> Optional[Dict[str, str]]:
        """Where the copy in the user's calendar is up to; null when sync is off or it was never queued"""
        syncs = getattr(instance, "live_syncs", None)
        if syncs is None:
            syncs = list(PlannerEventSync.objects.filter(event=instance, is_deleted=False))
        if not syncs:
            return None
        return {"target": str(syncs[0].target), "status": str(syncs[0].status)}

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        """End must follow start, exactly one linked object, and the user must be able to read that object"""
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start is not None and end is not None and end <= start:
            raise serializers.ValidationError({"end_date": _("The end must be after the start")})

        # On a partial update only the supplied link fields count, so merge with what is stored
        # Choosing a new link replaces the stored one, so the stored link only counts when none is supplied
        relink = any(attrs.get(name) is not None for name in LINK_FIELDS)
        merged = {
            name: attrs[name]
            if name in attrs
            else (None if relink else getattr(self.instance, name, None))
            for name in LINK_FIELDS
        }
        chosen = {name: value for name, value in merged.items() if value is not None}
        if len(chosen) != 1:
            raise serializers.ValidationError(
                {"project": _("Link the event to exactly one project, task, requirement or requirement item")}
            )

        # Only check access when the link is being set - an unchanged link was checked when it was made
        request = self.context.get("request")
        for name in LINK_FIELDS:
            if name in attrs and attrs[name] is not None and request is not None:
                destination, location_id = get_parent_object(name, int(attrs[name].pk))
                level: Optional[int] = None
                if destination is not None and location_id is not None:
                    level, _additive = get_object_permission(request.user, destination, location_id)
                if level is None or level < 1:
                    raise serializers.ValidationError({name: _("You do not have access to this object")})

        # Soft deleted objects can not be booked
        for value in chosen.values():
            if value.is_deleted:
                raise serializers.ValidationError({"project": _("This object has been deleted")})

        return attrs

    def create(self, validated_data: Dict[str, Any]) -> PlannerEvent:
        invitees = validated_data.pop("invitees", [])
        instance: PlannerEvent = super().create(validated_data)
        instance.invitees.set(invitees)
        return instance

    def update(self, instance: PlannerEvent, validated_data: Dict[str, Any]) -> PlannerEvent:
        invitees = validated_data.pop("invitees", None)
        # Changing the link means clearing the old one, as only one may be set
        if any(validated_data.get(name) is not None for name in LINK_FIELDS):
            for name in LINK_FIELDS:
                validated_data.setdefault(name, None)
        instance = super().update(instance, validated_data)
        if invitees is not None:
            instance.invitees.set(invitees)
        return instance
