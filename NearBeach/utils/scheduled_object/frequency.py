"""Pure helpers for scheduled object frequencies - no database access, so they are cheap to test."""
import calendar
import datetime
from typing import Any, Dict, List, Optional, Tuple

from NearBeach.utils.enums.scheduled_object_enums import (
    SCH_END_OF_THE_MONTH,
    SCH_FORTNIGHTLY,
    SCH_MONTHLY,
    SCH_SET_DAY_OF_THE_WEEK,
    SCH_START_OF_THE_MONTH,
    SCH_WEEKLY,
    SCH_X_DAYS_BEFORE_END_OF_THE_MONTH,
)

DAY_NAMES: List[str] = [name.lower() for name in calendar.day_name]
MAX_DAYS_BEFORE_END_OF_MONTH = 27


def validate_frequency_attribute(
    frequency: str, attribute: Optional[Dict[str, Any]]
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Return (clean attribute, error). Only the keys the frequency uses are kept."""
    attribute = attribute or {}
    if not isinstance(attribute, dict):
        return None, "frequency_attribute must be an object"

    if frequency == SCH_SET_DAY_OF_THE_WEEK:
        days = attribute.get("days_of_the_week")
        if not isinstance(days, list) or len(days) == 0:
            return None, "days_of_the_week must be a list with at least one day"
        days = [str(day).lower() for day in days]
        if any(day not in DAY_NAMES for day in days):
            return None, "days_of_the_week can only contain monday to sunday"
        return {"days_of_the_week": sorted(set(days), key=DAY_NAMES.index)}, None

    if frequency in (SCH_WEEKLY, SCH_FORTNIGHTLY):
        day = str(attribute.get("day_of_the_week", "")).lower()
        if day not in DAY_NAMES:
            return None, "day_of_the_week must be monday to sunday"
        return {"day_of_the_week": day}, None

    if frequency == SCH_X_DAYS_BEFORE_END_OF_THE_MONTH:
        days_before = attribute.get("days_before")
        if (
            isinstance(days_before, bool)
            or not isinstance(days_before, int)
            or not 0 <= days_before <= MAX_DAYS_BEFORE_END_OF_MONTH
        ):
            return None, f"days_before must be a whole number from 0 to {MAX_DAYS_BEFORE_END_OF_MONTH}"
        return {"days_before": days_before}, None

    return {}, None


def is_due(
    frequency: str,
    attribute: Optional[Dict[str, Any]],
    start_date: datetime.date,
    last_run: Optional[datetime.date],
    today: datetime.date,
) -> bool:
    """Should an object with this schedule be created today? Start/end/repeat limits are checked by the caller."""
    attribute = attribute or {}
    last_day = calendar.monthrange(today.year, today.month)[1]
    weekday = DAY_NAMES[today.weekday()]

    if last_run is not None and last_run >= today:
        return False

    if frequency == SCH_SET_DAY_OF_THE_WEEK:
        return weekday in attribute.get("days_of_the_week", [])

    if frequency == SCH_WEEKLY:
        return weekday == attribute.get("day_of_the_week")

    if frequency == SCH_FORTNIGHTLY:
        if weekday != attribute.get("day_of_the_week"):
            return False
        # Count from the last run when there is one, otherwise from the start date's own fortnight
        return last_run is None or (today - last_run).days >= 14

    if frequency == SCH_MONTHLY:
        # A schedule that starts on the 31st runs on the last day of shorter months
        return today.day == min(start_date.day, last_day)

    if frequency == SCH_START_OF_THE_MONTH:
        return today.day == 1

    if frequency == SCH_END_OF_THE_MONTH:
        return today.day == last_day

    if frequency == SCH_X_DAYS_BEFORE_END_OF_THE_MONTH:
        return last_day - today.day == attribute.get("days_before")

    return False
