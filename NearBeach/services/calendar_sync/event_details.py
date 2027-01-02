"""What a planner event looks like outside NearBeach: its title, description and link back"""

from datetime import datetime, timezone as dt_timezone
from typing import Optional

from django.conf import settings

from NearBeach.models.planner_event import PlannerEvent

# Front end route for each object a planner event can link to
OBJECT_PATHS = {
    "project": "project",
    "task": "task",
    "requirement": "requirement",
}


def linked_object(event: PlannerEvent) -> Optional[tuple[str, int, str]]:
    """(destination, id, title) of the object the event is booked against"""
    for name in ("project", "task", "requirement", "requirement_item"):
        linked = getattr(event, name, None)
        if linked is not None:
            return name, int(linked.pk), str(linked.title)
    return None


def object_url(event: PlannerEvent) -> str:
    """Absolute link to the linked object, or "" when SITE_URL is not set (the worker has no request)"""
    base_url = str(getattr(settings, "SITE_URL", "") or "").rstrip("/")
    linked = linked_object(event)
    if not base_url or linked is None:
        return ""

    name, pk, _title = linked
    if name == "requirement_item":
        parent_id = event.requirement_item.requirement_id if event.requirement_item else 0
        return f"{base_url}/requirement/{parent_id}/requirement_item/{pk}"
    return f"{base_url}/{OBJECT_PATHS[name]}/{pk}"


def description(event: PlannerEvent) -> str:
    """Notes, then the linked object and its link"""
    parts = [event.notes.strip()] if event.notes and event.notes.strip() else []
    linked = linked_object(event)
    if linked is not None:
        parts.append(f"NearBeach {linked[0].replace('_', ' ')}: {linked[2]}")
    url = object_url(event)
    if url:
        parts.append(url)
    return "\n\n".join(parts)


def as_utc(value: datetime) -> datetime:
    return value.astimezone(dt_timezone.utc)
