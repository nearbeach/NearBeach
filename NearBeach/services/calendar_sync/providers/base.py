"""The shape every calendar API client follows, and the OAuth + HTTP plumbing they share"""

import base64
import hashlib
import secrets
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from django.utils import timezone

from NearBeach.models.calendar_sync import CalendarConnection
from NearBeach.models.planner_event import PlannerEvent

HTTP_TIMEOUT_SECONDS = 15
# Refresh the access token when it has less than this left
EXPIRY_MARGIN = timedelta(seconds=60)


class CalendarSyncError(Exception):
    """A push that may work if tried again later (network error, 5xx, rate limited)"""


class CalendarAuthError(CalendarSyncError):
    """The provider refused our tokens - the user has to connect again"""


@dataclass
class TokenSet:
    access_token: str
    refresh_token: str
    expires_at: Optional[datetime]
    scopes: str
    account_email: str = ""


def pkce_pair() -> tuple[str, str]:
    """(code_verifier, S256 code_challenge)"""
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


def expiry_from(expires_in: Any) -> Optional[datetime]:
    try:
        return timezone.now() + timedelta(seconds=int(expires_in))
    except (TypeError, ValueError):
        return None


class CalendarProvider(ABC):
    """One calendar API. Instances hold no state; everything per user lives on the CalendarConnection"""

    name: str = ""
    authorise_endpoint: str = ""
    token_endpoint: str = ""
    scopes: str = ""

    @abstractmethod
    def client_id(self) -> str: ...

    @abstractmethod
    def client_secret(self) -> str: ...

    def authorise_endpoint_url(self) -> str:
        return self.authorise_endpoint

    def token_endpoint_url(self) -> str:
        return self.token_endpoint

    def is_configured(self) -> bool:
        return bool(self.client_id() and self.client_secret())

    def extra_authorise_params(self) -> Dict[str, str]:
        return {}

    def authorisation_url(self, redirect_uri: str, state: str, code_challenge: str) -> str:
        params = {
            "client_id": self.client_id(),
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": self.scopes,
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            **self.extra_authorise_params(),
        }
        return f"{self.authorise_endpoint_url()}?{urlencode(params)}"

    def _token_request(self, data: Dict[str, str]) -> Dict[str, Any]:
        try:
            response = requests.post(
                self.token_endpoint_url(),
                data={"client_id": self.client_id(), "client_secret": self.client_secret(), **data},
                timeout=HTTP_TIMEOUT_SECONDS,
            )
        except requests.RequestException as error:
            raise CalendarSyncError(f"token request failed: {error.__class__.__name__}") from error

        body = self._json(response)
        if response.status_code >= 500:
            raise CalendarSyncError(f"token endpoint returned {response.status_code}")
        if response.status_code != 200 or "access_token" not in body:
            raise CalendarAuthError(str(body.get("error", response.status_code)))
        return body

    def exchange_code(self, code: str, redirect_uri: str, code_verifier: str) -> TokenSet:
        body = self._token_request(
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "code_verifier": code_verifier,
            }
        )
        tokens = TokenSet(
            access_token=str(body["access_token"]),
            refresh_token=str(body.get("refresh_token", "")),
            expires_at=expiry_from(body.get("expires_in")),
            scopes=str(body.get("scope", self.scopes)),
        )
        if not tokens.refresh_token:
            # Without one the sync stops working within the hour, so treat it as a failed connection
            raise CalendarAuthError("no_refresh_token")
        tokens.account_email = self.account_email(tokens.access_token)
        return tokens

    def access_token(self, connection: CalendarConnection) -> str:
        """A live access token, refreshing (and saving) it first when needed"""
        if connection.access_token and connection.expires_at and connection.expires_at - EXPIRY_MARGIN > timezone.now():
            return connection.access_token
        if not connection.refresh_token:
            raise CalendarAuthError("no_refresh_token")

        body = self._token_request({"grant_type": "refresh_token", "refresh_token": connection.refresh_token})
        connection.access_token = str(body["access_token"])
        connection.expires_at = expiry_from(body.get("expires_in"))
        # Microsoft rotates refresh tokens; Google does not send a new one
        if body.get("refresh_token"):
            connection.refresh_token = str(body["refresh_token"])
        connection.save(update_fields=["access_token", "expires_at", "refresh_token", "date_modified"])
        return connection.access_token

    def api(
        self,
        connection: CalendarConnection,
        method: str,
        url: str,
        json: Optional[Dict[str, Any]] = None,
    ) -> requests.Response:
        """An authorised API call. 401/403 -> CalendarAuthError, 429/5xx/network -> CalendarSyncError"""
        token = self.access_token(connection)
        try:
            response = requests.request(
                method,
                url,
                json=json,
                headers={"Authorization": f"Bearer {token}"},
                timeout=HTTP_TIMEOUT_SECONDS,
            )
        except requests.RequestException as error:
            raise CalendarSyncError(f"request failed: {error.__class__.__name__}") from error

        if response.status_code in (401, 403):
            raise CalendarAuthError(f"{self.name} returned {response.status_code}")
        if response.status_code == 429 or response.status_code >= 500:
            raise CalendarSyncError(f"{self.name} returned {response.status_code}")
        return response

    @staticmethod
    def _json(response: requests.Response) -> Dict[str, Any]:
        try:
            body = response.json()
        except ValueError:
            return {}
        return body if isinstance(body, dict) else {}

    @abstractmethod
    def account_email(self, access_token: str) -> str:
        """The address of the connected account, shown in My Profile"""

    @abstractmethod
    def upsert(self, connection: CalendarConnection, event: PlannerEvent, external_id: str) -> str:
        """Create (no external_id) or update the event; returns its id in the provider's calendar"""

    @abstractmethod
    def delete(self, connection: CalendarConnection, external_id: str) -> None:
        """Remove the event. Already gone counts as success"""
