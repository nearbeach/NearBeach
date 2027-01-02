"""Calendar APIs NearBeach can push planner events to"""

from typing import Dict, Type

from NearBeach.services.calendar_sync.providers.base import CalendarProvider
from NearBeach.services.calendar_sync.providers.google import GoogleCalendarProvider
from NearBeach.services.calendar_sync.providers.microsoft import MicrosoftCalendarProvider

PROVIDERS: Dict[str, Type[CalendarProvider]] = {
    GoogleCalendarProvider.name: GoogleCalendarProvider,
    MicrosoftCalendarProvider.name: MicrosoftCalendarProvider,
}


def get_provider(name: str) -> CalendarProvider:
    """Raises KeyError for an unknown provider"""
    return PROVIDERS[name]()


def configured_providers() -> list[str]:
    return [name for name, provider in PROVIDERS.items() if provider().is_configured()]
