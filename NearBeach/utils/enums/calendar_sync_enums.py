"""Module providing enums for syncing a user's planner to their own calendar"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class CalendarSyncMethod(models.TextChoices):
    """How a user's planner events reach their own calendar"""

    OFF = "off", _("Off")
    ICS = "ics", _("Email .ics")
    GOOGLE = "google", _("Google Calendar")
    MICROSOFT = "microsoft", _("Microsoft 365 / Outlook")


class CalendarProviderName(models.TextChoices):
    """Calendars NearBeach can write to through their API"""

    GOOGLE = "google", _("Google Calendar")
    MICROSOFT = "microsoft", _("Microsoft 365 / Outlook")


class CalendarSyncStatus(models.TextChoices):
    """Where one event's copy in one calendar is up to"""

    PENDING = "pending", _("Pending")
    SYNCED = "synced", _("Synced")
    FAILED = "failed", _("Failed")


class CalendarSyncAction(models.TextChoices):
    """What still has to happen to the copy"""

    UPSERT = "upsert", _("Create or update")
    DELETE = "delete", _("Delete")
