from typing import Any, Dict

from django.utils.dateparse import parse_datetime
from rest_framework import serializers

from NearBeach.models.kanban_board.kanban_board import KanbanBoard, KanbanColumn, KanbanLevel
from NearBeach.models.misc.misc import ScheduledObject
from NearBeach.models.organisation import Organisation
from NearBeach.models.user import Group
from NearBeach.utils.enums.object_enums import ObjectTemplateType
from NearBeach.utils.enums.scheduled_object_enums import ScheduledObjectEnum
from NearBeach.utils.scheduled_object.frequency import validate_frequency_attribute

OBJECT_TYPES = [str(label) for _, label in ObjectTemplateType.choices]  # type: ignore[attr-defined]


class KanbanCardSetupSerializer(serializers.Serializer):
    """Where a scheduled kanban card is placed"""

    kanban_board = serializers.PrimaryKeyRelatedField(queryset=KanbanBoard.objects.filter(is_deleted=False))
    kanban_column = serializers.PrimaryKeyRelatedField(queryset=KanbanColumn.objects.filter(is_deleted=False))
    kanban_level = serializers.PrimaryKeyRelatedField(queryset=KanbanLevel.objects.filter(is_deleted=False))

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        board = attrs["kanban_board"]
        if attrs["kanban_column"].kanban_board_id != board.pk or attrs["kanban_level"].kanban_board_id != board.pk:
            raise serializers.ValidationError("The column and level must belong to the kanban board")
        return attrs

    def to_representation(self, instance: Dict[str, Any]) -> Dict[str, Any]:
        return {key: instance.get(key) for key in ("kanban_board", "kanban_column", "kanban_level")}


class ScheduledObjectSerializer(serializers.Serializer):
    """A schedule plus the template of the object it creates, flattened into one shape.

    `start_date` / `end_date` are the schedule window (dates). `object_start_date` / `object_end_date` are the
    template's: only their time of day and their length are used for each created object.
    """

    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(max_length=255)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    object_type = serializers.ChoiceField(choices=OBJECT_TYPES)
    organisation = serializers.PrimaryKeyRelatedField(
        queryset=Organisation.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
        default=None,
    )
    object_start_date = serializers.DateTimeField()
    object_end_date = serializers.DateTimeField()
    kanban_card_setup = KanbanCardSetupSerializer(required=False, allow_null=True, default=None)
    group_list = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Group.objects.filter(is_deleted=False),
        required=False,
    )

    frequency = serializers.ChoiceField(choices=ScheduledObjectEnum.choices)
    frequency_attribute = serializers.JSONField(required=False, allow_null=True, default=None)
    start_date = serializers.DateField()
    end_date = serializers.DateField(required=False, allow_null=True, default=None)
    number_of_repeats = serializers.IntegerField(required=False, min_value=-1, default=-1)
    is_active = serializers.BooleanField(required=False, default=True)

    run_count = serializers.IntegerField(read_only=True)
    last_run = serializers.DateField(read_only=True)
    date_created = serializers.DateTimeField(read_only=True)
    date_modified = serializers.DateTimeField(read_only=True)

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        # PATCH only sends some fields - fall back to what is stored for the cross-field checks
        current = self.context.get("current", {})

        def value(name: str) -> Any:
            return attrs[name] if name in attrs else current.get(name)

        errors: Dict[str, Any] = {}

        object_type = value("object_type")
        if object_type == "kanban_card":
            if not value("kanban_card_setup"):
                errors["kanban_card_setup"] = "Required for a kanban_card"
        elif "kanban_card_setup" in attrs:
            attrs["kanban_card_setup"] = None

        if "frequency" in attrs or "frequency_attribute" in attrs:
            clean, error = validate_frequency_attribute(value("frequency"), value("frequency_attribute"))
            if error:
                errors["frequency_attribute"] = error
            else:
                attrs["frequency_attribute"] = clean

        if value("end_date") and value("start_date") and value("end_date") < value("start_date"):
            errors["end_date"] = "The end date can not be before the start date"

        if value("object_end_date") and value("object_start_date") and value("object_end_date") < value("object_start_date"):
            errors["object_end_date"] = "The object end date can not be before its start date"

        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    @staticmethod
    def flatten(scheduled_object: ScheduledObject) -> Dict[str, Any]:
        """The stored schedule + template as a plain dict in the same keys the serializer accepts"""
        template = scheduled_object.object_template
        data = template.json
        group_list = [
            group_id for group_id in template.objecttemplategroup_set.filter(
                is_deleted=False,
            ).values_list("group_id", flat=True)

        ]
        return {
            "id": scheduled_object.pk,
            "title": scheduled_object.title,
            "description": data.get("description", ""),
            "object_type": ObjectTemplateType(template.type).label,
            "organisation": data.get("organisation"),
            "object_start_date": parse_datetime(data["start_date"]) if data.get("start_date") else None,
            "object_end_date": parse_datetime(data["end_date"]) if data.get("end_date") else None,
            "kanban_card_setup": data.get("kanban_card_setup") or None,
            "group_list": group_list,
            "frequency": scheduled_object.frequency,
            "frequency_attribute": scheduled_object.frequency_attribute,
            "start_date": scheduled_object.start_date,
            "end_date": scheduled_object.end_date,
            "number_of_repeats": scheduled_object.number_of_repeats,
            "is_active": scheduled_object.is_active,
            "run_count": scheduled_object.run_count,
            "last_run": scheduled_object.last_run,
            "date_created": scheduled_object.date_created,
            "date_modified": scheduled_object.date_modified,
        }


class ScheduledObjectListSerializer(serializers.ModelSerializer):
    """Compact row for the list endpoint"""

    class Meta:
        model = ScheduledObject
        fields = [
            "id",
            "title",
            "frequency",
            "start_date",
            "end_date",
            "last_run",
            "number_of_repeats",
            "run_count",
            "is_active",
        ]
