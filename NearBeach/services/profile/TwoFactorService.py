"""Service for managing the signed-in user's own two-factor authentication devices"""

import base64
import io
from typing import Any, Dict

import qrcode  # type: ignore[import-untyped]
import qrcode.image.svg  # type: ignore[import-untyped]
from django.contrib.auth.models import User
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django_otp.plugins.otp_email.models import EmailDevice
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice
from rest_framework import status

from NearBeach.serializers.profile.profile_serializer import (
    ProfileCurrentPasswordSerializer,
    ProfileTwoFactorCodeSerializer,
    ProfileTwoFactorDisableSerializer,
)
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.utils.enums.audit_enums import AuditAction

DESTINATION = "user"
DEVICE_NAME = "NearBeach"
RECOVERY_DEVICE_NAME = "NearBeach recovery codes"
RECOVERY_CODE_COUNT = 10


class TwoFactorService:
    """TOTP authenticator app, email codes and recovery codes. Always acts on request.user"""

    @staticmethod
    def _audit(request: AuthenticatedRequest, summary: str, old: Any, new: Any) -> None:
        # Never log secrets or codes - only which methods are switched on
        AuditService.record(
            request, DESTINATION, request.user.pk, str(AuditAction.UPDATE),
            {"two_factor": {"old": old, "new": new}}, summary,
        )

    @staticmethod
    def _methods(user: User) -> list[str]:
        methods = []
        if TOTPDevice.objects.filter(user=user, confirmed=True).exists():
            methods.append("totp")
        if EmailDevice.objects.filter(user=user, confirmed=True).exists():
            methods.append("email")
        return methods

    @staticmethod
    def _password_is_wrong(request: AuthenticatedRequest) -> bool:
        serializer = ProfileCurrentPasswordSerializer(data=request.data)
        return not (serializer.is_valid() and request.user.check_password(serializer.validated_data["current_password"]))

    @classmethod
    def get_status(cls, request: AuthenticatedRequest) -> ServiceResponse:
        user = request.user
        data: Dict[str, Any] = {
            "methods": cls._methods(user),
            "email": user.email,
            "recovery_codes_remaining": StaticToken.objects.filter(
                device__user=user, device__name=RECOVERY_DEVICE_NAME
            ).count(),
        }
        return data, status.HTTP_200_OK

    @staticmethod
    def _qr_data_uri(content: str) -> str:
        """The QR code as an SVG image the page can show in an <img> - made here so no secret goes to a third party"""
        image = qrcode.make(content, image_factory=qrcode.image.svg.SvgPathImage)
        buffer = io.BytesIO()
        image.save(buffer)
        return "data:image/svg+xml;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")

    @classmethod
    def totp_begin(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Create an unconfirmed authenticator device - the client shows the QR code from `config_url`"""
        user = request.user
        if TOTPDevice.objects.filter(user=user, confirmed=True).exists():
            return {"detail": str(_("Authenticator app is already set up."))}, status.HTTP_409_CONFLICT

        TOTPDevice.objects.filter(user=user, confirmed=False).delete()
        device = TOTPDevice.objects.create(user=user, name=DEVICE_NAME, confirmed=False)
        return {
            "config_url": device.config_url,
            "qr_code": cls._qr_data_uri(device.config_url),
            "secret": base64.b32encode(device.bin_key).decode("ascii"),
        }, status.HTTP_201_CREATED

    @classmethod
    def totp_confirm(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = ProfileTwoFactorCodeSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        device = TOTPDevice.objects.filter(user=request.user, confirmed=False).first()
        if device is None:
            return {"detail": str(_("Start set-up first."))}, status.HTTP_404_NOT_FOUND
        if not device.verify_token(serializer.validated_data["code"]):
            return {"code": [str(_("That code is not correct."))]}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            before = cls._methods(request.user)
            device.confirmed = True
            device.save()
            cls._audit(request, str(_("Authenticator app enabled")), before, cls._methods(request.user))
        return cls.get_status(request)

    @classmethod
    def email_begin(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Send a code to the account's email address. The address itself can not be chosen here"""
        user = request.user
        if not user.email:
            return {"detail": str(_("Your account has no email address."))}, status.HTTP_400_BAD_REQUEST
        if EmailDevice.objects.filter(user=user, confirmed=True).exists():
            return {"detail": str(_("Email codes are already set up."))}, status.HTTP_409_CONFLICT

        EmailDevice.objects.filter(user=user, confirmed=False).delete()
        device = EmailDevice.objects.create(user=user, name=DEVICE_NAME, email=user.email, confirmed=False)
        device.generate_challenge()
        return {}, status.HTTP_201_CREATED

    @classmethod
    def email_confirm(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = ProfileTwoFactorCodeSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        device = EmailDevice.objects.filter(user=request.user, confirmed=False).first()
        if device is None:
            return {"detail": str(_("Start set-up first."))}, status.HTTP_404_NOT_FOUND
        if not device.verify_token(serializer.validated_data["code"]):
            return {"code": [str(_("That code is not correct."))]}, status.HTTP_400_BAD_REQUEST

        with transaction.atomic():
            before = cls._methods(request.user)
            device.confirmed = True
            device.save()
            cls._audit(request, str(_("Email codes enabled")), before, cls._methods(request.user))
        return cls.get_status(request)

    @classmethod
    def disable(cls, request: AuthenticatedRequest) -> ServiceResponse:
        serializer = ProfileTwoFactorDisableSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST
        if cls._password_is_wrong(request):
            return {"current_password": [str(_("Current password is incorrect."))]}, status.HTTP_400_BAD_REQUEST

        user = request.user
        model = TOTPDevice if serializer.validated_data["method"] == "totp" else EmailDevice
        with transaction.atomic():
            before = cls._methods(user)
            model.objects.filter(user=user).delete()
            after = cls._methods(user)
            # Recovery codes only make sense alongside a second factor
            if not after:
                StaticDevice.objects.filter(user=user, name=RECOVERY_DEVICE_NAME).delete()
            if before != after:
                cls._audit(request, str(_("Two-factor method disabled")), before, after)
        return cls.get_status(request)

    @classmethod
    def regenerate_recovery_codes(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Replace all recovery codes. The new codes are returned once and can never be read again"""
        if cls._password_is_wrong(request):
            return {"current_password": [str(_("Current password is incorrect."))]}, status.HTTP_400_BAD_REQUEST

        user = request.user
        if not cls._methods(user):
            return {"detail": str(_("Set up a second factor first."))}, status.HTTP_409_CONFLICT

        with transaction.atomic():
            device, _created = StaticDevice.objects.get_or_create(
                user=user, name=RECOVERY_DEVICE_NAME, defaults={"confirmed": True}
            )
            device.token_set.all().delete()
            codes = [StaticToken.random_token() for _i in range(RECOVERY_CODE_COUNT)]
            StaticToken.objects.bulk_create([StaticToken(device=device, token=code) for code in codes])
            cls._audit(request, str(_("Recovery codes regenerated")), None, None)

        return {"codes": codes}, status.HTTP_201_CREATED
