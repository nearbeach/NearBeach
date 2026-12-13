"""Serializers for the GDPR wizard"""
from typing import Any, Dict

from rest_framework import serializers

GDPR_TYPES = ("customer", "organisation", "user")


class GdprSearchSerializer(serializers.Serializer):
    """What kind of thing to look for, and (optionally) words to look for in it"""
    type = serializers.ChoiceField(choices=GDPR_TYPES)
    search = serializers.CharField(required=False, allow_blank=True, default="", max_length=200)


class GdprObjectSerializer(serializers.Serializer):
    """Which customer, organisation or user"""
    type = serializers.ChoiceField(choices=GDPR_TYPES)
    id = serializers.IntegerField(min_value=1)


class GdprEraseSerializer(GdprObjectSerializer):
    """
    The erasure itself. The four lists are the objects whose text should have the person's name and email
    overwritten - they have to be ones the preview offered.
    """
    confirmation = serializers.CharField(max_length=100)
    project = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    requirement = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    requirement_item = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    task = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        """Typing this is the last chance to stop - it has to match what the screen asked for"""
        expected = f"Deleting {attrs['type']}"
        if attrs["confirmation"] != expected:
            raise serializers.ValidationError({"confirmation": f'Type "{expected}" to confirm.'})

        return attrs
