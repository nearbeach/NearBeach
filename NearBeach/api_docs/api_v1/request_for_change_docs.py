"""Swagger/OpenAPI documentation for RequestForChangeViewSet.

Kept apart from the controller so the view stays thin. The view applies it with
`@extend_schema_view(**REQUEST_FOR_CHANGE_SCHEMA)` - keys are the view's method names.

The sub-endpoints (notes, groups, ...) build their `Response` by hand, so drf-spectacular can not
work out what they return - every one is described here with `request=` / `responses=`.
"""
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, OpenApiTypes, extend_schema

from NearBeach.serializers.audit_log_serializer import AuditLogSerializer
from NearBeach.serializers.documentation.document_delete_serializer import DocumentDeleteSerializer
from NearBeach.serializers.documentation.document_serializer import DocumentSerializer
from NearBeach.serializers.documentation.file_system_serializer import FileSystemSerializer
from NearBeach.serializers.group_and_user_serializer import GroupAndUserSerializer
from NearBeach.serializers.group_list_serializer import GroupListSerializer
from NearBeach.serializers.object_data.link_serializer import LinkSerializer
from NearBeach.serializers.object_data.note_serializer import NoteSerializer
from NearBeach.serializers.request_for_change_serializer import (
    RequestForChangeDetailSerializer,
    RequestForChangeGroupApprovalSerializer,
    RequestForChangePatchSerializer,
    RequestForChangeStatusSerializer,
    RequestForChangeSerializer,
)
from NearBeach.serializers.public_link_serializer import PublicLinkSerializer
from NearBeach.serializers.user_list_serializer import UserListSerializer

TAGS = ["RequestForChanges"]

# Errors shared by the endpoints. 403 covers "not logged in" as well as "no permission".
_ERRORS = {
    400: OpenApiResponse(description="Invalid input - field errors, or a message such as 'Object does not exist'"),
    403: OpenApiResponse(description="Not logged in, or no permission for this request_for_change"),
    404: OpenApiResponse(description="RequestForChange not found"),
}


def _path_id(name, description):
    return OpenApiParameter(
        name=name, type=OpenApiTypes.INT, location=OpenApiParameter.PATH, description=description,
    )


def _responses(success, *errors):
    """The success response(s) plus the listed error codes (400, 403 and 404 unless told otherwise)"""
    errors = errors or (400, 403, 404)
    return {**success, **{code: _ERRORS[code] for code in errors}}


def _doc(summary, description=None, **kwargs):
    return extend_schema(tags=TAGS, summary=summary, description=description, **kwargs)


REQUEST_FOR_CHANGE_SCHEMA = {
    "list": _doc(
        "List request_for_changes",
        "Paginated list of request_for_changes the user can see. Filter with `?search=` (title or id).",
        responses={
            **_responses({200: RequestForChangeSerializer(many=True)}, 403),
            404: OpenApiResponse(description="Invalid page number"),
        },
    ),
    "create": _doc(
        "Create a request_for_change",
        "Requires permission level 3 or above. Only `title` and `group_list` are needed - `group_list` must only contain groups "
        "the user belongs to. Everything else is filled out later, before the request_for_change is submitted.",
        responses=_responses({201: RequestForChangeSerializer}, 400, 403),
    ),
    "retrieve": _doc("Get a request_for_change", responses=_responses({200: RequestForChangeDetailSerializer}, 403, 404)),
    "partial_update": _doc(
        "Update a request_for_change",
        "Send only the fields to change. Only a Draft can be edited (the lead can always change). `lead` is a user id of someone in the request_for_change's groups, and `status` is read only (see the submit, approve, reject and status endpoints). Groups and users have their own endpoints, and "
        "`status` is the id of a request_for_change status. The response is the updated request_for_change in this same shape. "
        "`meta_data` is merged into the stored JSON object (JSON Merge Patch): keys you send are added or "
        "updated, keys you leave out are kept, and a key set to `null` is deleted. It must be an object and "
        "the saved result is limited to 64KB.",
        request=RequestForChangePatchSerializer,
        responses=_responses({200: RequestForChangePatchSerializer}),
    ),
    "destroy": _doc(
        "Delete a request_for_change",
        "Soft-deletes the request_for_change. Requires full permission (level 4).",
        responses=_responses({204: None}, 403, 404),
    ),
    "audit": _doc(
        "List the audit history of a request_for_change",
        "Paginated, newest first. Each entry says who made the change and when, and `changes` holds every "
        "field that moved as `{field: {old, new}}`. Requires read permission. Entries are removed after the "
        "configured retention period.",
        responses=_responses({200: AuditLogSerializer(many=True)}, 403, 404),
    ),
    "documents": _doc(
        "List documents and folders of a request_for_change",
        responses=_responses({200: FileSystemSerializer}, 403, 404),
    ),
    "documents_create": _doc(
        "Add a document, folder or link to a request_for_change",
        "`type` decides what is created. `document` needs a `document` file, `link` needs `url_location`.",
        request=DocumentSerializer,
        responses=_responses(
            {
                201: DocumentSerializer,
                413: OpenApiResponse(description="Uploaded file is larger than the maximum upload size"),
            }
        ),
    ),
    "documents_update": _doc(
        "Update a document on a request_for_change",
        parameters=[_path_id("document_pk", "ID of the document")],
        request=DocumentSerializer,
        responses=_responses({200: DocumentSerializer}),
    ),
    "documents_delete": _doc(
        "Delete a document from a request_for_change",
        parameters=[_path_id("document_pk", "ID of the document")],
        request=DocumentDeleteSerializer,
        responses=_responses({204: None}),
    ),
    "groups_list": _doc(
        "List groups of a request_for_change",
        responses=_responses({200: GroupAndUserSerializer}, 403, 404),
    ),
    "groups_list_create": _doc(
        "Add a group to a request_for_change",
        "Returns the updated group and user lists.",
        request=GroupListSerializer,
        responses=_responses({201: GroupAndUserSerializer}),
    ),
    "groups_list_delete": _doc(
        "Remove a group from a request_for_change",
        "The last group of a request_for_change can not be removed. Returns the updated group and user lists.",
        parameters=[_path_id("group_pk", "ID of the group")],
        responses=_responses({200: GroupAndUserSerializer}),
    ),
    "link_list": _doc(
        "List links of a request_for_change",
        responses=_responses({200: LinkSerializer(many=True)}, 403, 404),
    ),
    "link_list_create": _doc(
        "Create a link on a request_for_change",
        request=LinkSerializer,
        responses=_responses({201: LinkSerializer}),
    ),
    "link_list_update": _doc(
        "Update a link on a request_for_change",
        parameters=[_path_id("link_pk", "ID of the link")],
        request=LinkSerializer,
        responses=_responses({200: OpenApiResponse(description="Link updated")}),
    ),
    "link_list_delete": _doc(
        "Delete a link from a request_for_change",
        parameters=[_path_id("link_pk", "ID of the link")],
        responses=_responses({204: None}),
    ),
    "notes": _doc(
        "List notes of a request_for_change",
        responses=_responses({200: NoteSerializer(many=True)}, 403, 404),
    ),
    "notes_create": _doc(
        "Create a note on a request_for_change",
        request=NoteSerializer,
        responses=_responses({201: NoteSerializer}),
    ),
    "notes_update": _doc(
        "Update a note on a request_for_change",
        "Only the author of a note (or a superuser) can change it.",
        parameters=[_path_id("note_pk", "ID of the note")],
        request=NoteSerializer,
        responses=_responses({200: NoteSerializer}),
    ),
    "notes_delete": _doc(
        "Delete a note from a request_for_change",
        "Only the author of a note (or a superuser) can delete it.",
        parameters=[_path_id("note_pk", "ID of the note")],
        responses=_responses({204: None}),
    ),
    "public_link": _doc(
        "List public links of a request_for_change",
        responses=_responses({200: PublicLinkSerializer(many=True)}, 403, 404),
    ),
    "public_link_create": _doc(
        "Create a public link for a request_for_change",
        "No request body - a new, active link is generated.",
        request=None,
        responses=_responses({201: PublicLinkSerializer}, 403, 404),
    ),
    "public_link_update": _doc(
        "Update a public link of a request_for_change",
        parameters=[
            OpenApiParameter(
                name="public_link_pk", type=OpenApiTypes.UUID, location=OpenApiParameter.PATH,
                description="ID of the public link",
            )
        ],
        request=PublicLinkSerializer,
        responses=_responses({200: PublicLinkSerializer}),
    ),
    "public_link_delete": _doc(
        "Delete a public link of a request_for_change",
        parameters=[
            OpenApiParameter(
                name="public_link_pk", type=OpenApiTypes.UUID, location=OpenApiParameter.PATH,
                description="ID of the public link",
            )
        ],
        responses=_responses({204: None}),
    ),
    "approvals": _doc(
        "List the group approvals of a request_for_change",
        "One row per group assigned when the request_for_change was submitted. `can_approve` is true when the "
        "signed in user leads the group and its approval is still waiting.",
        responses=_responses({200: RequestForChangeGroupApprovalSerializer(many=True)}, 403, 404),
    ),
    "approve": _doc(
        "Approve a request_for_change as a group leader",
        "Approves for every group the user leads on this request_for_change. Once no group is waiting the "
        "request_for_change (and its change tasks) become Approved. 403 when the user leads none of the waiting groups.",
        request=None,
        responses=_responses({200: RequestForChangeStatusSerializer}, 400, 403, 404),
    ),
    "reject": _doc(
        "Reject a request_for_change as a group leader",
        "Rejects the whole request_for_change. 403 when the user leads none of the waiting groups.",
        request=None,
        responses=_responses({200: RequestForChangeStatusSerializer}, 400, 403, 404),
    ),
    "change_status": _doc(
        "Move a request_for_change through its life cycle",
        "Allowed moves: Waiting/Rejected -> Draft, Approved -> Started, Started -> Paused / Ready for QA / "
        "Finished / Failed, Paused -> Started / Failed, Ready for QA -> Started / Finished / Failed. Submitting, "
        "approving and rejecting have their own endpoints. Requires edit permission (level 2).",
        request=RequestForChangeStatusSerializer,
        responses=_responses({200: RequestForChangeStatusSerializer}),
    ),
    "submit": _doc(
        "Submit a draft request_for_change for approval",
        "Every field needed by the approvers (description, type, lead, the three dates, risk and impact analysis, "
        "implementation, backout and test plans) has to be filled out - a 400 lists the missing ones. Creates one "
        "approval per group; groups without a group leader approve themselves. Requires edit permission (level 2).",
        request=None,
        responses=_responses({200: RequestForChangeStatusSerializer}),
    ),
    "users_list_create": _doc(
        "Add a user to a request_for_change",
        request=UserListSerializer,
        responses=_responses({201: OpenApiResponse(description="User added")}),
    ),
    "users_list_delete": _doc(
        "Remove a user from a request_for_change",
        parameters=[_path_id("user_pk", "ID of the user")],
        responses=_responses({204: None}),
    ),
}
