from functools import partial
from typing import Any

from django.contrib.auth.models import User
from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import F

from NearBeach.models import ListOfTitle
from NearBeach.models.user import UserGroup, Group
from NearBeach.models.project import ListOfProjectStatus
from NearBeach.models.requirement.requirement import ListOfRequirementStatus, ListOfRequirementType
from NearBeach.models.requirement.requirement_item import ListOfRequirementItemStatus, ListOfRequirementItemType
from NearBeach.models.task import ListOfTaskStatus
from NearBeach.models.misc.tag import Tag
from NearBeach.services.profile.ProfileService import get_user_theme
from NearBeach.utils.initial_data_cache import get_cached
from NearBeach.serializers.user.user_initial_data_serializer import (
    UserInitialDataSerializer,
)


def _ordered_by_sort_order(model: Any) -> QuerySet:
    return model.objects.filter(is_deleted=False).order_by("sort_order")


def _type_values(model: Any) -> QuerySet:
    return model.objects.filter(is_deleted=False).values("id", "type")


@extend_schema(
    exclude=True,
)
class UserInitialDataView(APIView):
    """Class dealing with user initial data"""

    serializer_class = None

    @staticmethod
    def _get_all_groups():
        """Method to get all current groups"""
        return get_cached(
            "all_groups",
            lambda: Group.objects.filter(is_deleted=False).order_by("name"),
        )

    @staticmethod
    def _get_customer_titles():
        """Method to get all customer titles"""
        return get_cached(
            "customer_titles",
            lambda: ListOfTitle.objects.filter(is_deleted=False).order_by("title"),
        )

    @staticmethod
    def _get_permissions(user):
        """Method to get the current user's permissions"""
        return UserGroup.objects.filter(
            is_deleted=False,
            username=user,
            group__is_deleted=False,
            permission_set__is_deleted=False,
        ).values(
            "group_id",
            group_name=F("group__name"),
            administration_assign_user_to_group=F(
                "permission_set__administration_assign_user_to_group"
            ),
            administration_create_group=F(
                "permission_set__administration_create_group"
            ),
            administration_create_permission_set=F(
                "permission_set__administration_create_permission_set"
            ),
            administration_create_user=F("permission_set__administration_create_user"),
            customer=F("permission_set__customer"),
            document=F("permission_set__document"),
            kanban_board=F("permission_set__kanban_board"),
            organisation=F("permission_set__organisation"),
            organisation_note=F("permission_set__organisation_note"),
            project=F("permission_set__project"),
            request_for_change=F("permission_set__request_for_change"),
            requirement=F("permission_set__requirement"),
            requirement_item_note=F("permission_set__requirement_item_note"),
            requirement_note=F("permission_set__requirement_note"),
            schedule_object=F("permission_set__schedule_object"),
            sprint=F("permission_set__sprint"),
            task=F("permission_set__task"),
            tag=F("permission_set__tag"),
            kanban_note=F("permission_set__kanban_note"),
            project_note=F("permission_set__project_note"),
            task_note=F("permission_set__task_note"),
        )

    @staticmethod
    def _get_status():
        return {
            name: get_cached(
                f"status_{name}",
                partial(_ordered_by_sort_order, model),
            )
            for name, model in (
                ("requirement", ListOfRequirementStatus),
                ("requirement_item", ListOfRequirementItemStatus),
                ("project", ListOfProjectStatus),
                ("task", ListOfTaskStatus),
            )
        }

    @staticmethod
    def _get_tags():
        return get_cached(
            "tags",
            lambda: Tag.objects.filter(is_deleted=False).order_by("name"),
        )

    @staticmethod
    def _get_types():
        return {
            name: get_cached(
                f"types_{name}",
                partial(_type_values, model),
            )
            for name, model in (
                ("requirement", ListOfRequirementType),
                ("requirement_item", ListOfRequirementItemType),
            )
        }

    def get(self, request, *args, **kwargs):
        """Get method to retrieve initial data required by user"""
        user_results = User.objects.filter(
            username=request.user,
        ).annotate(profile_picture=F("userprofilepicture__document__key"))

        # Check to make sure we have one record only - error otherwise
        if len(user_results) != 1:
            return Response(
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Defined user_result
        user_result = user_results.first()

        # Extra required data
        # user_result.groups = self._get_groups()
        user_result.permissions = self._get_permissions(request.user)
        user_result.object_status = self._get_status()
        user_result.object_types = self._get_types()
        user_result.tags = self._get_tags()
        user_result.all_groups = self._get_all_groups()
        user_result.customer_titles = self._get_customer_titles()
        user_result.theme = get_user_theme(request.user)

        # Serialize data
        serializer = UserInitialDataSerializer(user_result)

        return Response(
            data=serializer.data,
            status=status.HTTP_200_OK,
        )
