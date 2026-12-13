"""Service for the signed-in user's own profile: name, theme, picture and password"""

import os
from typing import Any, Dict, Optional

from django.conf import settings
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils.text import get_valid_filename
from django.utils.translation import gettext_lazy as _
from rest_framework import status

from NearBeach.models.document.document import Document
from NearBeach.models.document.document_permission import DocumentPermission
from NearBeach.models.user import SettingType, UserProfilePicture, UserSetting
from NearBeach.serializers.profile.profile_serializer import (
    ProfilePasswordSerializer,
    ProfilePictureSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.services.document.file_handler.HandleDocumentPermissions import FILE_HANDLER
from NearBeach.utils.api.revoke_user_tokens import revoke_user_tokens
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.enums.theme_enums import Theme

DESTINATION = "user"

# Profile pictures are shown small, so there is no reason to accept more than this
MAX_PROFILE_PICTURE_BYTES = 2 * 1024 * 1024


def get_user_theme(user: User) -> str:
    """The user's chosen theme - light until they pick one"""
    setting = UserSetting.objects.filter(
        username=user,
        setting_type=SettingType.THEME,
        object_id__isnull=True,
        is_deleted=False,
    ).first()
    theme = (setting.setting_data or {}).get("theme") if setting else None

    return str(theme) if theme in Theme.values else str(Theme.LIGHT)


class ProfileService:
    """Everything a user can do to their own profile. Never takes a user id - always acts on request.user"""

    @staticmethod
    def _get_user(request: AuthenticatedRequest) -> User:
        return (
            User.objects.filter(pk=request.user.pk)
            .annotate(profile_picture=F("userprofilepicture__document__key"))
            .get()
        )

    @classmethod
    def _serialize(cls, request: AuthenticatedRequest) -> Dict[str, Any]:
        user = cls._get_user(request)
        user.theme = get_user_theme(user)  # type: ignore[attr-defined]
        return dict(ProfileSerializer(user).data)

    @classmethod
    def get(cls, request: AuthenticatedRequest) -> ServiceResponse:
        return cls._serialize(request), status.HTTP_200_OK

    @classmethod
    def update(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Change first name, last name and/or theme. The email address is deliberately not editable"""
        serializer = ProfileUpdateSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        data = serializer.validated_data
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            before = AuditService.snapshot(user)
            for field in ("first_name", "last_name"):
                if field in data:
                    setattr(user, field, data[field])
            user.save(update_fields=["first_name", "last_name"])

            changes = AuditService.diff(before, AuditService.snapshot(user), user)
            if "theme" in data:
                old_theme = get_user_theme(user)
                if data["theme"] != old_theme:
                    cls._save_theme(user, data["theme"])
                    changes["theme"] = {"old": old_theme, "new": data["theme"]}
            if changes:
                AuditService.record(
                    request, DESTINATION, user.pk, str(AuditAction.UPDATE), changes, str(_("Profile updated"))
                )

        return cls._serialize(request), status.HTTP_200_OK

    @staticmethod
    def _save_theme(user: User, theme: str) -> None:
        setting, created = UserSetting.objects.get_or_create(
            username=user,
            setting_type=SettingType.THEME,
            object_id=None,
            defaults={"setting_data": {"theme": theme}, "change_user": user, "creation_user": user},
        )
        if not created:
            setting.setting_data = {"theme": theme}
            setting.is_deleted = False
            setting.change_user = user
            setting.save()

    @classmethod
    def change_password(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Needs the current password. Ends API/OAuth tokens, but keeps the user's own session alive"""
        serializer = ProfilePasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        user = request.user
        if not user.check_password(serializer.validated_data["current_password"]):
            return {"current_password": [str(_("Current password is incorrect."))]}, status.HTTP_400_BAD_REQUEST

        new_password = serializer.validated_data["new_password"]
        try:
            validate_password(new_password, user)
        except ValidationError as error:
            return {"new_password": list(error.messages)}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            before = AuditService.snapshot(user)
            user.set_password(new_password)
            user.save(update_fields=["password"])
            revoke_user_tokens(user)
            AuditService.record_update(request, DESTINATION, before, user)

        # Changing the password invalidates every session - re-hash this one so the user stays signed in
        update_session_auth_hash(request._request, user)

        return {}, status.HTTP_200_OK

    @classmethod
    def set_picture(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Replace the profile picture with the uploaded image"""
        serializer = ProfilePictureSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        upload = serializer.validated_data["file"]
        if upload.size > MAX_PROFILE_PICTURE_BYTES:
            return {"file": [str(_("Profile picture is too large."))]}, status.HTTP_400_BAD_REQUEST

        filename = get_valid_filename(os.path.basename(str(upload.name))) or "profile_picture"
        user = request.user

        with transaction.atomic():
            old_key = cls._current_picture_key(user)

            document = Document(change_user=user, creation_user=user, description=filename[:255])
            document.save()
            document.document = f"private/{document.key}/{filename}"
            document.save()
            DocumentPermission.objects.create(
                change_user=user, creation_user=user, document=document, user=user, is_profile_picture=True
            )
            FILE_HANDLER.upload(upload, document, upload)
            document.upload_successfully = True
            document.save()

            UserProfilePicture.objects.update_or_create(
                username=user,
                defaults={"document": document, "change_user": user, "is_deleted": False},
            )
            cls._discard_document(old_key)
            AuditService.record(
                request, DESTINATION, user.pk, str(AuditAction.UPDATE),
                {"profile_picture": {"old": str(old_key) if old_key else None, "new": str(document.key)}},
                str(_("Profile picture changed")),
            )

        return cls._serialize(request), status.HTTP_200_OK

    @classmethod
    def delete_picture(cls, request: AuthenticatedRequest) -> ServiceResponse:
        user = request.user
        with transaction.atomic():
            old_key = cls._current_picture_key(user)
            if old_key is None:
                return {}, status.HTTP_404_NOT_FOUND

            UserProfilePicture.objects.filter(username=user).delete()
            cls._discard_document(old_key)
            AuditService.record(
                request, DESTINATION, user.pk, str(AuditAction.UPDATE),
                {"profile_picture": {"old": str(old_key), "new": None}},
                str(_("Profile picture removed")),
            )

        return cls._serialize(request), status.HTTP_200_OK

    @staticmethod
    def _current_picture_key(user: User) -> Optional[Any]:
        return (
            UserProfilePicture.objects.filter(username=user)
            .values_list("document__key", flat=True)
            .first()
        )

    @staticmethod
    def _discard_document(key: Optional[Any]) -> None:
        """Soft delete the old picture's document and remove its file"""
        if key is None:
            return
        Document.objects.filter(key=key).update(is_deleted=True)
        FILE_HANDLER.delete(key)
