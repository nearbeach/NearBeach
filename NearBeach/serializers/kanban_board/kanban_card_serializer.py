from NearBeach.models import KanbanLevel, KanbanColumn, Project, Requirement, RequirementItem, Task
from NearBeach.serializers.project_serializer import ProjectSerializer
from NearBeach.serializers.requirement_item_serializer import RequirementItemSerializer
from NearBeach.serializers.requirement_serializer import RequirementSerializer
from NearBeach.serializers.task_serializer import TaskSerializer
from rest_framework import serializers
from NearBeach.serializers.kanban_board.kanban_column_serializer import KanbanColumnSerializer
from NearBeach.serializers.kanban_board.kanban_level_serializer import KanbanLevelSerializer
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.serializers.abstraction.meta_data_serializer_mixin import MetaDataSerializerMixin
from NearBeach.serializers.abstraction.base_object_serializer import BaseObjectSerializer
from NearBeach.serializers.enum_serializer import EnumField
from NearBeach.utils.enums.object_enums import ObjectPriority


class KanbanCardSerializer(MetaDataSerializerMixin, serializers.ModelSerializer, BaseObjectSerializer):
    """Class containing serializer base for all objects"""

    kanban_column = KanbanColumnSerializer(
        many=False,
    )
    kanban_level = KanbanLevelSerializer(
        many=False,
    )
    priority = EnumField(
        enum=ObjectPriority,
        required=False,
    )
    project = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
    )
    requirement = serializers.PrimaryKeyRelatedField(
        queryset=Requirement.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
    )
    requirement_item = serializers.PrimaryKeyRelatedField(
        queryset=RequirementItem.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
    )
    task = serializers.PrimaryKeyRelatedField(
        queryset=Task.objects.filter(is_deleted=False),
        required=False,
        allow_null=True,
    )

    def create(self, validated_data):
        """Method for creating a kanban_card"""
        kanban_card = KanbanCard.objects.create(**validated_data)

        return kanban_card

    def get_fields(self):
        fields = super().get_fields()

        method = self.context.get("method", None)
        if method == "POST":
            fields.pop("sort_number", None)

        if method == "POST":
            # Linking a card to an object takes the object's id
            for field_name, model in {
                "project": Project,
                "task": Task,
                "requirement": Requirement,
                "requirement_item": RequirementItem,
            }.items():
                fields[field_name] = serializers.PrimaryKeyRelatedField(
                    queryset=model.objects.filter(is_deleted=False),
                    required=False,
                    allow_null=True,
                )

        if method in ("POST", "PATCH"):
            # Writes take ids; reads (GET and the response to a write) show the nested objects
            fields["kanban_column"] = serializers.PrimaryKeyRelatedField(
                queryset=KanbanColumn.objects.filter(
                    is_deleted=False,
                )
            )

            fields["kanban_level"] = serializers.PrimaryKeyRelatedField(
                queryset=KanbanLevel.objects.filter(
                    is_deleted=False,
                ),
            )

        return fields

    class Meta:
        model = KanbanCard
        fields = [
            "id",
            "title",
            "description",
            "priority",
            "sort_number",
            "kanban_level",
            "kanban_column",
            "project",
            "task",
            "requirement",
            "requirement_item",
            "meta_data",
            "date_created",
        ]


class KanbanCardDetailSerializer(KanbanCardSerializer):
    """The shape of a single kanban_card (GET): groups are readable here and the users are included.

    Exists so the API documentation can describe retrieve accurately; the endpoint itself passes
    `context={"method": "GET"}` to KanbanCardSerializer.
    """

    def get_fields(self):
        self._context = {**self._context, "method": "GET"}

        return super().get_fields()


class KanbanCardPatchSerializer(KanbanCardSerializer):
    """The PATCH shape of a kanban_card - request and response (no groups, organisation or users; status is an id).

    Exists so the API documentation can describe PATCH accurately; the endpoint itself passes
    `context={"method": "PATCH"}` to KanbanCardSerializer.
    """

    def get_fields(self):
        self._context = {**self._context, "method": "PATCH"}
        fields = super().get_fields()

        # Read-only, and only ever filled in by a GET of a single kanban_card
        fields.pop("user_list", None)

        return fields
