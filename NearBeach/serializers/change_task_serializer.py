from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from NearBeach.models.request_for_change.change_task import ChangeTask
from NearBeach.serializers.enum_serializer import EnumField
from NearBeach.serializers.group_serializer import GroupSerializer
from NearBeach.serializers.user.user_field import UserField
from NearBeach.utils.enums.request_for_change_enums import RequestForChangeStatus

# A blocking change task stops blocking once it is in one of these statuses (Finished, Rejected, Failed)
DONE_STATUSES = (
    RequestForChangeStatus.FINISHED,
    RequestForChangeStatus.REJECTED,
    RequestForChangeStatus.FAILED,
)


class ChangeTaskSerializer(serializers.ModelSerializer):
    """A change task - one item on the run sheet of a request for change"""

    assigned_user = UserField(
        required=True,
        allow_null=False,
    )
    blocked_by = serializers.SerializerMethodField(
        help_text="The change tasks that have to finish before this one can start",
    )
    is_blocked = serializers.SerializerMethodField(
        help_text="True while any change task in blocked_by is still open",
    )
    # Only filled in for a single change task - the groups of its request for change, which decide who may use it
    parent_group_list = GroupSerializer(
        many=True,
        read_only=True,
        required=False,
    )
    qa_user = UserField(
        required=True,
        allow_null=False,
    )
    request_for_change = serializers.IntegerField(
        source="request_for_change_id",
        read_only=True,
    )
    seconds = serializers.IntegerField(
        read_only=True,
    )
    # Only ever changed through the status action
    status = EnumField(
        enum=RequestForChangeStatus,
        read_only=True,
    )

    @staticmethod
    def _blockers(obj: ChangeTask) -> list[ChangeTask]:
        # Read from the prefetch the service sets up - one query for the whole list
        return [
            block.change_task_blocks
            for block in obj.blocked_change_task.all()
            if not block.is_deleted and not block.change_task_blocks.is_deleted
        ]

    def get_blocked_by(self, obj: ChangeTask) -> list[dict]:
        return [
            {
                "id": blocker.pk,
                "title": blocker.title,
                "status": {"value": blocker.status, "label": RequestForChangeStatus(blocker.status).label},
            }
            for blocker in self._blockers(obj)
        ]

    def get_is_blocked(self, obj: ChangeTask) -> bool:
        return any(blocker.status not in DONE_STATUSES for blocker in self._blockers(obj))

    def validate(self, attrs):
        """The end can not be before the start (checked against the stored values for a PATCH)"""
        start = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end = attrs.get("end_date", getattr(self.instance, "end_date", None))
        if start is not None and end is not None and end < start:
            raise serializers.ValidationError({"end_date": _("The end date can not be before the start date")})

        return attrs

    class Meta:
        model = ChangeTask
        fields = [
            "id",
            "title",
            "description",
            "start_date",
            "end_date",
            "seconds",
            "assigned_user",
            "qa_user",
            "required_by",
            "status",
            "is_downtime",
            "is_blocked",
            "blocked_by",
            "request_for_change",
            "parent_group_list",
            "date_created",
            "date_modified",
        ]
        extra_kwargs = {
            "start_date": {"required": True},
            "end_date": {"required": True},
        }


class ChangeTaskStatusSerializer(serializers.Serializer):
    """Body for moving a change task on to another status"""

    status = EnumField(
        enum=RequestForChangeStatus,
    )


class ChangeTaskBlockSerializer(serializers.Serializer):
    """Body for making another change task block this one"""

    blocked_by = serializers.IntegerField(
        help_text="Id of the change task (in the same request for change) that has to finish first",
    )
