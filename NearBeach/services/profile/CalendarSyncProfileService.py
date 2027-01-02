"""My Profile > Calendar sync: choose how planner events reach the user's own calendar, and connect accounts"""

import logging
import secrets
from typing import Any, Dict, Optional
from urllib.parse import urlencode

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from django.utils.translation import gettext_lazy as _
from rest_framework import status

from NearBeach.models.calendar_sync import CalendarConnection, CalendarSyncSetting, PlannerEventSync
from NearBeach.serializers.profile.calendar_sync_serializer import CalendarSyncMethodSerializer
from NearBeach.services.AuditService import AuditService
from NearBeach.services.abstraction.object_services_abstraction import AuthenticatedRequest, ServiceResponse
from NearBeach.services.calendar_sync.CalendarSyncService import CalendarSyncService, get_method
from NearBeach.services.calendar_sync.providers import PROVIDERS, get_provider
from NearBeach.services.calendar_sync.providers.base import CalendarSyncError, pkce_pair
from NearBeach.utils.enums.audit_enums import AuditAction
from NearBeach.utils.enums.calendar_sync_enums import CalendarSyncMethod, CalendarSyncStatus

logger = logging.getLogger(__name__)

DESTINATION = "user"
SESSION_KEY = "calendar_connect_flow"
PROFILE_URL = "/profile"


def _live_connection(user_id: int, provider: str) -> Optional[CalendarConnection]:
    return CalendarConnection.objects.filter(user_id=user_id, provider=provider, is_deleted=False).first()


def callback_uri(request: AuthenticatedRequest, provider: str) -> str:
    """Must match the redirect URI registered with Google/Microsoft. SITE_URL wins behind a proxy"""
    path = reverse("profile-calendar-sync-callback", kwargs={"provider": provider})
    base_url = str(getattr(settings, "SITE_URL", "") or "").rstrip("/")
    return f"{base_url}{path}" if base_url else request.build_absolute_uri(path)


def profile_redirect(**query: str) -> str:
    return f"{PROFILE_URL}?{urlencode(query)}"


class CalendarSyncProfileService:
    """Always acts on request.user, never an id from the URL or body"""

    @staticmethod
    def get(request: AuthenticatedRequest) -> ServiceResponse:
        user = request.user
        connections = {
            connection.provider: connection
            for connection in CalendarConnection.objects.filter(user=user, is_deleted=False)
        }
        providers: Dict[str, Dict[str, Any]] = {}
        for name in PROVIDERS:
            connection = connections.get(name)
            providers[name] = {
                "configured": get_provider(name).is_configured(),
                "connected": connection is not None,
                "account_email": connection.account_email if connection else "",
                "needs_reconnect": bool(connection and connection.needs_reconnect),
            }

        method = get_method(user)
        syncs = PlannerEventSync.objects.filter(event__owner=user, is_deleted=False, target=method)
        return {
            "method": method,
            "email": user.email,
            "providers": providers,
            "failed_count": syncs.filter(status=CalendarSyncStatus.FAILED).count(),
            "pending_count": syncs.filter(status=CalendarSyncStatus.PENDING).count(),
        }, status.HTTP_200_OK

    @classmethod
    def update(cls, request: AuthenticatedRequest) -> ServiceResponse:
        """Choose a method. Google/Microsoft need a working connection first (made by connect/callback)"""
        serializer = CalendarSyncMethodSerializer(data=request.data)
        if not serializer.is_valid():
            return serializer.errors, status.HTTP_400_BAD_REQUEST

        method = str(serializer.validated_data["method"])
        if method == CalendarSyncMethod.ICS and not request.user.email:
            return {"method": [str(_("Your account has no email address to send invites to."))]}, (
                status.HTTP_400_BAD_REQUEST
            )
        if method in PROVIDERS:
            connection = _live_connection(request.user.pk, method)
            if connection is None or connection.needs_reconnect:
                return {"method": [str(_("Connect your calendar account first."))]}, status.HTTP_400_BAD_REQUEST

        cls.set_method(request, method)
        return cls.get(request)

    @staticmethod
    def set_method(request: AuthenticatedRequest, method: str) -> None:
        """Switch method, forget the old target's copies (they stay in that calendar) and push future events"""
        user = request.user
        with transaction.atomic():
            setting, _created = CalendarSyncSetting.objects.select_for_update().get_or_create(
                user=user,
                defaults={"change_user": user, "creation_user": user},
            )
            old_method = str(setting.method) if not setting.is_deleted else str(CalendarSyncMethod.OFF)
            if old_method == method:
                return

            setting.method = method
            setting.is_deleted = False
            setting.change_user = user
            setting.save()
            CalendarSyncService.forget(user)
            AuditService.record(
                request,
                DESTINATION,
                user.pk,
                str(AuditAction.UPDATE),
                {"calendar_sync": {"old": old_method, "new": method}},
                str(_("Calendar sync changed")),
            )
            if method != CalendarSyncMethod.OFF:
                transaction.on_commit(
                    lambda: CalendarSyncService.push_in_background(CalendarSyncService.backfill(user))
                )

    @staticmethod
    def connect_url(request: AuthenticatedRequest, provider_name: str) -> str:
        """Where to send the browser to ask for consent. Errors come back as a profile redirect"""
        if provider_name not in PROVIDERS:
            return profile_redirect(calendar_error="unknown_provider")
        provider = get_provider(provider_name)
        if not provider.is_configured():
            return profile_redirect(calendar_error="not_configured")

        state = secrets.token_urlsafe(32)
        verifier, challenge = pkce_pair()
        request.session[SESSION_KEY] = {"provider": provider_name, "state": state, "code_verifier": verifier}
        return provider.authorisation_url(callback_uri(request, provider_name), state, challenge)

    @classmethod
    def finish_connect(cls, request: AuthenticatedRequest, provider_name: str) -> str:
        """Handle the provider's redirect back. Returns the profile URL to land on"""
        # One go per flow - whatever happens next, this state is spent
        flow = request.session.pop(SESSION_KEY, None)
        if not flow or flow.get("provider") != provider_name or provider_name not in PROVIDERS:
            return profile_redirect(calendar_error="invalid_state")
        if "error" in request.query_params:
            return profile_redirect(calendar_error="provider_denied")

        code = str(request.query_params.get("code", ""))
        if not code or not constant_time_compare(str(request.query_params.get("state", "")), flow["state"]):
            return profile_redirect(calendar_error="invalid_state")

        provider = get_provider(provider_name)
        if not provider.is_configured():
            return profile_redirect(calendar_error="not_configured")
        try:
            tokens = provider.exchange_code(code, callback_uri(request, provider_name), flow["code_verifier"])
        except CalendarSyncError as error:
            logger.warning("Calendar connect for %s failed: %s", provider_name, error)
            return profile_redirect(calendar_error="token_exchange_failed")

        user = request.user
        with transaction.atomic():
            connection = _live_connection(user.pk, provider_name)
            old_email = connection.account_email if connection else ""
            if connection is None:
                connection = CalendarConnection(user=user, provider=provider_name, creation_user=user)
            connection.account_email = tokens.account_email
            connection.access_token = tokens.access_token
            connection.refresh_token = tokens.refresh_token
            connection.expires_at = tokens.expires_at
            connection.scopes = tokens.scopes[:512]
            connection.needs_reconnect = False
            connection.change_user = user
            connection.save()
            AuditService.record(
                request,
                DESTINATION,
                user.pk,
                str(AuditAction.UPDATE),
                {f"calendar_connection_{provider_name}": {"old": old_email, "new": tokens.account_email}},
                str(_("Calendar account connected")),
            )

        # Reconnecting after a refused token: requeue what failed while it was broken
        if get_method(user) == provider_name:
            CalendarSyncService.push_in_background(CalendarSyncService.retry_failed(user))
        else:
            cls.set_method(request, provider_name)
        return profile_redirect(calendar="connected", provider=provider_name)

    @classmethod
    def disconnect(cls, request: AuthenticatedRequest, provider_name: str) -> ServiceResponse:
        """Forget the tokens. Events already pushed stay in that calendar"""
        if provider_name not in PROVIDERS:
            return "Unknown calendar provider", status.HTTP_404_NOT_FOUND

        user = request.user
        connection = _live_connection(user.pk, provider_name)
        if connection is None:
            return "Calendar account is not connected", status.HTTP_404_NOT_FOUND

        with transaction.atomic():
            CalendarConnection.objects.filter(pk=connection.pk).update(
                is_deleted=True,
                access_token="",
                refresh_token="",
                change_user=user,
                date_modified=timezone.now(),
            )
            CalendarSyncService.forget(user, provider_name)
            AuditService.record(
                request,
                DESTINATION,
                user.pk,
                str(AuditAction.UPDATE),
                {f"calendar_connection_{provider_name}": {"old": connection.account_email, "new": ""}},
                str(_("Calendar account disconnected")),
            )
            if get_method(user) == provider_name:
                cls.set_method(request, str(CalendarSyncMethod.OFF))

        return cls.get(request)

    @classmethod
    def retry(cls, request: AuthenticatedRequest) -> ServiceResponse:
        CalendarSyncService.push_in_background(CalendarSyncService.retry_failed(request.user))
        return cls.get(request)
