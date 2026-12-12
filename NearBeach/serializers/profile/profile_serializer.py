from django.contrib.auth.models import User
from rest_framework import serializers

from NearBeach.serializers.user.user_serializer import UserSerializer
from NearBeach.utils.enums.theme_enums import Theme


class ProfileSerializer(UserSerializer):
    """The signed-in user's own profile - the email address is shown but can never be changed here"""

    theme = serializers.ChoiceField(choices=Theme.choices, read_only=True)

    class Meta:
        model = User
        fields = UserSerializer.Meta.fields + ["theme"]
        read_only_fields = ["id", "username", "email"]


class ProfileUpdateSerializer(serializers.Serializer):
    """What a user may change about themselves. Anything else sent (e.g. email) is ignored"""

    first_name = serializers.CharField(max_length=150, required=False)
    last_name = serializers.CharField(max_length=150, required=False)
    theme = serializers.ChoiceField(choices=Theme.choices, required=False)


class ProfilePasswordSerializer(serializers.Serializer):
    """Change password - the current password has to be proven first"""

    current_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class ProfilePictureSerializer(serializers.Serializer):
    """The uploaded picture - ImageField makes Pillow check it really is an image"""

    file = serializers.ImageField()


class ProfileCurrentPasswordSerializer(serializers.Serializer):
    """Used where an action only needs the current password as confirmation"""

    current_password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class ProfileTwoFactorCodeSerializer(serializers.Serializer):
    """A code typed in to confirm a 2FA device"""

    code = serializers.CharField(max_length=32)


class ProfileTwoFactorDisableSerializer(ProfileCurrentPasswordSerializer):
    """Remove a 2FA method"""

    method = serializers.ChoiceField(choices=["totp", "email"])
