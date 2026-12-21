from django.db import transaction
from django.db.models import QuerySet, Q
from django.utils import timezone
from rest_framework import status

from NearBeach.models.customer import Customer
from NearBeach.serializers.customer_serializer import CustomerSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectId,
    ObjectServiceAbstraction,
    ServiceResponse,
)


class CustomerService(ObjectServiceAbstraction):
    """Service to help create, read, update, and delete customer objects"""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = CustomerSerializer(
            data=request.data,
            context={"request": request}
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            customer_submit = serializer.save(
                change_user=request.user,
                organisation_id=self.parent_id,
            )
            AuditService.record_create(request, "customer", customer_submit)

        serializer = CustomerSerializer(customer_submit)

        return serializer.data, status.HTTP_201_CREATED

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        """Method to delete a customer"""
        customer = Customer.objects.filter(
            pk=self.location_id,
            organisation_id=self.parent_id,
            is_deleted=False,
        )
        if not customer.exists():
            return "Customer does not exist", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            customer.update(
                is_deleted=True,
                change_user=request.user,
                date_modified=timezone.now(),
            )
            AuditService.record_delete(request, "customer", self.location_id)

        return {}, status.HTTP_204_NO_CONTENT

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    def get_object_list(self, request: AuthenticatedRequest) -> QuerySet[Customer]:
        customer_results = (Customer.objects.filter(
            is_deleted=False,
            organisation_id=self.parent_id,
        ).select_related(
            "title"
        ).order_by(
            "last_name",
            "first_name",
            "pk",
        ))

        # Filter by search parameter in the query string
        search = request.query_params.get("search", None)
        if search:
            customer_results = customer_results.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(id=int(search) if search.isdigit() else None)
            )

        return customer_results

    def retrieve(self) -> ServiceResponse:
        customer = Customer.objects.filter(
            is_deleted=False,
            pk=self.location_id,
            organisation_id=self.parent_id,
        ).first()

        if customer is None:
            return "Customer does not exist", status.HTTP_404_NOT_FOUND

        # Serialize the data
        serializer = CustomerSerializer(
            customer,
            many=False
        )

        return serializer.data, status.HTTP_200_OK

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        customer = Customer.objects.filter(
            pk=self.location_id,
            is_deleted=False,
            organisation_id=self.parent_id,
        ).first()
        if customer is None:
            return "Customer does not exist", status.HTTP_404_NOT_FOUND

        # Prepare serializer for update
        serializer = CustomerSerializer(
            customer,
            data=request.data,
            partial=True,
            context={"request": request}
        )
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Apply updates
        before = AuditService.snapshot(customer)
        with transaction.atomic():
            serializer.save(change_user=request.user)
            AuditService.record_update(request, "customer", before, customer)

        # Return results
        return serializer.data, status.HTTP_200_OK
