from typing import Any, Dict

from NearBeach.models.project import Project
from NearBeach.models.requirement.requirement import Requirement
from NearBeach.models.sprint.sprint import Sprint
from NearBeach.serializers.abstraction.meta_data_serializer_mixin import MetaDataSerializerMixin
from NearBeach.serializers.project_serializer import ProjectSerializer
from NearBeach.serializers.requirement_serializer import RequirementSerializer
from rest_framework import serializers

from NearBeach.serializers.abstraction.base_object_serializer import BaseObjectSerializer
from NearBeach.serializers.abstraction.date_fields_serializer import DateFieldsSerializer


def _check_date_order(attrs: Dict[str, Any], instance: Sprint | None) -> None:
    """The sprint can not end before it starts - on a PATCH the missing date comes from the stored sprint"""
    start_date = attrs.get("start_date", getattr(instance, "start_date", None))
    end_date = attrs.get("end_date", getattr(instance, "end_date", None))
    if start_date is not None and end_date is not None and end_date < start_date:
        raise serializers.ValidationError({"end_date": "The end date can not be before the start date."})


class SprintSerializer(MetaDataSerializerMixin, serializers.ModelSerializer, BaseObjectSerializer, DateFieldsSerializer):
    """Class containing serializer for Sprints"""
    project = ProjectSerializer(
        many=False,
        read_only=True,
        allow_null=True,
    )

    requirement = RequirementSerializer(
        many=False,
        read_only=True,
        allow_null=True,
    )

    def validate(self, attrs):
        """Creating a sprint needs both dates - the database columns are NOT NULL"""
        if self.instance is None and not self.partial:
            errors = {
                field: self.fields[field].error_messages["required"]
                for field in ("start_date", "end_date")
                if field not in attrs
            }
            if errors:
                raise serializers.ValidationError(errors)

        _check_date_order(attrs, self.instance)

        return attrs

    class Meta:
        model = Sprint
        fields = [
            "id",
            "title",
            "requirement",
            "project",
            "total_story_points",
            "completed_story_points",
            "status",
            "start_date",
            "end_date",
            "meta_data",
        ]
        read_only_fields = [
            "total_story_points",
            "completed_story_points",
        ]


class SprintCreateSerializer(MetaDataSerializerMixin, serializers.ModelSerializer):
    """Create a sprint under a project OR a requirement (never both)"""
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

    def validate(self, attrs):
        if (attrs.get("project") is None) == (attrs.get("requirement") is None):
            raise serializers.ValidationError(
                {"project": "A sprint needs exactly one parent - a project or a requirement."}
            )
        _check_date_order(attrs, None)
        return attrs

    class Meta:
        model = Sprint
        fields = [
            "title",
            "project",
            "requirement",
            "start_date",
            "end_date",
            "meta_data",
        ]
        extra_kwargs = {
            "start_date": {"required": True},
            "end_date": {"required": True},
        }


class SprintListSerializer(serializers.ModelSerializer):
    """Light weight shape for the sprint list - the parent is named rather than nested"""
    # Worked out from the members when listed, so the list is never behind the sprint page
    total_story_points = serializers.IntegerField(source="calculated_total", read_only=True)
    completed_story_points = serializers.IntegerField(source="calculated_completed", read_only=True)
    parent_destination = serializers.SerializerMethodField()
    parent_id = serializers.SerializerMethodField()
    parent_title = serializers.SerializerMethodField()

    @staticmethod
    def get_parent_destination(obj: Sprint) -> str:
        return "project" if obj.project_id is not None else "requirement"

    @staticmethod
    def get_parent_id(obj: Sprint) -> int | None:
        return obj.project_id if obj.project_id is not None else obj.requirement_id

    @staticmethod
    def get_parent_title(obj: Sprint) -> str:
        parent = obj.project if obj.project_id is not None else obj.requirement
        return str(parent.title) if parent is not None else ""

    class Meta:
        model = Sprint
        fields = [
            "id",
            "title",
            "parent_destination",
            "parent_id",
            "parent_title",
            "total_story_points",
            "completed_story_points",
            "status",
            "start_date",
            "end_date",
        ]


class SprintMemberCreateSerializer(serializers.Serializer):
    """Add objects to a sprint"""
    object_type = serializers.ChoiceField(choices=["requirement_item", "project", "task"])
    object_id = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        max_length=100,
    )


class SprintMemberSerializer(serializers.Serializer):
    """One object inside a sprint (read only)"""
    sprint_object_assignment_id = serializers.IntegerField()
    object_type = serializers.CharField()
    object_id = serializers.IntegerField()
    title = serializers.CharField()
    status_id = serializers.IntegerField()
    status = serializers.CharField()
    higher_order_status = serializers.CharField()
    story_point = serializers.IntegerField()
    start_date = serializers.DateTimeField(allow_null=True)
    end_date = serializers.DateTimeField(allow_null=True)


class SprintDetailSerializer(SprintSerializer):
    """A sprint and its members"""
    members = SprintMemberSerializer(many=True, read_only=True)
    user_level = serializers.IntegerField(read_only=True, help_text="The user's permission level on the sprint's parent")

    class Meta(SprintSerializer.Meta):
        fields = SprintSerializer.Meta.fields + ["members", "user_level"]
