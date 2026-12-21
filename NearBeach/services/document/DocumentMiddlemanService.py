
from rest_framework import status

from NearBeach.serializers.documentation.document_delete_serializer import DocumentDeleteSerializer
from NearBeach.serializers.documentation.document_serializer import DocumentSerializer
from NearBeach.services.abstraction.object_services_abstraction import (
    AuthenticatedRequest,
    ObjectServiceAbstraction,
    ServiceResponse,
)
from NearBeach.services.document.DocumentLinkService import DocumentLinkService
from NearBeach.services.document.DocumentService import DocumentService
from NearBeach.services.document.FolderService import FolderService


class DocumentMiddlemanService(ObjectServiceAbstraction):
    """Middleman Service to help point at the correct document service"""

    def create(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = DocumentSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # The serializer keeps these optional (they depend on the type) - so check them here
        required_field = {"document": "document", "link": "url_location"}.get(
            serializer.validated_data["type"]
        )
        if required_field is not None and required_field not in serializer.validated_data:
            return (
                {required_field: ["This field is required."]},
                status.HTTP_400_BAD_REQUEST,
            )

        # Depending on the type - depends on what we do
        match serializer.validated_data["type"]:
            case "folder":
                folder_service = FolderService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return folder_service.create(request)
            case "link":
                link_service = DocumentLinkService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return link_service.create(request)
            case _:
                document_service = DocumentService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return document_service.create(request)

    def delete(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = DocumentDeleteSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Depending on the type - depends on what we do
        match serializer.validated_data["type"]:
            case "folder":
                folder_service = FolderService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return folder_service.delete(request)
            case "link":
                link_service = DocumentLinkService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return link_service.delete(request)
            case _:
                document_service = DocumentService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return results
                return document_service.delete(request)

    def get_list(self, request: AuthenticatedRequest) -> ServiceResponse:
        raise NotImplementedError  # Method not required in current class

    def update(self, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = DocumentSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        # Depending on the type - depends on what we do
        match serializer.validated_data["type"]:
            case "folder":
                folder_service = FolderService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return data
                return folder_service.update(request)
            case "link":
                link_service = DocumentLinkService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return Data
                return link_service.update(request)
            case _:
                document_service = DocumentService(
                    destination=self.destination,
                    location_id=self.location_id,
                    parent_id=self.parent_id,
                )

                # Return Data
                return document_service.update(request)
