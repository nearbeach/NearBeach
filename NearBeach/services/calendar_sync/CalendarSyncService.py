"""
Pushes a user's planner events to their own calendar, one way. See Architecture.md > My Planner.

Flow: PlannerEventService saves an event -> `event_changed()` (after the commit) queues a PlannerEventSync row for
the user's chosen method -> `push()` runs in a background thread. Failures stay `pending` and
`python3 manage.py runcalendarsync` (cron) retries them with a growing delay, up to MAX_ATTEMPTS.
"""

import logging
import threading
from datetime import timedelta
from typing import Iterable, List, Optional

from django.conf import settings
from django.contrib.auth.models import User
from django.db import close_old_connections, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.translation import gettext as _

from NearBeach.models.calendar_sync import CalendarConnection, CalendarSyncSetting, PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.services.AsyncEmailService import AsyncEmailService
from NearBeach.services.calendar_sync.IcsBuilder import IcsBuilder
from NearBeach.services.calendar_sync.event_details import object_url
from NearBeach.services.calendar_sync.providers import get_provider
from NearBeach.services.calendar_sync.providers.base import CalendarAuthError, CalendarSyncError
from NearBeach.utils.enums.calendar_sync_enums import CalendarSyncAction, CalendarSyncMethod, CalendarSyncStatus

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
ICS_TEMPLATE = "NearBeach/email/planner_event_ics.html"


def get_method(user: User) -> str:
    """The user's sync method - off when they never chose one"""
    setting = CalendarSyncSetting.objects.filter(user=user, is_deleted=False).first()
    return str(setting.method) if setting else str(CalendarSyncMethod.OFF)


def retry_delay(attempts: int) -> timedelta:
    """1, 2, 4, 8 ... minutes after the last attempt"""
    return timedelta(minutes=2 ** max(attempts - 1, 0))


class CalendarSyncService:
    """Everything here acts on rows, not requests, so it can run from a thread or from cron"""

    # ------------------------------------------------------------------ queueing

    @classmethod
    def event_changed(cls, event_id: int) -> None:
        """Call inside the transaction that saved (or soft deleted) the event. Nothing happens if it rolls back"""
        transaction.on_commit(lambda: cls.push_in_background(cls.queue(event_id)))

    @staticmethod
    def queue(event_id: int) -> List[int]:
        """Mark the event's copy for the user's current method as pending. Returns the sync ids to push"""
        event = PlannerEvent.objects.select_related("owner").filter(pk=event_id).first()
        if event is None:
            return []

        method = get_method(event.owner)
        if method == CalendarSyncMethod.OFF:
            return []

        action = CalendarSyncAction.DELETE if event.is_deleted else CalendarSyncAction.UPSERT
        with transaction.atomic():
            sync = (
                PlannerEventSync.objects.select_for_update()
                .filter(event=event, target=method, is_deleted=False)
                .first()
            )
            if sync is None:
                if action == CalendarSyncAction.DELETE:
                    return []  # Never reached the calendar, so there is nothing to remove
                sync = PlannerEventSync.objects.create(
                    event=event,
                    target=method,
                    change_user=event.owner,
                    creation_user=event.owner,
                )
            else:
                if sync.action == CalendarSyncAction.DELETE and sync.status == CalendarSyncStatus.SYNCED:
                    return []  # Already removed from the calendar
                if sync.status == CalendarSyncStatus.SYNCED:
                    # The current SEQUENCE has been sent, so the next invite needs a higher one
                    sync.sequence += 1

            sync.action = action
            sync.status = CalendarSyncStatus.PENDING
            sync.attempts = 0
            sync.last_error = ""
            sync.save()
        return [sync.pk]

    @classmethod
    def backfill(cls, user: User) -> List[int]:
        """Queue every live event of the user that has not ended yet, for their current method"""
        event_ids = PlannerEvent.objects.filter(
            owner=user, is_deleted=False, end_date__gte=timezone.now()
        ).values_list("pk", flat=True)
        sync_ids: List[int] = []
        for event_id in event_ids:
            sync_ids += cls.queue(event_id)
        return sync_ids

    @staticmethod
    def forget(user: User, target: Optional[str] = None) -> int:
        """Stop tracking the user's copies (for one target, or all). The copies themselves stay in the calendar"""
        syncs = PlannerEventSync.objects.filter(event__owner=user, is_deleted=False)
        if target is not None:
            syncs = syncs.filter(target=target)
        return syncs.update(is_deleted=True, date_modified=timezone.now())

    @staticmethod
    def retry_failed(user: User) -> List[int]:
        """Put the user's failed pushes for their current method back in the queue (the Retry button)"""
        method = get_method(user)
        syncs = PlannerEventSync.objects.filter(
            event__owner=user, is_deleted=False, target=method, status=CalendarSyncStatus.FAILED
        )
        ids = list(syncs.values_list("pk", flat=True))
        syncs.update(status=CalendarSyncStatus.PENDING, attempts=0, last_error="", date_modified=timezone.now())
        return ids

    @staticmethod
    def due_for_retry() -> List[int]:
        """Pending pushes whose back-off has passed, for cron. Also picks up pushes a dead thread never made"""
        now = timezone.now()
        candidates = PlannerEventSync.objects.filter(
            is_deleted=False, status=CalendarSyncStatus.PENDING, attempts__lt=MAX_ATTEMPTS
        ).filter(Q(last_attempt_at__isnull=True) | Q(last_attempt_at__lte=now - retry_delay(1)))
        return [
            sync.pk
            for sync in candidates.only("pk", "attempts", "last_attempt_at", "date_modified")
            if (sync.last_attempt_at or sync.date_modified) <= now - retry_delay(sync.attempts)
        ]

    # ------------------------------------------------------------------ pushing

    @classmethod
    def push_in_background(cls, sync_ids: Iterable[int]) -> None:
        sync_ids = list(sync_ids)
        if not sync_ids:
            return
        if not getattr(settings, "CALENDAR_SYNC_ASYNC", True):
            cls.push_many(sync_ids)
            return

        def run() -> None:
            try:
                cls.push_many(sync_ids)
            finally:
                close_old_connections()

        threading.Thread(target=run, name="calendar-sync", daemon=True).start()

    @classmethod
    def push_many(cls, sync_ids: Iterable[int]) -> None:
        for sync_id in sync_ids:
            try:
                cls.push(sync_id)
            except Exception:  # pylint: disable=broad-except
                # One bad row must not stop the rest; push() already recorded what it could
                logger.exception("Calendar sync %s failed unexpectedly", sync_id)

    @classmethod
    def push(cls, sync_id: int) -> str:
        """Push one copy. Returns its new status"""
        sync = (
            PlannerEventSync.objects.select_related(
                "event__owner", "event__project", "event__task", "event__requirement", "event__requirement_item"
            )
            .filter(pk=sync_id, is_deleted=False, status=CalendarSyncStatus.PENDING)
            .first()
        )
        if sync is None:
            return ""  # Forgotten, or pushed by someone else in the meantime

        sync.last_attempt_at = timezone.now()
        try:
            if sync.target == CalendarSyncMethod.ICS:
                cls._push_ics(sync)
            else:
                cls._push_provider(sync)
        except CalendarAuthError as error:
            CalendarConnection.objects.filter(
                user=sync.event.owner, provider=sync.target, is_deleted=False
            ).update(needs_reconnect=True)
            cls._fail(sync, str(error), retry=False)
        except CalendarSyncError as error:
            cls._fail(sync, str(error), retry=True)
        except Exception as error:  # pylint: disable=broad-except
            # SMTP errors and the like - worth trying again
            logger.warning("Calendar sync %s: %s", sync.pk, error)
            cls._fail(sync, error.__class__.__name__, retry=True)
        else:
            sync.status = CalendarSyncStatus.SYNCED
            sync.attempts += 1
            sync.last_error = ""
            sync.last_synced_at = timezone.now()
            sync.save(
                update_fields=[
                    "status", "attempts", "last_error", "last_attempt_at", "last_synced_at", "external_id",
                    "date_modified",
                ]
            )
        return str(sync.status)

    @staticmethod
    def _fail(sync: PlannerEventSync, error: str, retry: bool) -> None:
        sync.attempts += 1
        sync.last_error = error[:512]
        sync.status = str(
            CalendarSyncStatus.PENDING if retry and sync.attempts < MAX_ATTEMPTS else CalendarSyncStatus.FAILED
        )
        sync.save(update_fields=["status", "attempts", "last_error", "last_attempt_at", "date_modified"])

    @staticmethod
    def _push_ics(sync: PlannerEventSync) -> None:
        event = sync.event
        if not event.owner.email:
            raise CalendarAuthError("no_email_address")

        cancel = sync.action == CalendarSyncAction.DELETE
        heading = _("Removed from your planner") if cancel else _("Booked in your planner")
        AsyncEmailService(
            subject=f"{heading}: {event.title}",
            template=ICS_TEMPLATE,
            recipient_list=[event.owner.email],
            context={
                "heading": heading,
                "event_title": event.title,
                "event_when": f"{timezone.localtime(event.start_date):%Y-%m-%d %H:%M} - "
                f"{timezone.localtime(event.end_date):%Y-%m-%d %H:%M} ({timezone.get_current_timezone_name()})",
                "object_url": object_url(event),
                "explanation": (
                    _(
                        "Open the attached cancellation to remove it from your calendar. You can turn these "
                        "emails off in My Profile > Calendar sync."
                    )
                    if cancel
                    else _(
                        "Open the attached invite to add it to your calendar. You can turn these emails off in "
                        "My Profile > Calendar sync."
                    )
                ),
            },
            attachments=[
                (
                    "invite.ics",
                    IcsBuilder(event, sync, cancel=cancel).build(),
                    f"text/calendar; charset=utf-8; method={'CANCEL' if cancel else 'REQUEST'}",
                )
            ],
        ).send_now()

    @staticmethod
    def _push_provider(sync: PlannerEventSync) -> None:
        connection = CalendarConnection.objects.filter(
            user=sync.event.owner, provider=sync.target, is_deleted=False
        ).first()
        if connection is None or connection.needs_reconnect:
            raise CalendarAuthError("not_connected")

        provider = get_provider(str(sync.target))
        if not provider.is_configured():
            raise CalendarAuthError("provider_not_configured")

        if sync.action == CalendarSyncAction.DELETE:
            provider.delete(connection, sync.external_id)
        else:
            sync.external_id = provider.upsert(connection, sync.event, sync.external_id)
