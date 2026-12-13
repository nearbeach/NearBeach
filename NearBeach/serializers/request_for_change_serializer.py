from NearBeach.utils.enums.request_for_change_enums import RequestForChangeStatus, RequestForChangePriority, \
    RequestForChangeType, RequestForChangeRisk, RequestForChangeImpact, RequestForChangeApproval
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers
from NearBeach.models.request_for_change.request_for_change import RequestForChange, RequestForChangeGroupApproval
from NearBeach.serializers.abstraction.meta_data_serializer_mixin import MetaDataSerializerMixin
from NearBeach.serializers.abstraction.base_object_serializer import BaseObjectSerializer
from NearBeach.serializers.enum_serializer import EnumField
from NearBeach.serializers.group_serializer import GroupSerializer
from NearBeach.serializers.user.user_field import UserField
from NearBeach.serializers.user.user_serializer import UserSerializer
from NearBeach.models.object_assignment.object_assignment import ObjectAssignment


class RequestForChangeSerializer(MetaDataSerializerMixin, serializers.ModelSerializer, BaseObjectSerializer):
    """Class containing serializer base for all objects"""

    impact = EnumField(
        enum=RequestForChangeImpact,
        required=False,
    )
    lead = UserField(
        required=False,
        allow_null=True,
    )
    priority = EnumField(
        enum=RequestForChangePriority,
        required=False,
    )
    risk = EnumField(
        enum=RequestForChangeRisk,
        required=False,
    )
    # Only ever changed through the submit / approve / reject / status actions
    status = EnumField(
        enum=RequestForChangeStatus,
        read_only=True,
    )
    type = EnumField(
        enum=RequestForChangeType,
        required=False,
        allow_null=True,
    )

    def validate(self, attrs):
        """Dates must run start <= end <= release (checked against the stored values for a PATCH)"""
        instance = self.instance
        dates = {}
        for name in ("implementation_start_date", "implementation_end_date", "implementation_release_date"):
            dates[name] = attrs[name] if name in attrs else getattr(instance, name, None)

        start, end, release = (
            dates["implementation_start_date"],
            dates["implementation_end_date"],
            dates["implementation_release_date"],
        )
        if start is not None and end is not None and end < start:
            raise serializers.ValidationError(
                {"implementation_end_date": _("The end date can not be before the start date")}
            )
        if end is not None and release is not None and release < end:
            raise serializers.ValidationError(
                {"implementation_release_date": _("The release date can not be before the end date")}
            )

        return attrs

    def create(self, validated_data):
        """Method for creating a request_for_change - everything but the title and groups is filled in later"""
        group_list = validated_data.pop("group_list", [])

        # Create the request_for_change
        validated_data["status"] = RequestForChangeStatus.DRAFT
        request_for_change = RequestForChange.objects.create(**validated_data)

        # Create the group list
        for single_group in group_list:
            # Save the group against the new request_for_change
            submit_object_assignment = ObjectAssignment(
                group=single_group,
                request_for_change=request_for_change,
                change_user=validated_data["change_user"],
                creation_user=validated_data["creation_user"],
            )
            submit_object_assignment.save()

        return request_for_change

    def get_fields(self):
        fields = super().get_fields()

        # PATCH
        method = self.context.get("method", None)
        if method == "PATCH":
            fields.pop("group_list", None)
            fields.pop("organisation", None)

        if method == "GET":
            fields["group_list"] = GroupSerializer(
                many=True,
                read_only=True,
                required=False,
            )

            fields["user_list"] = UserSerializer(
                many=True,
                read_only=True,
                required=False,
            )

        return fields

    class Meta:
        model = RequestForChange
        fields = [
            "id",
            "title",
            "description",
            "type",
            "implementation_start_date",
            "implementation_end_date",
            "implementation_release_date",
            "version_number",
            "status",
            "lead",
            "priority",
            "risk",
            "impact",
            "risk_and_impact_analysis",
            "implementation_plan",
            "backout_plan",
            "test_plan",
            "group_list",
            "user_list",
            "date_created",
            "date_modified",
            "meta_data",
        ]


class RequestForChangeGroupApprovalSerializer(serializers.ModelSerializer):
    """One group's approval of a request for change"""

    approval = EnumField(
        enum=RequestForChangeApproval,
        read_only=True,
    )
    group = GroupSerializer(
        read_only=True,
    )
    can_approve = serializers.BooleanField(
        read_only=True,
        help_text="True when the signed in user leads this group and its approval is still waiting",
    )

    class Meta:
        model = RequestForChangeGroupApproval
        fields = ["group_approval_id", "group", "approval", "can_approve"]


class RequestForChangeStatusSerializer(serializers.Serializer):
    """Body for moving a request for change on to another status"""

    status = EnumField(
        enum=RequestForChangeStatus,
    )


class RequestForChangeDetailSerializer(RequestForChangeSerializer):
    """The shape of a single request_for_change (GET): groups are readable here and the users are included.

    Exists so the API documentation can describe retrieve accurately; the endpoint itself passes
    `context={"method": "GET"}` to RequestForChangeSerializer.
    """

    def get_fields(self):
        self._context = {**self._context, "method": "GET"}

        return super().get_fields()


class RequestForChangePatchSerializer(RequestForChangeSerializer):
    """The PATCH shape of a request_for_change - request and response (no groups, organisation or users; status is an id).

    Exists so the API documentation can describe PATCH accurately; the endpoint itself passes
    `context={"method": "PATCH"}` to RequestForChangeSerializer.
    """

    def get_fields(self):
        self._context = {**self._context, "method": "PATCH"}
        fields = super().get_fields()

        # Read-only, and only ever filled in by a GET of a single request_for_change
        fields.pop("user_list", None)

        return fields
