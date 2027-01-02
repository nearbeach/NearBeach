from typing import Any, Literal

from django.db.models import QuerySet, F, Value
from django.db.models.functions import JSONObject

from NearBeach.services.abstraction.object_services_abstraction import ObjectServiceAbstraction
from NearBeach.models import Customer, ObjectAssignment, UserGroup
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.utils.dicts.object_dict import OBJECT_DICT

# Object types that can be associated with an organisation/customer.
# A Literal rather than StrEnum - StrEnum needs Python 3.11 and we support 3.10
AllowedObjects = Literal["project", "requirement", "task"]


class AssociatedObjectService(ObjectServiceAbstraction):
    """Service to help read all associated objects for customers and organisations"""
    def _get_objects(self, object_type: AllowedObjects, object_assignment: QuerySet[ObjectAssignment]) -> QuerySet[Any]:
        """Generic method to extract out the object data we require"""
        results = OBJECT_DICT[object_type].filter(
            is_deleted=False,
            organisation_id=self.location_id if self.parent_id == 0 else self.parent_id,
            # Filter for objects the user has access too
            id__in=object_assignment.filter(
                **{F"{object_type}_id__isnull": False},
            ).values(
                F"{object_type}_id",
            ),
        ).annotate(
            object_type=Value(object_type),
            # values() flattens relations (status__id, status__status, ...), so build the nested
            # status in the query. It can't be called "status" as that clashes with the FK field.
            object_status=JSONObject(
                id=F('status__id'),
                status=F('status__status'),
                higher_order_status=F('status__higher_order_status'),
            ),
        ).values(
            'id',
            'title',
            'object_status',
            'object_type',
        ).order_by()  # Clear Meta.ordering - ORDER BY is not allowed inside a UNION

        # If we are just looking at organisation - we are done, send back results
        if self.parent_id == 0:
            return results

        # Customer query - use another ObjectAssignment to filter for those customer connections
        return results.filter(
            id__in=ObjectAssignment.objects.filter(
                is_deleted=False,
                customer_id=self.location_id,
                **{F"{object_type}_id__isnull": False},
            ).values(F"{object_type}_id"),
        )

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    def customer_exists(self) -> bool:
        """The customer (location_id) is live and belongs to the organisation (parent_id).

        The permission decorator only checks the organisation in the url, so a customer lookup has to make sure
        the customer is one of that organisation's before listing anything.
        """
        return Customer.objects.filter(
            pk=self.location_id,
            organisation_id=self.parent_id,
            is_deleted=False,
        ).exists()

    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[Any]:
        object_assignment = ObjectAssignment.objects.filter(
            is_deleted=False,
            group_id__in=UserGroup.objects.filter(
                username=request.user,
                is_deleted=False,
            ).values('group_id'),
        )

        # Get all different object results
        # ORDER BY is only allowed on the final compound query, not between unions
        return self._get_objects("project", object_assignment).union(
            self._get_objects("task", object_assignment),
            self._get_objects("requirement", object_assignment),
            all=True,
        ).order_by('title')

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class
