"""Microsoft 365 / Outlook calendars (Microsoft Graph v1.0)"""

from typing import Any, Dict
from urllib.parse import quote

import requests
from django.conf import settings

from NearBeach.models.calendar_sync import CalendarConnection
from NearBeach.models.planner_event import PlannerEvent
from NearBeach.services.calendar_sync.event_details import as_utc, description
from NearBeach.services.calendar_sync.providers.base import CalendarProvider, CalendarSyncError

GRAPH_ROOT = "https://graph.microsoft.com/v1.0"


def _tenant() -> str:
    return str(getattr(settings, "MICROSOFT_CALENDAR_TENANT", "") or "common")


class MicrosoftCalendarProvider(CalendarProvider):
    name = "microsoft"
    scopes = "openid email offline_access User.Read Calendars.ReadWrite"

    def authorise_endpoint_url(self) -> str:
        return f"https://login.microsoftonline.com/{_tenant()}/oauth2/v2.0/authorize"

    def token_endpoint_url(self) -> str:
        return f"https://login.microsoftonline.com/{_tenant()}/oauth2/v2.0/token"

    def client_id(self) -> str:
        return str(getattr(settings, "MICROSOFT_CALENDAR_CLIENT_ID", "") or "")

    def client_secret(self) -> str:
        return str(getattr(settings, "MICROSOFT_CALENDAR_CLIENT_SECRET", "") or "")

    def extra_authorise_params(self) -> Dict[str, str]:
        return {"response_mode": "query", "prompt": "select_account"}

    def account_email(self, access_token: str) -> str:
        try:
            response = requests.get(
                f"{GRAPH_ROOT}/me", headers={"Authorization": f"Bearer {access_token}"}, timeout=15
            )
        except requests.RequestException:
            return ""
        if response.status_code != 200:
            return ""
        body = self._json(response)
        return str(body.get("mail") or body.get("userPrincipalName") or "")

    @staticmethod
    def payload(event: PlannerEvent) -> Dict[str, Any]:
        return {
            "subject": event.title,
            "body": {"contentType": "text", "content": description(event)},
            # Graph wants a local time plus a zone name, not an offset
            "start": {"dateTime": as_utc(event.start_date).strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": "UTC"},
            "end": {"dateTime": as_utc(event.end_date).strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": "UTC"},
            "showAs": "busy",
        }

    @staticmethod
    def _events_url(connection: CalendarConnection) -> str:
        if not connection.calendar_id or connection.calendar_id == "primary":
            return f"{GRAPH_ROOT}/me/events"
        return f"{GRAPH_ROOT}/me/calendars/{quote(connection.calendar_id, safe='')}/events"

    def upsert(self, connection: CalendarConnection, event: PlannerEvent, external_id: str) -> str:
        if external_id:
            response = self.api(
                connection, "PATCH", f"{GRAPH_ROOT}/me/events/{quote(external_id, safe='')}", json=self.payload(event)
            )
            if response.status_code == 200:
                return external_id
            if response.status_code not in (404, 410):
                raise CalendarSyncError(f"microsoft returned {response.status_code}")

        response = self.api(connection, "POST", self._events_url(connection), json=self.payload(event))
        created_id = self._json(response).get("id")
        if response.status_code not in (200, 201) or not created_id:
            raise CalendarSyncError(f"microsoft returned {response.status_code}")
        return str(created_id)

    def delete(self, connection: CalendarConnection, external_id: str) -> None:
        if not external_id:
            return
        response = self.api(connection, "DELETE", f"{GRAPH_ROOT}/me/events/{quote(external_id, safe='')}")
        if response.status_code not in (200, 204, 404, 410):
            raise CalendarSyncError(f"microsoft returned {response.status_code}")
