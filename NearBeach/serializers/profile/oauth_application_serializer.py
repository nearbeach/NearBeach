from urllib.parse import urlsplit

from django.utils.translation import gettext_lazy as _
from oauth2_provider.models import get_application_model
from oauth2_provider.settings import oauth2_settings
from rest_framework import serializers

Application = get_application_model()

# Only the flows NearBeach supports for self-service apps
ALLOWED_GRANT_TYPES = [
    Application.GRANT_AUTHORIZATION_CODE,
    Application.GRANT_CLIENT_CREDENTIALS,
]


class OAuthApplicationSerializer(serializers.ModelSerializer):
    """A user's own OAuth application. The client secret is never part of this - it is shown once on create"""

    authorization_grant_type = serializers.ChoiceField(choices=ALLOWED_GRANT_TYPES)
    client_type = serializers.ChoiceField(
        choices=[Application.CLIENT_CONFIDENTIAL, Application.CLIENT_PUBLIC]
    )
    redirect_uris = serializers.CharField(required=False, allow_blank=True, default="")

    class Meta:
        model = Application
        fields = [
            "id",
            "name",
            "client_id",
            "client_type",
            "authorization_grant_type",
            "redirect_uris",
        ]
        read_only_fields = ["id", "client_id"]

    def validate_redirect_uris(self, value):
        """The serializer does not run the model's clean(), so the allowed schemes are checked here"""
        allowed = oauth2_settings.ALLOWED_REDIRECT_URI_SCHEMES
        if any(urlsplit(uri).scheme not in allowed for uri in value.split()):
            raise serializers.ValidationError(_("Redirect URIs must start with https://"))
        return value

    def validate(self, attrs):
        """Check the combination of settings, using the same rules as the Django admin"""
        instance = self.instance
        grant = attrs.get("authorization_grant_type", getattr(instance, "authorization_grant_type", None))
        client_type = attrs.get("client_type", getattr(instance, "client_type", None))
        redirect_uris = attrs.get("redirect_uris", getattr(instance, "redirect_uris", ""))

        if grant == Application.GRANT_CLIENT_CREDENTIALS and client_type != Application.CLIENT_CONFIDENTIAL:
            raise serializers.ValidationError(
                {"client_type": "Client credentials applications must be confidential."}
            )
        if grant == Application.GRANT_AUTHORIZATION_CODE and not redirect_uris.strip():
            raise serializers.ValidationError(
                {"redirect_uris": "At least one redirect URI is required for authorization code applications."}
            )
        return attrs
