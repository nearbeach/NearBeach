"""Module providing the tables that sync a user's planner events to their own calendar"""

import uuid

from django.conf import settings
from django.db import models

from NearBeach.models.abstraction.common_abstractions import CommonInfo
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.utils.crypto import EncryptedTextField
from NearBeach.utils.enums.calendar_sync_enums import (
    CalendarProviderName,
    CalendarSyncAction,
    CalendarSyncMethod,
    CalendarSyncStatus,
)


class CalendarSyncSetting(CommonInfo):
    """The one sync method a user has picked in My Profile. No row means off"""

    id = models.BigAutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_sync_setting",
    )
    method = models.CharField(
        max_length=20,
        choices=CalendarSyncMethod,
        default=CalendarSyncMethod.OFF,
    )

    def __str__(self) -> str:
        return f"{self.user_id}: {self.method}"

    class Meta:
        """Meta definition for CalendarSyncSetting."""

        verbose_name_plural = "Calendar Sync Settings"


class CalendarConnection(CommonInfo):
    """A user's consent for NearBeach to write to their Google or Microsoft calendar"""

    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="calendar_connection",
    )
    provider = models.CharField(
        max_length=20,
        choices=CalendarProviderName,
    )
    account_email = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )
    calendar_id = models.CharField(
        max_length=255,
        default="primary",
    )
    refresh_token = EncryptedTextField(
        blank=True,
        default="",
    )
    access_token = EncryptedTextField(
        blank=True,
        default="",
    )
    expires_at = models.DateTimeField(
        blank=True,
        null=True,
    )
    scopes = models.CharField(
        max_length=512,
        blank=True,
        default="",
    )
    # Set when the provider refuses the refresh token; the user has to connect again
    needs_reconnect = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.user_id}: {self.provider}"

    class Meta:
        """Meta definition for CalendarConnection."""

        verbose_name_plural = "Calendar Connections"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "provider"],
                condition=models.Q(is_deleted=False),
                name="unique_live_calendar_connection",
            ),
        ]


class PlannerEventSync(CommonInfo):
    """One planner event's copy in one calendar (an .ics stream or a provider calendar)"""

    id = models.BigAutoField(primary_key=True)
    event = models.ForeignKey(
        PlannerEvent,
        on_delete=models.CASCADE,
        related_name="calendar_sync",
    )
    target = models.CharField(
        max_length=20,
        choices=CalendarSyncMethod,
    )
    external_id = models.CharField(
        max_length=1024,
        blank=True,
        default="",
    )
    ics_uid = models.UUIDField(default=uuid.uuid4)
    sequence = models.PositiveIntegerField(default=0)
    action = models.CharField(
        max_length=10,
        choices=CalendarSyncAction,
        default=CalendarSyncAction.UPSERT,
    )
    status = models.CharField(
        max_length=10,
        choices=CalendarSyncStatus,
        default=CalendarSyncStatus.PENDING,
    )
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.CharField(
        max_length=512,
        blank=True,
        default="",
    )
    last_attempt_at = models.DateTimeField(
        blank=True,
        null=True,
    )
    last_synced_at = models.DateTimeField(
        blank=True,
        null=True,
    )

    def __str__(self) -> str:
        return f"{self.event_id} -> {self.target} ({self.status})"

    class Meta:
        """Meta definition for PlannerEventSync."""

        verbose_name_plural = "Planner Event Syncs"
        constraints = [
            models.UniqueConstraint(
                fields=["event", "target"],
                condition=models.Q(is_deleted=False),
                name="unique_live_planner_event_sync",
            ),
        ]
