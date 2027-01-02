"""Google Calendar (API v3)"""

from typing import Any, Dict
from urllib.parse import quote

import requests
from django.conf import settings

from NearBeach.models.calendar_sync import CalendarConnection
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.services.calendar_sync.event_details import as_utc, description, object_url
from NearBeach.services.calendar_sync.providers.base import CalendarProvider, CalendarSyncError

API_ROOT = "https://www.googleapis.com/calendar/v3"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


class GoogleCalendarProvider(CalendarProvider):
    name = "google"
    authorise_endpoint = "https://accounts.google.com/o/oauth2/v2/auth"
    token_endpoint = "https://oauth2.googleapis.com/token"
    # calendar.events only reaches events, not the user's other calendar settings
    scopes = "openid email https://www.googleapis.com/auth/calendar.events"

    def client_id(self) -> str:
        return str(getattr(settings, "GOOGLE_CALENDAR_CLIENT_ID", "") or "")

    def client_secret(self) -> str:
        return str(getattr(settings, "GOOGLE_CALENDAR_CLIENT_SECRET", "") or "")

    def extra_authorise_params(self) -> Dict[str, str]:
        # offline + consent so Google always sends a refresh token, even on a second connect
        return {"access_type": "offline", "prompt": "consent", "include_granted_scopes": "true"}

    def account_email(self, access_token: str) -> str:
        try:
            response = requests.get(
                USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}, timeout=15
            )
        except requests.RequestException:
            return ""
        return str(self._json(response).get("email", "")) if response.status_code == 200 else ""

    @staticmethod
    def payload(event: PlannerEvent) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "summary": event.title,
            "description": description(event),
            "start": {"dateTime": as_utc(event.start_date).isoformat(), "timeZone": "UTC"},
            "end": {"dateTime": as_utc(event.end_date).isoformat(), "timeZone": "UTC"},
            "extendedProperties": {"private": {"nearbeach_planner_event": str(event.pk)}},
        }
        url = object_url(event)
        if url:
            body["source"] = {"title": "NearBeach", "url": url}
        return body

    @staticmethod
    def _events_url(connection: CalendarConnection) -> str:
        return f"{API_ROOT}/calendars/{quote(connection.calendar_id or 'primary', safe='')}/events"

    def upsert(self, connection: CalendarConnection, event: PlannerEvent, external_id: str) -> str:
        events_url = self._events_url(connection)
        if external_id:
            response = self.api(
                connection, "PATCH", f"{events_url}/{quote(external_id, safe='')}", json=self.payload(event)
            )
            if response.status_code == 200:
                return external_id
            if response.status_code not in (404, 410):
                raise CalendarSyncError(f"google returned {response.status_code}")
            # Removed from the calendar by the user - put it back

        response = self.api(connection, "POST", events_url, json=self.payload(event))
        created_id = self._json(response).get("id")
        if response.status_code not in (200, 201) or not created_id:
            raise CalendarSyncError(f"google returned {response.status_code}")
        return str(created_id)

    def delete(self, connection: CalendarConnection, external_id: str) -> None:
        if not external_id:
            return
        response = self.api(
            connection, "DELETE", f"{self._events_url(connection)}/{quote(external_id, safe='')}"
        )
        if response.status_code not in (200, 204, 404, 410):
            raise CalendarSyncError(f"google returned {response.status_code}")
