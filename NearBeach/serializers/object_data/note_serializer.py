from django.conf import settings
from rest_framework import serializers
from NearBeach.models.misc.note import ObjectNote


class NoteSerializer(serializers.ModelSerializer):
    """Serializer class for notes"""
    can_edit = serializers.BooleanField(
        read_only=True,
    )
    date_modified = serializers.DateTimeField(
        read_only=True,
    )
    first_name = serializers.CharField(
        read_only=True,
    )
    id = serializers.IntegerField(
        read_only=True,
    )
    last_name = serializers.CharField(
        read_only=True,
    )
    note = serializers.CharField()
    # The service annotates this with the key of the author's picture (None when there is no picture)
    profile_picture = serializers.UUIDField(
        read_only=True,
        required=False,
        allow_null=True,
    )
    profile_picture_path = serializers.SerializerMethodField()
    username = serializers.IntegerField(
        read_only=True,
    )

    class Meta:
        model = ObjectNote
        fields = [
            "id",
            "note",
            "first_name",
            "last_name",
            "username",
            "profile_picture",
            "profile_picture_path",
            "date_modified",
            "can_edit",
        ]

    @staticmethod
    def get_profile_picture_path(obj) -> str | None:
        # The list and create results are dicts (values()), the update result is a model instance
        if isinstance(obj, dict):
            picture_key = obj.get("profile_picture")
        else:
            picture_key = getattr(obj, "profile_picture", None)

        if picture_key is None:
            return None

        private_media_url = getattr(settings, "PRIVATE_MEDIA_URL", False)

        return F"{private_media_url}{picture_key}/"
