from typing import Any, Dict, Optional

from django.db import transaction
from django.db.models import Exists, OuterRef, Q, QuerySet
from django.utils import timezone
from rest_framework import status

from NearBeach.models.misc.misc import ObjectTemplate, ObjectTemplateGroup, ScheduledObject
from NearBeach.models.user import UserGroup
from NearBeach.serializers.scheduled_object_serializer import ScheduledObjectSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.api.check_group_list import check_group_list
from NearBeach.utils.enums.object_enums import ObjectTemplateType


def _template_json(validated: Dict[str, Any], base: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Template json (ids and ISO strings only) from validated data, keeping anything not sent from `base`"""
    data = dict(base or {})
    if "description" in validated:
        data["description"] = validated["description"]
    if "organisation" in validated:
        data["organisation"] = validated["organisation"].pk if validated["organisation"] else None
    if "object_start_date" in validated:
        data["start_date"] = validated["object_start_date"].isoformat()
    if "object_end_date" in validated:
        data["end_date"] = validated["object_end_date"].isoformat()
    if "title" in validated:
        data["title"] = validated["title"]
    if "kanban_card_setup" in validated:
        setup = validated["kanban_card_setup"]
        data["kanban_card_setup"] = (
            {key: setup[key].pk for key in ("kanban_board", "kanban_column", "kanban_level")} if setup else {}
        )
    return data


class ScheduledObjectService(ObjectServiceAbstraction):
    """Service to create, read, update and delete scheduled objects (a schedule plus its object template)"""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = ScheduledObjectSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        validated = serializer.validated_data

        group_list = validated.get("group_list", [])
        if len(group_list) == 0 or not check_group_list(request.user, group_list):
            return "No Access to groups provided", status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            template = ObjectTemplate.objects.create(
                type=getattr(ObjectTemplateType, validated["object_type"].upper()),
                json=_template_json(validated),
                change_user=request.user,
                creation_user=request.user,
            )
            for group in group_list:
                ObjectTemplateGroup.objects.create(
                    object_template=template,
                    group=group,
                    change_user=request.user,
                    creation_user=request.user,
                )
            scheduled_object = ScheduledObject.objects.create(
                title=validated["title"],
                frequency=validated["frequency"],
                frequency_attribute=validated["frequency_attribute"],
                start_date=validated["start_date"],
                end_date=validated["end_date"],
                number_of_repeats=validated["number_of_repeats"],
                is_active=validated["is_active"],
                object_template=template,
                change_user=request.user,
                creation_user=request.user,
            )
            AuditService.record_create(request, self.destination, scheduled_object)

        return ScheduledObjectSerializer.flatten(scheduled_object), status.HTTP_201_CREATED

    def retrieve(self, request: AuthenticatedRequest) -> ServiceResponse:
        scheduled_object = ScheduledObject.objects.select_related("object_template").filter(
            is_deleted=False, pk=self.location_id,
        ).first()
        if scheduled_object is None:
            return "Scheduled object does not exist", status.HTTP_404_NOT_FOUND

        return ScheduledObjectSerializer.flatten(scheduled_object), status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        with transaction.atomic():
            # Lock first so the audit snapshot is the state actually replaced (no-op on SQLite)
            scheduled_object = ScheduledObject.objects.select_for_update().select_related("object_template").filter(
                is_deleted=False, pk=self.location_id,
            ).first()
            if scheduled_object is None:
                return "Scheduled object does not exist", status.HTTP_404_NOT_FOUND

            serializer = ScheduledObjectSerializer(
                data=request.data,
                partial=True,
                context={"request": request, "current": ScheduledObjectSerializer.flatten(scheduled_object)},
            )
            if not serializer.is_valid():
                return serializer.errors, status.HTTP_400_BAD_REQUEST
            validated = serializer.validated_data

            group_list = validated.get("group_list")
            if group_list is not None and (len(group_list) == 0 or not check_group_list(request.user, group_list)):
                return "No Access to groups provided", status.HTTP_400_BAD_REQUEST

            before = AuditService.snapshot(scheduled_object)

            for field in ("title", "frequency", "frequency_attribute", "start_date", "end_date",
                          "number_of_repeats", "is_active"):
                if field in validated:
                    setattr(scheduled_object, field, validated[field])
            scheduled_object.change_user = request.user
            scheduled_object.save()

            template = scheduled_object.object_template
            if "object_type" in validated:
                template.type = getattr(ObjectTemplateType, validated["object_type"].upper())
            template.json = _template_json(validated, template.json)
            template.change_user = request.user
            template.save()

            if group_list is not None:
                self._replace_groups(request, template, group_list)

            AuditService.record_update(request, self.destination, before, scheduled_object)

        return ScheduledObjectSerializer.flatten(scheduled_object), status.HTTP_200_OK

    @staticmethod
    def _replace_groups(request: AuthenticatedRequest, template: ObjectTemplate, group_list: Any) -> None:
        wanted = {group.pk for group in group_list}
        current = ObjectTemplateGroup.objects.filter(object_template=template, is_deleted=False)
        current.exclude(group_id__in=wanted).update(
            is_deleted=True, change_user=request.user, date_modified=timezone.now(),
        )
        existing = set(current.values_list("group_id", flat=True))
        for group in group_list:
            if group.pk not in existing:
                ObjectTemplateGroup.objects.create(
                    object_template=template, group=group,
                    change_user=request.user, creation_user=request.user,
                )

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        scheduled_object = ScheduledObject.objects.filter(is_deleted=False, pk=self.location_id)
        if not scheduled_object.exists():
            return "Scheduled object does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            scheduled_object.update(is_deleted=True, change_user=request.user, date_modified=timezone.now())
            AuditService.record_delete(request, self.destination, self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    # The view paginates the queryset itself, so this returns the queryset rather than a ServiceResponse
    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[ScheduledObject]:
        # Only schedules whose template is shared with a group the user is in, who can at least read them
        accessible = ObjectTemplateGroup.objects.filter(
            object_template_id=OuterRef("object_template_id"),
            is_deleted=False,
            group_id__in=UserGroup.objects.filter(
                is_deleted=False,
                username=request.user,
                permission_set__is_deleted=False,
                permission_set__schedule_object__gte=1,
            ).values("group_id"),
        )
        results = ScheduledObject.objects.filter(Exists(accessible), is_deleted=False).order_by("-id")

        search = request.query_params.get("search", None)
        if search:
            results = results.filter(Q(title__icontains=search) | Q(id=int(search) if search.isdigit() else None))

        return results
