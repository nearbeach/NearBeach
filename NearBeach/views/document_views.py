import shutil
import mimetypes

from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core import serializers
from django.conf import settings
from django.http import (
    HttpResponse,
    HttpResponseRedirect,
    HttpResponseBadRequest,
    Http404,
    FileResponse,
    JsonResponse,
)
from django.db.models import Q
from django.views.decorators.http import require_http_methods
from django.core.serializers.json import DjangoJSONEncoder
from django.shortcuts import get_object_or_404

from NearBeach.views.tools.internal_functions import (
    set_object_from_destination,
    get_object_from_destination,
)
from NearBeach.decorators.check_user_permissions.object_permissions import check_user_generic_permissions
from ..forms import (
    AddFolderForm,
    Folder,
    AddLinkForm,
    Document,
    DocumentRemoveForm,
    DocumentUploadForm,
    RequirementItem, FolderRemoveForm, DocumentUpdateForm, FolderUpdateForm,
)
from ..models import DocumentPermission, UserGroup, ObjectAssignment, UserProfilePicture
from azure.storage.blob import BlobServiceClient
from django.utils import timezone

import boto3
import json
from pathlib import Path
from botocore.config import Config


# Internal function
def connect_check_client_s3(boto_init_values):
    config = Config(
        connect_timeout=4,
        retries=dict(
            max_attempts=1,
        )
    )
    boto_init_values.update(
        config=config
    )
    client = boto3.client("s3", **boto_init_values)

    # Check to see if the connection works
    try:
        client.list_buckets()
    except Exception as e:
        print(F"An issue has occurred trying to connect to the S3 bucket. Please see the following errors - {e}")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_add_folder(request, destination, location_id, *args, **kwargs):
    """
    This will add a folder to the user's destination and location_id
    :param request:
    :param destination:
    :param location_id:
    :return:
    """
    # Check users PERMISSION - NEED TO ADD

    # Obtain the data and verify against the form
    form = AddFolderForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # Save the form information
    folder_submit = Folder(
        change_user=request.user,
        folder_description=form.cleaned_data["folder_description"],
        parent_folder=form.cleaned_data["parent_folder"],
    )
    folder_submit = set_object_from_destination(folder_submit, destination, location_id)
    folder_submit.save()

    # Return the data back
    folder_results = Folder.objects.filter(folder_id=folder_submit.folder_id)

    return HttpResponse(
        serializers.serialize("json", folder_results), content_type="application/json"
    )


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_add_link(request, destination, location_id, *args, **kwargs):
    """
    Will add a link to the document
    :param request:
    :param destination:
    :param location_id:
    :return:
    """
    # Get the form data
    form = AddLinkForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # Save the document link
    document_submit = Document(
        change_user=request.user,
        document_description=form.cleaned_data["document_description"],
        document_url_location=form.cleaned_data["document_url_location"],
        document_upload_successfully=True,
    )
    document_submit.save()

    # Save the document permissions
    document_permission_submit = DocumentPermission(
        change_user=request.user,
        document_key=document_submit,
        folder=form.cleaned_data["parent_folder"],
    )
    document_permission_submit = set_object_from_destination(
        document_permission_submit, destination, location_id
    )
    document_permission_submit.save()

    # Get current document results to send back
    document_results = DocumentPermission.objects.filter(
        is_deleted=False,
        document_key=document_submit,
    ).values(
        "document_key_id",
        "document_key__document_description",
        "document_key__document_url_location",
        "document_key__document",
        "folder",
    )

    # Send back json data
    json_results = json.dumps(list(document_results), cls=DjangoJSONEncoder)

    return HttpResponse(json_results, content_type="application/json")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(1, "document")
def document_list_files(request, destination, location_id, *args, **kwargs):
    """
    Get the documents that are associated with the destination and location id

    Method
    ~~~~~~
    1. Get all the document permissions connected to the destination and location
    2. Get the document information from this
    :param request:
    :param destination:
    :param location_id:
    :return:
    """
    document_permission_results = DocumentPermission.objects.filter(
        is_deleted=False,
        document_key__document_upload_successfully=True,
        is_profile_picture=False,
    ).values(
        "document_key_id",
        "document_key__document_description",
        "document_key__document_url_location",
        "document_key__document",
        "folder",
    )

    # Limit to the required destination and location id
    document_permission_results = get_object_from_destination(
        document_permission_results, destination, location_id
    )

    # Send back json data
    json_results = json.dumps(list(document_permission_results), cls=DjangoJSONEncoder)

    return HttpResponse(json_results, content_type="application/json")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(1, "document")
def document_list_folders(request, destination, location_id, *args, **kwargs):
    """
    Get the folders that are associated with the destination and location id

    Method
    ~~~~~~
    1. Get all the document permissions connected to the destination and location
    2. Get the folder information from this

    :param request:
    :param destination:
    :param location_id:
    :return:
    """
    # Get the document information
    folder_results = Folder.objects.filter(
        is_deleted=False,
    )
    folder_results = get_object_from_destination(
        folder_results, destination, location_id
    )

    return HttpResponse(
        serializers.serialize("json", folder_results), content_type="application/json"
    )


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_remove(request, destination, location_id, *args, **kwargs):
    # Get form data
    form = DocumentRemoveForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # Get document from the form
    document_update = form.cleaned_data["document_key"]
    document_update.is_deleted = True
    document_update.date_modified=timezone.now()
    document_update.save()

    document_permission_update = DocumentPermission.objects.get(
        document_key = document_update.document_key,
        **{F"{destination}_id": location_id},
    )
    document_permission_update.is_deleted = True
    document_permission_update.date_modified=timezone.now()
    document_permission_update.save()

    return HttpResponse("")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_remove_folder(request, destination, location_id, *args, **kwargs):
    # Get form data
    form = FolderRemoveForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # Getting folder update
    folder_update = form.cleaned_data["folder_id"]

    # Check the destination and location id match within the folder :)
    check_object = getattr(folder_update, destination, 0)
    check_id = getattr(check_object, "pk", 0)
    if int(check_id) != int(location_id):
        return HttpResponseBadRequest("Mismatch of data")

    # Get folder from the from
    folder_update.is_deleted = True
    folder_update.save()

    return HttpResponse("")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_update_document(request, destination, location_id, *args, **kwargs):
    form = DocumentUpdateForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    DocumentPermission.objects.filter(
        document_key=form.cleaned_data["document_key"],
        **{destination: location_id},
    ).update(
        folder=form.cleaned_data["parent_folder"],
    )

    return HttpResponse("")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_update_folder(request, destination, location_id, *args, **kwargs):
    form = FolderUpdateForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    moving_folder = form.cleaned_data["moving_folder"]

    Folder.objects.filter(
        folder_id=moving_folder.folder_id,
        **{destination: location_id},
    ).update(
        parent_folder=form.cleaned_data["parent_folder"],
    )

    return HttpResponse("")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
@check_user_generic_permissions(2, "document")
def document_upload(request, destination, location_id, *args, **kwargs):
    """
    The following function will deal with the uploaded document. It will first;
    1. Check user's permission
    2. Place the request.POST values into a form for validation
    3. Create a new row in document and store the relevant data inside
    4. Create a new row in document permission and assign it to the appropriate object
    5. Send back the document information in JSON format
    :param request:
    :param destination: the object in question
    :param location_id: The location of the object
    :return:
    """
    form = DocumentUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # Get the document description - if blank we use the file name
    document_description = form.cleaned_data["document_description"]
    file = form.cleaned_data["document"]

    # Check file size upload
    if file.size > settings.MAX_FILE_SIZE_UPLOAD:
        return HttpResponseBadRequest("File size too large")

    if document_description == "":
        # Replace the document description with the file name
        document_description = str(file)

    # Upload the document
    _, document_results = handle_document_permissions(
        request,
        request.FILES["document"],
        file,
        document_description,
        destination,
        location_id,
        form.cleaned_data["parent_folder"],
    )

    # Send back json data
    json_results = json.dumps(list(document_results), cls=DjangoJSONEncoder)

    return HttpResponse(json_results, content_type="application/json")


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
def get_max_upload(request):
    """
    This function will query the settings file for the variable "max_upload_size".
    If it does not exist it will send back
    a simple 0. If it does exist it will send back itself
    :param request:
    :return:
    """
    if hasattr(settings, "MAX_UPLOAD_SIZE"):
        max_upload_size = {"max_upload_size": settings.MAX_UPLOAD_SIZE}
    else:
        max_upload_size = {"max_upload_size": 0}

    return JsonResponse(max_upload_size)


@login_required(login_url="login", redirect_field_name="")
def private_download_file(request, document_key):
    """
    The following function will check;
    1. The user's permission to the document
    2. If the document exists

    From there it will use X-Sendfile to send the document.
    :param request:
    :param document_key:
    :return:
    """
    # Extract the user groups the user is associated with
    user_group_results = UserGroup.objects.filter(
        is_deleted=False,
        username=request.user,
    )

    # Extract the permissions the document is associated with
    document_permission_results = DocumentPermission.objects.filter(
        is_deleted=False,
        document_key=document_key,
    )

    # Consolidate at the object assignment
    object_assignment_results = ObjectAssignment.objects.filter(
        Q(
            is_deleted=False,
            # JOIN IN USER GROUPS
            group_id__in=user_group_results.values("group_id"),
        )
        & Q(
            # One of these conditions have to be met
            # Q(
            #     # If the document is uploaded against a customer
            #     customer__isnull=False,
            # )
            # | Q(
            #     # If the document is uploaded against an organisation
            #     organisation__isnull=False,
            # )
            Q(
                # Kanban board
                kanban_board__isnull=False,
                kanban_board_id__in=document_permission_results.values("kanban_card__kanban_board_id"),
            )
            | Q(
                # Project Links
                project__isnull=False,
                project_id__in=document_permission_results.values("project_id"),
            )
            | Q(
                # Task links
                task__isnull=False,
                task_id__in=document_permission_results.values("task_id"),
            )
            | Q(
                # Requirement
                requirement__isnull=False,
                requirement_id__in=document_permission_results.values("requirement_id"),
            )
            | Q(
                # Requirement Item
                # Have to use the requirement item's requirement as permissions are not on the item
                requirement_id__in=RequirementItem.objects.filter(
                    is_deleted=False,
                    requirement_item_id__in=document_permission_results.values(
                        "requirement_item_id"
                    ),
                    requirement_item_id__isnull=False,
                ).values("requirement_id")
            )
            | Q(
                # Request for change
                request_for_change__isnull=False,
                request_for_change_id__in=document_permission_results.values(
                    "request_for_change_id"
                ),
            )
        )
    )

    profile_picture_permission = document_permission_results.filter(
        Q(
            is_profile_picture=True,
        )
        & (
            Q(customer__isnull=False)
            | Q(organisation__isnull=False)
        )
    )

    # Non profile picture customer / organisation documents are gated by the
    # user's global customer / organisation permission, matching the rule the
    # document list and upload views enforce. Without the relevant permission
    # the document must not be served.
    customer_document_permission = (
        document_permission_results.filter(
            is_profile_picture=False,
            customer__isnull=False,
        ).exists()
        and user_group_results.filter(
            permission_set__customer__gte=1,
        ).exists()
    )

    organisation_document_permission = (
        document_permission_results.filter(
            is_profile_picture=False,
            organisation__isnull=False,
        ).exists()
        and user_group_results.filter(
            permission_set__organisation__gte=1,
        ).exists()
    )

    new_object_picture = document_permission_results.filter(
        # If everything is empty EXCEPT the UUID new object column
        new_object__isnull=False,
        project_id__isnull=True,
        request_for_change_id__isnull=True,
        requirement_id__isnull=True,
        requirement_item_id__isnull=True,
        task_id__isnull=True,
        kanban_card_id__isnull=True,
    )

    user_profile_picture = UserProfilePicture.objects.filter(
        document=document_key,
        is_deleted=False,
    )

    # If the object_assignment_results.count() == 0, then user does not have permissions
    if (
        object_assignment_results.count() == 0
        and profile_picture_permission.count() == 0
        and user_profile_picture.count() == 0
        and new_object_picture.count() == 0
        and customer_document_permission is False
        and organisation_document_permission is False
        and request.user.is_superuser is False
    ):
        raise Http404

    # Get Document information
    document_results = get_object_or_404(Document, document_key=document_key)

    # If not a document but a URL
    if document_results.document_url_location:
        return HttpResponseRedirect(document_results.document_url_location)

    return FILE_HANDLER.fetch(document_results)


# Internal Function
def handle_document_permissions(
    request, upload, file, document_description, destination, location_id, parent_folder=0, is_profile_picture=False,
):
    """
    The function that handles the document permission - i.e. if user has access to the
    document then it'll send it to the user. Otherwise it will send a 404 not found.
    Please note - we don't use permission denied here to hopefully trip people up
    """
    document_submit = Document(
        change_user=request.user,
        document_description=document_description,
    )
    document_submit.save()

    # Add the document location
    document_submit.document = f"private/{document_submit.document_key}/{file}"
    document_submit.save()

    # Add the document permission row
    document_permission_submit = DocumentPermission(
        change_user=request.user,
        document_key=document_submit,
        is_profile_picture=is_profile_picture,
    )

    """
    If the destination value is "new_object", we'll add the location_id (which contains the UUID) to the "new_object" 
    field. Otherwise we'll add the foreign key of the destination/location_id to the appropriate field.
    """
    if destination == "new_object":
        document_permission_submit.new_object = location_id
    else:
        document_permission_submit = set_object_from_destination(
            document_permission_submit, destination, location_id
        )

    # Apply the parent folder if required
    if parent_folder != 0:
        document_permission_submit.folder = parent_folder


    # Save document permission
    document_permission_submit.save()

    # Get current document results to send back
    document_results = DocumentPermission.objects.filter(
        is_deleted=False,
        document_key=document_submit,
    ).values(
        "document_key_id",
        "document_key__document_description",
        "document_key__document_url_location",
        "document_key__document",
        "folder",
    )

    FILE_HANDLER.upload(upload, document_submit, file)

    document_submit.document_upload_successfully = True
    document_submit.save()

    return document_submit, document_results


class FileHandler:

    @staticmethod
    def upload(_, upload_document, document_results, file):
        return NotImplemented

    @staticmethod
    def fetch(_, document_results):
        return NotImplemented


class LocalFileHandler(FileHandler):
    def __init__(self, local_settings):
        self.root = Path(local_settings.PRIVATE_MEDIA_ROOT)

    def fetch(self, document_results):
        # Normal setup - find document on server and serve
        # Get the Document path information
        file = self.root / str(document_results.document)

        # Only serve known-safe raster images inline on the NearBeach origin.
        # Everything else is forced to download so that an uploaded HTML or
        # SVG file cannot execute JavaScript in the viewer's session.
        content_type, _ = mimetypes.guess_type(str(file))
        as_attachment = content_type not in {
            "image/png",
            "image/jpeg",
            "image/gif",
            "image/webp",
        }
        response = FileResponse(
            open(file, 'rb'),
            as_attachment=as_attachment,
            filename=document_results.document_description if as_attachment else None,
        )

        if not as_attachment:
            response["Content-Type"] = content_type
        response["X-Content-Type-Options"] = "nosniff"
        return response

    def upload(self, upload_document, document_results, file):
        """
        This function will upload the file and store it in the private folder destination under a subfolder that
        contains the same document_key value.
        :param upload_document: The FILE itself - to be uploaded
        :param document_results: The document_results - with variables we require
        :return:
        """
        # Make the directory we want to save the file in. The directory will have the document_key
        file_permissions = 0o755  # Look at these permissions later
        storage_location = self.root / str(document_results.document)
        storage_location.parent.mkdir(mode=file_permissions, exist_ok=True)

        # Save the upload document in the location
        with open(storage_location, "wb+") as destination:
            for chunk in upload_document.chunks():
                destination.write(chunk)

    def delete(self, document_key_id):
        storage_location = self.root / "private" / str(document_key_id)
        shutil.rmtree(storage_location, ignore_errors=True)


class S3FileHandler(FileHandler):
    def __init__(self, local_settings):
        boto_init_values = {
            "aws_access_key_id": local_settings.AWS_ACCESS_KEY_ID,
            "aws_secret_access_key": local_settings.AWS_SECRET_ACCESS_KEY,
        }
        if getattr(local_settings, "AWS_S3_ENDPOINT_URL", None):
            # Assume the person is using minio  so defualts are the values
            # which will allow for connection to minio
            boto_init_values.update(
                endpoint_url=local_settings.AWS_S3_ENDPOINT_URL,
                aws_session_token=getattr(local_settings, "AWS_S3_SESSION_TOKEN", None),
                config=getattr(
                    local_settings,
                    "AWS_CONFIG",
                    boto3.session.Config(signature_version='s3v4'),
                ),
                verify=getattr(local_settings, "AWS_VERIFY_TLS", True),
                **getattr(local_settings, "AWS_INIT_VALUES", {})
            )
            # Log any issues for the user
            connect_check_client_s3(boto_init_values)

        self._s3 = boto3.client("s3",   **boto_init_values)
        self._bucket = local_settings.AWS_STORAGE_BUCKET_NAME

    def delete(self, document_key_id):
        # Use boto3 to delete
        objects_to_delete = self._s3.list_objects(
            Bucket=self._bucket,
            Prefix=F"private/{document_key_id}"
        )

        delete_keys = {
            'Objects': [
                {'Key': k} for k in [obj['Key'] for obj in objects_to_delete.get('Contents', [])]
            ]
        }

        self._s3.delete_objects(
            Bucket=self._bucket,
            Delete=delete_keys
        )

    def fetch(self, document_results):
        # Use boto3 to download
        response = self._s3.get_object(
            Bucket=self._bucket,
            Key=str(document_results.document),
        )
        return FileResponse(
            response["Body"],
            as_attachment=True,
            filename=document_results.document_description,
        )

    def upload(self, upload_document, document_results, file):
        # Use boto to upload the file
        # Upload a new file
        self._s3.upload_fileobj(
            file,
            self._bucket,
            str(document_results.document),
        )


class AzureFileHanlder(FileHandler):
    def __init__(self, local_settings):
        # Create the BlobServiceClient object
        self._sevice_client = BlobServiceClient.from_connection_string(
            local_settings.AZURE_STORAGE_CONNECTION_STRING
        )
        self._client_name = local_settings.AZURE_STORAGE_CONTAINER_NAME

    def fetch(self, document_results):
        # Get container
        container_client = self._sevice_client.get_container_client(
            container=self._client_name
        )
        # Setup the file to send
        file_to_send = ContentFile(
            container_client.download_blob(
                str(document_results.document)
            ).readall()
        )
        # Return file
        return FileResponse(
            file_to_send,
            as_attachment=True,
            filename=document_results.document_description,
        )

    def upload(self, upload_document, document_results, file):
        # Create the blob client using the private file path name as the name for the blob
        blob_client = self._sevice_client.get_blob_client(
            container=self._client_name,
            blob=str(document_results.document),
        )
        # Upload the created file
        blob_client.upload_blob(file)

    def delete(self, document_key_id):
        container_client = self._sevice_client.get_container_client(
            container=self._client_name
        )

        blob_list = container_client.list_blobs(
            name_starts_with=F"private/{document_key_id}"
        )

        for blob in blob_list:
            blob_client = self._sevice_client.get_blob_client(
                container=self._client_name,
                blob=blob.name
            )
            blob_client.delete_blob()


def get_file_handler(local_settings):
    # Handle the document upload
    if getattr(local_settings, "AWS_ACCESS_KEY_ID", None):
        return S3FileHandler(local_settings)
    if getattr(local_settings, "AZURE_STORAGE_CONNECTION_STRING", None):
        return AzureFileHanlder(local_settings)
    return LocalFileHandler(local_settings)


@require_http_methods(["POST"])
@login_required(login_url="login", redirect_field_name="")
def new_object_upload(request):
    """
    Handles file uploads from new objects. New objects do not have a destination or location. So we pass through a uuid
    to track the document we are uploading.
    """
    form = DocumentUploadForm(request.POST, request.FILES)
    if not form.is_valid():
        return HttpResponseBadRequest(form.errors)

    # There will be no document description, as the user is uploading the file into the TinyMce WYSIWYG
    file = form.cleaned_data["document"]
    document_description = str(file)

    # Upload the document
    _, document_results = handle_document_permissions(
        request,
        request.FILES["document"],
        file,
        document_description,
        "new_object",
        form.cleaned_data["uuid"],
        form.cleaned_data["parent_folder"],
    )

    # Send back json data
    json_results = json.dumps(list(document_results), cls=DjangoJSONEncoder)

    return HttpResponse(json_results, content_type="application/json")


# Internal function
def transfer_new_object_uploads(destination, location_id, uuid):
    """
    An Internal function that will add the new destination/location_id to an already uploaded document(s) which match
    the supplied UUID. Thus removing the lack of permissions around the document.
    """
    DocumentPermission.objects.filter(
        is_deleted=False,
        new_object=uuid,
    ).update(
        **{destination: location_id},
    )


FILE_HANDLER = get_file_handler(settings)
