"""Serializers for My Profile > Calendar sync"""

from rest_framework import serializers

from NearBeach.utils.enums.calendar_sync_enums import CalendarSyncMethod


class CalendarSyncMethodSerializer(serializers.Serializer):
    """PATCH profile/calendar_sync/"""

    method = serializers.ChoiceField(choices=CalendarSyncMethod.choices)
