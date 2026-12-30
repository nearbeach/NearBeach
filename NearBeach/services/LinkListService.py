from typing import Any

from rest_framework import status

from NearBeach.models.object_assignment.object_assignment import ObjectAssignment
from NearBeach.models.kanban_board.kanban_card import KanbanCard
from NearBeach.models.project import Project
from django.db.models import BooleanField, Case, Exists, F, OuterRef, Q, Subquery, Value, When
from django.db.models.expressions import Combinable
from django.utils import timezone

from NearBeach.serializers.object_data.link_serializer import LinkSerializer
from NearBeach.services.abstraction.object_services_abstraction import (
    OBJECT_STRUCTURE,
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.utils.api.readable_objects import can_read_object, get_readable_object_ids
from NearBeach.utils.dicts.relation_dict import RELATION_DICT


NO_ACCESS_MESSAGE = "User does not have access to object they are linking too"


def _redact_unreadable(user: Any, data_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Blank the title and status of linked objects the user can not read (nearbeach-1661).

    The row stays, so blockers and link counts are still honest and the link can still be removed by someone who
    can edit the current object; only what is inside the other object is hidden.
    """
    ids_by_type: dict[str, set[int]] = {}
    for row in data_results:
        ids_by_type.setdefault(str(row["object_type"]), set()).add(int(row["object_id"]))

    readable = {
        object_type: get_readable_object_ids(user, object_type, ids)
        for object_type, ids in ids_by_type.items()
    }

    for row in data_results:
        restricted = int(row["object_id"]) not in readable[str(row["object_type"])]
        row["is_restricted"] = restricted
        if restricted:
            row["object_title"] = None
            row["object_status"] = None
    return data_results


def _is_child_side(parent_column: str) -> Case:
    """True when the object we are looking from is the child side of the link.

    `parent_link` names the column holding the parent side (the blocker, the parent object, the
    original of a duplicate). The frontend reads `reverse_relation` as "this object is the child"
    and shows "Is Blocked By" / "Is Sub Object Of" / "Has Duplicate", otherwise the parent wording.
    """
    return Case(
        When(parent_link=parent_column, then=Value(False)),
        default=Value(True),
        output_field=BooleanField(),
    )


class LinkListService(ObjectServiceAbstraction):
    """Service to help list/add/delete object links"""

    def _get_parent_link(self, serializer: LinkSerializer) -> str:
        """Uses data to determine the parent object"""
        object_type = serializer.validated_data["object_type"]

        # If object_type == destination, we'll change this to meta
        object_type = "meta_object" if object_type == self.destination else object_type

        # Fetch relationship
        relationship = serializer.validated_data["object_relation"]

        # If relationship in array - then object type will be parent object
        return str(object_type) \
            if relationship in ["blocked_by", "sub_object_of", "has_duplicate"] \
            else str(self.destination)

    def _set_meta_object(
        self, object_assignment: ObjectAssignment, single_object: Any, object_type: str
    ) -> ObjectAssignment:
        # If object destination is the same as the object type, add the meta_object value
        if self.destination == object_type:
            # We need to set the metaobject
            setattr(object_assignment, "meta_object", single_object.pk)

            # Update the status and the title with the correct data
            setattr(
                object_assignment,
                "meta_object_title",
                single_object.title,
            )

            setattr(
                object_assignment,
                "meta_object_status",
                single_object.status.status,
            )

        return object_assignment

    def _links_to(self, object_assignment: ObjectAssignment, object_type: str, object_id: int) -> bool:
        """True when the link row already points at this object (from either side of a same-type link)"""
        if object_type == self.destination:
            return object_id in (object_assignment.meta_object, getattr(object_assignment, f"{object_type}_id"))
        return bool(getattr(object_assignment, f"{object_type}_id") == object_id)

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = LinkSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Get the parent object of
        object_type = serializer.validated_data["object_type"]
        object_relation = serializer.validated_data["object_relation"]

        # Check to make sure the object_id exists
        if object_type not in list(self.object_dict):
            return "Object Type not in system", status.HTTP_400_BAD_REQUEST

        # We have the object type
        # We have the object id
        single_object = self.object_dict[object_type].filter(
            pk=serializer.validated_data["object_id"], is_deleted=False
        ).first()
        if single_object is None:
            return "Object does not exist", status.HTTP_404_NOT_FOUND

        # The user has to be able to read the object they link to - child objects through their parent
        if not can_read_object(request.user, object_type, single_object.pk):
            return NO_ACCESS_MESSAGE, status.HTTP_403_FORBIDDEN

        # Check to make sure we have not got a connection already - different queries depending on if meta
        object_assignment_exists = False
        if object_type == self.destination:
            # Meta-query
            object_assignment_exists = ObjectAssignment.objects.filter(
                Q(
                    is_deleted=False,
                    **{object_type: single_object},
                    meta_object=self.parent_id
                ) |
                Q(
                    is_deleted=False,
                    **{F"{self.destination}_id": self.parent_id},
                    meta_object=single_object.pk,
                )
            ).exists()
        else:
            object_assignment_exists = ObjectAssignment.objects.filter(
                is_deleted=False,
                **{object_type: single_object},
                **{F"{self.destination}_id": self.parent_id},
            )
        if object_assignment_exists:
            return "Object already exists", status.HTTP_400_BAD_REQUEST

        submit_object_assignment = ObjectAssignment(
            change_user=request.user,
            **{object_type: single_object},
            **{F"{self.destination}_id": self.parent_id},
            parent_link=self._get_parent_link(serializer),
            link_relationship=RELATION_DICT[object_relation],
        )

        # Set meta object
        submit_object_assignment = self._set_meta_object(submit_object_assignment, single_object, object_type)

        # Save
        submit_object_assignment.save()

        # Serializer
        serializer = LinkSerializer({
           "object_assignment_id": submit_object_assignment.id,
           "object_id": single_object.id,
           "object_title": single_object.title,
           "object_status": single_object.status,
           "object_type": object_type,
           "parent_link": submit_object_assignment.parent_link,
           "link_relationship": RELATION_DICT[object_relation],
           # We are looking from the destination column, so it is the child unless it is the parent
           "reverse_relation": submit_object_assignment.parent_link != self.destination,
           "is_restricted": False,
        })

        # Now get the new data
        return serializer.data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        object_assignment_results = ObjectAssignment.objects.filter(
            Q(**{self.destination: self.parent_id})
            | Q(
                meta_object=self.parent_id,
                **{self.destination + "__isnull": False},
            ),
            is_deleted=False,
            pk=self.location_id,
        ).exclude(link_relationship="")

        # Soft delete the data
        updated = object_assignment_results.update(
            is_deleted=True,
            change_user=request.user,
            date_modified=timezone.now(),
        )
        if updated == 0:
            return "Object connection does not exist", status.HTTP_404_NOT_FOUND

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        object_assignment_results = ObjectAssignment.objects.filter(
            Q(
                is_deleted=False,
            ) &
            Q(
                Q(
                    # Where destination and location id match
                    **{self.destination: self.parent_id},
                )
                | Q(
                    **{self.destination + "__isnull": False},
                    meta_object=self.parent_id,
                )
            )
        )

        # Set up the data point list to loop through. Have to add the generic meta
        data_point_list: list[OBJECT_STRUCTURE] = [
            OBJECT_STRUCTURE(
                "project_id",
                "project__title",
                "project__status__status",
                "project",
                "project"
            ),
            OBJECT_STRUCTURE(
                "task_id",
                "task__title",
                "task__status__status",
                "task",
                "task"
            ),
            OBJECT_STRUCTURE(
                "requirement_id",
                "requirement__title",
                "requirement__status__status",
                "requirement",
                "requirement"
            ),
            OBJECT_STRUCTURE(
                "requirement_item_id",
                "requirement_item__title",
                "requirement_item__status__status",
                "requirement_item",
                "requirement_item"
            ),
            OBJECT_STRUCTURE(
                "meta_object",
                "meta_object_title",
                "meta_object_status",
                self.destination,
                "meta_object"
            ),
        ]

        data_results: list[dict[str, Any]] = []
        for data_point in data_point_list:
            # When the destination == non_null_field, we specifically want to check out all meta_objects
            # that equal the location id. We want to make sure;
            # 1. the destination column is not null
            # 2. the meta_object == location_id
            # These will be all meta_object assigned to the current object
            if self.destination == data_point.non_null_field:
                data_results.extend(object_assignment_results.filter(
                    meta_object=self.parent_id,
                    **{self.destination + "__isnull": False},
                ).annotate(
                    object_assignment_id=F("id"),
                    object_id=F(data_point.object_id),
                    object_title=F(data_point.object_title),
                    object_status=F(data_point.object_status),
                    object_type=Value(data_point.object_type),
                    # We are the meta_object here
                    reverse_relation=_is_child_side("meta_object"),
                ).values(
                    "object_assignment_id",
                    "object_id",
                    "object_title",
                    "object_status",
                    "object_type",
                    "link_relationship",
                    "parent_link",
                    "reverse_relation",
                ))
            else:
                # The following looks at the other fields, where the object is assigned to it's associated
                # object field (and not meta). i.e. project is in project column.
                link_rows = object_assignment_results.filter(
                    **{data_point.non_null_field + "__isnull": False},
                ).exclude(
                    meta_object=self.parent_id,
                )
                title: Combinable = F(data_point.object_title)
                object_status: Combinable = F(data_point.object_status)
                if self.destination == "project" and data_point.non_null_field == "meta_object":
                    target = Project.objects.filter(
                        pk=OuterRef("meta_object"), is_deleted=False
                    )
                    link_rows = link_rows.filter(Exists(target))
                    title = Subquery(target.values("title")[:1])
                    object_status = Subquery(target.values("status__status")[:1])

                data_results.extend(link_rows.annotate(
                    object_assignment_id=F("id"),
                    object_id=F(data_point.object_id),
                    object_title=title,
                    object_status=object_status,
                    object_type=Value(data_point.object_type),
                    # We are in our own column here
                    reverse_relation=_is_child_side(self.destination),
                ).values(
                    "object_assignment_id",
                    "object_id",
                    "object_title",
                    "object_status",
                    "object_type",
                    "link_relationship",
                    "parent_link",
                    "reverse_relation",
                ))

        # If the destination is either a project, task, or requirement - add on kanban cards
        if self.destination in ["project", "task", "requirement"]:
            data_results.extend(KanbanCard.objects.filter(
                # **{data_point.non_null_field + "__isnull": False},
                **{self.destination + "_id": self.parent_id},
                is_archived=False,
                is_deleted=False,
            ).annotate(
                object_assignment_id=Value("0"),
                object_id=F("id"),
                object_title=F("title"),
                object_status=F("kanban_column__name"),
                object_type=Value("card"),
                reverse_relation=Value(False),
                link_relationship=Value("Card"),
                parent_link=Value("card"),
            ).values(
                "object_assignment_id",
                "object_id",
                "object_title",
                "object_status",
                "object_type",
                "link_relationship",
                "parent_link",
                "reverse_relation",
            ))

        # Hide what is inside objects the user can not read
        data_results = _redact_unreadable(request.user, data_results)

        # Return the serialized data
        serializer = LinkSerializer(data_results, many=True)

        return serializer.data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Method to update a link"""
        serializer = LinkSerializer(
            data=request.data,
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Fetch object assignment row
        object_assignment = ObjectAssignment.objects.filter(
            Q(
                is_deleted=False,
                pk=self.location_id,
            ) &
            Q(
                # The object could be in its natural field or the meta-field
                Q(
                    **{self.destination + "_id": self.parent_id},
                ) |
                Q(
                    meta_object=int(self.parent_id),
                )
            )
        ).first()
        if object_assignment is None:
            return "Object Assignment does not exist", status.HTTP_404_NOT_FOUND

        # Get the parent object of
        object_id = serializer.validated_data["object_id"]
        object_type = serializer.validated_data["object_type"]
        object_relation = serializer.validated_data["object_relation"]

        # Check to make sure the object_id exists
        if object_type not in list(self.object_dict):
            return "Object Type not in system", status.HTTP_400_BAD_REQUEST

        # Get single object
        single_object = self.object_dict[object_type].filter(pk=object_id, is_deleted=False).first()
        if single_object is None:
            return "Object does not exist", status.HTTP_404_NOT_FOUND

        # Pointing the link at a different object needs read access to it, like create. Changing only the
        # relationship of a link to an object the user can not read is allowed (they can edit this object).
        if not self._links_to(object_assignment, object_type, single_object.pk) \
                and not can_read_object(request.user, object_type, single_object.pk):
            return NO_ACCESS_MESSAGE, status.HTTP_403_FORBIDDEN

        link_relationship = RELATION_DICT[object_relation]
        parent_link = self._get_parent_link(serializer)

        # Update the data
        setattr(object_assignment, object_type, single_object)
        setattr(object_assignment, F"{self.destination}_id", int(self.parent_id))
        object_assignment.change_user = request.user
        object_assignment.date_modified = timezone.now()
        object_assignment.parent_link = str(parent_link)
        object_assignment.link_relationship = str(link_relationship)

        # Handle meta
        object_assignment = self._set_meta_object(object_assignment, single_object, object_type)

        # Save
        object_assignment.save()

        # Now get the new data
        return {}, status.HTTP_200_OK
