"""Builds the iCalendar (RFC 5545) invite that is emailed for the "Email .ics" sync method"""

from datetime import datetime
from typing import List

from django.conf import settings
from django.utils import timezone

from NearBeach.models.calendar_sync import PlannerEventSync
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.services.calendar_sync.event_details import as_utc, description, object_url

PRODID = "-//NearBeach//My Planner//EN"
# RFC 5545 3.1: lines longer than 75 octets are folded
MAX_LINE_OCTETS = 75


def escape_text(value: str) -> str:
    """RFC 5545 3.3.11 TEXT escaping"""
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
        .replace("\r", "\\n")
    )


def fold(line: str) -> str:
    """Split a content line into 75 octet pieces, never inside a multi-byte character"""
    pieces: List[str] = []
    current = ""
    limit = MAX_LINE_OCTETS
    for character in line:
        if len((current + character).encode("utf-8")) > limit:
            pieces.append(current)
            current = character
            limit = MAX_LINE_OCTETS - 1  # continuation lines start with a space
        else:
            current += character
    pieces.append(current)
    return "\r\n ".join(pieces)


def format_datetime(value: datetime) -> str:
    return as_utc(value).strftime("%Y%m%dT%H%M%SZ")


class IcsBuilder:
    """
    One VEVENT per file. The UID stays the same for the life of the event and SEQUENCE goes up with every
    update, so the user's calendar app updates (or, with METHOD:CANCEL, removes) the entry it already has.

    Planner times are exact instants, so all-day events are sent with their start and end times: NearBeach does
    not know the user's time zone, and a DATE value would land on the wrong day for anyone far from UTC.
    """

    def __init__(self, event: PlannerEvent, sync: PlannerEventSync, cancel: bool = False) -> None:
        self.event = event
        self.sync = sync
        self.cancel = cancel

    def build(self) -> str:
        event = self.event
        organiser = str(getattr(settings, "DEFAULT_FROM_EMAIL", "") or "noreply@nearbeach.org")
        attendee = event.owner.email
        lines = [
            "BEGIN:VCALENDAR",
            f"PRODID:{PRODID}",
            "VERSION:2.0",
            "CALSCALE:GREGORIAN",
            f"METHOD:{'CANCEL' if self.cancel else 'REQUEST'}",
            "BEGIN:VEVENT",
            f"UID:{self.sync.ics_uid}@nearbeach",
            f"SEQUENCE:{self.sync.sequence}",
            f"DTSTAMP:{format_datetime(timezone.now())}",
            f"DTSTART:{format_datetime(event.start_date)}",
            f"DTEND:{format_datetime(event.end_date)}",
            f"SUMMARY:{escape_text(event.title)}",
        ]
        details = description(event)
        if details:
            lines.append(f"DESCRIPTION:{escape_text(details)}")
        url = object_url(event)
        if url:
            lines.append(f"URL:{url}")
        lines.append(f"ORGANIZER;CN=NearBeach:mailto:{organiser}")
        if attendee:
            lines.append(f"ATTENDEE;PARTSTAT=ACCEPTED;RSVP=FALSE:mailto:{attendee}")
        lines += [
            f"STATUS:{'CANCELLED' if self.cancel else 'CONFIRMED'}",
            "TRANSP:OPAQUE",
            "END:VEVENT",
            "END:VCALENDAR",
        ]
        return "\r\n".join(fold(line) for line in lines) + "\r\n"
