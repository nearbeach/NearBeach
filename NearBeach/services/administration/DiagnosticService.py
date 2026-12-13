"""Service for the administration diagnostics - what is configured, and do email and file storage actually work

Nothing here ever returns a secret. Settings that hold one (keys, passwords, connection strings) are reported only as
"filled in" or not.
"""
import logging
import uuid
from typing import Any, Dict, List, cast

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail import send_mail
from rest_framework import status

from NearBeach.models.document.document import Document
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.services.document.file_handler.GetFileHandler import get_storage_name
from NearBeach.services.document.file_handler.HandleDocumentPermissions import FILE_HANDLER

logger = logging.getLogger(__name__)

# Settings whose value is only ever reported as "filled in"
S3_FIELDS = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_S3_ENDPOINT_URL", "AWS_STORAGE_BUCKET_NAME")
AZURE_FIELDS = ("AZURE_STORAGE_CONNECTION_STRING", "AZURE_STORAGE_CONTAINER_NAME")
EMAIL_FIELDS = ("EMAIL_HOST", "EMAIL_PORT", "EMAIL_HOST_USER", "EMAIL_HOST_PASSWORD", "DEFAULT_FROM_EMAIL")

UPLOAD_DESCRIPTION = "NearBeach diagnostic upload test"


def _filled_in(names: tuple[str, ...]) -> Dict[str, bool]:
    return {name: bool(getattr(settings, name, None)) for name in names}


def _step(name: str, passed: bool, detail: str = "") -> Dict[str, Any]:
    return {"name": name, "ok": passed, "detail": detail}


class DiagnosticService:
    """Report the configuration and run the email and storage checks"""

    @staticmethod
    def get_configuration() -> ServiceResponse:
        return {
            "storage": {
                "active": get_storage_name(settings),
                "s3": _filled_in(S3_FIELDS),
                "azure": _filled_in(AZURE_FIELDS),
            },
            "email": {
                "backend": str(getattr(settings, "EMAIL_BACKEND", "")),
                "settings": _filled_in(EMAIL_FIELDS),
            },
            "hosts": {
                "allowed_hosts": [str(host) for host in getattr(settings, "ALLOWED_HOSTS", [])],
                "csrf_trusted_origins": [str(origin) for origin in getattr(settings, "CSRF_TRUSTED_ORIGINS", [])],
            },
            "debug": bool(getattr(settings, "DEBUG", False)),
        }, status.HTTP_200_OK

    @staticmethod
    def send_test_email(request: AuthenticatedRequest) -> ServiceResponse:
        """Send a short email to the user asking - a person has to look in their inbox to know it arrived"""
        recipient = request.user.email
        if not recipient:
            return {"detail": "Your account has no email address, so there is nowhere to send the test."}, status.HTTP_400_BAD_REQUEST

        try:
            send_mail(
                "NearBeach diagnostic test email",
                "Please ignore - this email was sent from the NearBeach diagnostic page.",
                getattr(settings, "DEFAULT_FROM_EMAIL", None),
                [recipient],
                fail_silently=False,
            )
        except Exception as error:  # noqa: BLE001 - whatever the mail backend raises is the answer
            logger.warning("Diagnostic test email failed: %s", error)
            return {"detail": f"Could not send the email: {error}"}, status.HTTP_502_BAD_GATEWAY

        return {"detail": recipient}, status.HTTP_200_OK

    @staticmethod
    def run_upload_test(request: AuthenticatedRequest) -> ServiceResponse:
        """
        Put a small file in the file storage, read it back, compare it, and tidy up - the same handler real
        documents use. Always answers 200: a failing step is the finding, not an error in the request.
        """
        content = str(uuid.uuid4()).encode()
        steps: List[Dict[str, Any]] = []

        # The file handlers work from a Document row, which is removed again at the end
        document = Document(change_user=request.user, creation_user=request.user, description=UPLOAD_DESCRIPTION)
        document.save()
        document.document = f"private/{document.key}/diagnostic-upload-test.txt"
        document.save()

        try:
            try:
                upload = SimpleUploadedFile("diagnostic-upload-test.txt", content, content_type="text/plain")
                FILE_HANDLER.upload(upload, document, cast(Any, ContentFile(content, name="diagnostic-upload-test.txt")))
                steps.append(_step("upload", True))
            except Exception as error:  # noqa: BLE001 - the storage's own error is the diagnosis
                logger.warning("Diagnostic upload failed: %s", error)
                steps.append(_step("upload", False, str(error)))
                return {"ok": False, "steps": steps}, status.HTTP_200_OK

            try:
                response = FILE_HANDLER.fetch(document)
                fetched = b"".join(cast(Any, response).streaming_content)
                steps.append(_step("download", True))
                steps.append(_step(
                    "compare",
                    fetched == content,
                    "" if fetched == content else "The file that came back is not the file that went in.",
                ))
            except Exception as error:  # noqa: BLE001
                logger.warning("Diagnostic download failed: %s", error)
                steps.append(_step("download", False, str(error) or type(error).__name__))
        finally:
            steps.append(DiagnosticService._clean_up(document))

        return {"ok": all(step["ok"] for step in steps), "steps": steps}, status.HTTP_200_OK

    @staticmethod
    def _clean_up(document: Document) -> Dict[str, Any]:
        """Remove the stored file and the throwaway row. Not user data, so the row is really deleted"""
        try:
            FILE_HANDLER.delete(document.key)
            passed, detail = True, ""
        except Exception as error:  # noqa: BLE001
            logger.warning("Diagnostic clean up failed: %s", error)
            passed, detail = False, str(error)

        Document.objects.filter(pk=document.key).delete()

        return _step("clean_up", passed, detail)
