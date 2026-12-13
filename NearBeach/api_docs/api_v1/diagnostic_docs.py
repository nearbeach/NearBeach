"""Swagger/OpenAPI documentation for DiagnosticViewSet (kept apart so the view stays thin)"""
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers

TAGS = ["Administration - Diagnostic"]

_FORBIDDEN = OpenApiResponse(description="Not logged in, or not a superuser")

_FILLED_IN = serializers.DictField(child=serializers.BooleanField())

CONFIGURATION_SERIALIZER = inline_serializer(
    "DiagnosticConfiguration",
    fields={
        "storage": inline_serializer(
            "DiagnosticStorage",
            fields={
                "active": serializers.ChoiceField(choices=["local", "s3", "azure"]),
                "s3": _FILLED_IN,
                "azure": _FILLED_IN,
            },
        ),
        "email": inline_serializer(
            "DiagnosticEmail",
            fields={"backend": serializers.CharField(), "settings": _FILLED_IN},
        ),
        "hosts": inline_serializer(
            "DiagnosticHosts",
            fields={
                "allowed_hosts": serializers.ListField(child=serializers.CharField()),
                "csrf_trusted_origins": serializers.ListField(child=serializers.CharField()),
            },
        ),
        "debug": serializers.BooleanField(),
    },
)

UPLOAD_RESULT_SERIALIZER = inline_serializer(
    "DiagnosticUploadResult",
    fields={
        "ok": serializers.BooleanField(),
        "steps": serializers.ListField(
            child=inline_serializer(
                "DiagnosticUploadStep",
                fields={
                    "name": serializers.ChoiceField(choices=["upload", "download", "compare", "clean_up"]),
                    "ok": serializers.BooleanField(),
                    "detail": serializers.CharField(),
                },
            )
        ),
    },
)

DIAGNOSTIC_SCHEMA = {
    "list": extend_schema(
        tags=TAGS,
        summary="Configuration report",
        description="Superusers only. Secrets (keys, passwords, connection strings) are only reported as filled in "
        "or not - their values are never returned.",
        responses={200: CONFIGURATION_SERIALIZER, 403: _FORBIDDEN},
    ),
    "email_test": extend_schema(
        tags=TAGS,
        summary="Send a test email",
        description="Superusers only. Sends a short email to the signed in user's own address. `detail` of the 200 "
        "is the address it went to.",
        request=None,
        responses={
            200: inline_serializer("DiagnosticEmailSent", fields={"detail": serializers.CharField()}),
            400: OpenApiResponse(description="The user has no email address"),
            403: _FORBIDDEN,
            502: OpenApiResponse(description="The mail server refused it - `detail` says why"),
        },
    ),
    "upload_test": extend_schema(
        tags=TAGS,
        summary="Test the file storage",
        description="Superusers only. Uploads a small file to the configured storage, downloads it, compares it and "
        "removes it again. Always answers 200 - look at `ok` and the steps.",
        request=None,
        responses={200: UPLOAD_RESULT_SERIALIZER, 403: _FORBIDDEN},
    ),
}
