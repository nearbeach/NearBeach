from django.http import HttpResponseRedirect
from drf_spectacular.utils import extend_schema
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from NearBeach.services.profile.CalendarSyncProfileService import CalendarSyncProfileService
from NearBeach.services.profile.OAuthApplicationService import OAuthApplicationService
from NearBeach.services.profile.ProfileService import ProfileService
from NearBeach.services.profile.TwoFactorService import TwoFactorService
from NearBeach.utils.throttle.ProfileSensitiveThrottle import ProfileSensitiveThrottle


@extend_schema(exclude=True)
class ProfileBaseView(APIView):
    """Profile endpoints are for the signed-in person only: session login (with CSRF), never an API token"""

    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = None

    @staticmethod
    def respond(result) -> Response:
        data, http_status = result
        return Response(data=data, status=http_status)


class ProfileView(ProfileBaseView):
    def get(self, request, *args, **kwargs):
        return self.respond(ProfileService.get(request))

    def patch(self, request, *args, **kwargs):
        return self.respond(ProfileService.update(request))


class ProfilePasswordView(ProfileBaseView):
    throttle_classes = [ProfileSensitiveThrottle]

    def post(self, request, *args, **kwargs):
        return self.respond(ProfileService.change_password(request))


class ProfilePictureView(ProfileBaseView):
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request, *args, **kwargs):
        return self.respond(ProfileService.set_picture(request))

    def delete(self, request, *args, **kwargs):
        return self.respond(ProfileService.delete_picture(request))


class ProfileTwoFactorView(ProfileBaseView):
    def get(self, request, *args, **kwargs):
        return self.respond(TwoFactorService.get_status(request))


class ProfileTwoFactorActionView(ProfileBaseView):
    """POST profile/two_factor/<action>/ - every action is throttled, as they check codes and passwords"""

    throttle_classes = [ProfileSensitiveThrottle]

    ACTIONS = {
        "totp_begin": TwoFactorService.totp_begin,
        "totp_confirm": TwoFactorService.totp_confirm,
        "email_begin": TwoFactorService.email_begin,
        "email_confirm": TwoFactorService.email_confirm,
        "disable": TwoFactorService.disable,
        "recovery_codes": TwoFactorService.regenerate_recovery_codes,
    }

    def post(self, request, action: str, *args, **kwargs):
        handler = self.ACTIONS.get(action)
        if handler is None:
            return Response(status=404)
        return self.respond(handler(request))


class ProfileOAuthApplicationListView(ProfileBaseView):
    def get(self, request, *args, **kwargs):
        return self.respond(OAuthApplicationService.get_list(request))

    def post(self, request, *args, **kwargs):
        return self.respond(OAuthApplicationService.create(request))


class ProfileOAuthApplicationDetailView(ProfileBaseView):
    def patch(self, request, pk, *args, **kwargs):
        return self.respond(OAuthApplicationService.update(request, pk))

    def delete(self, request, pk, *args, **kwargs):
        return self.respond(OAuthApplicationService.delete(request, pk))


class ProfileOAuthApplicationSecretView(ProfileBaseView):
    throttle_classes = [ProfileSensitiveThrottle]

    def post(self, request, pk, *args, **kwargs):
        return self.respond(OAuthApplicationService.regenerate_secret(request, pk))


class ProfileCalendarSyncView(ProfileBaseView):
    def get(self, request, *args, **kwargs):
        return self.respond(CalendarSyncProfileService.get(request))

    def patch(self, request, *args, **kwargs):
        return self.respond(CalendarSyncProfileService.update(request))


class ProfileCalendarSyncRetryView(ProfileBaseView):
    throttle_classes = [ProfileSensitiveThrottle]

    def post(self, request, *args, **kwargs):
        return self.respond(CalendarSyncProfileService.retry(request))


class ProfileCalendarSyncProviderView(ProfileBaseView):
    def delete(self, request, provider: str, *args, **kwargs):
        return self.respond(CalendarSyncProfileService.disconnect(request, provider))


class ProfileCalendarSyncConnectView(ProfileBaseView):
    """GET profile/calendar_sync/<provider>/connect/ - a browser navigation, so it answers with a redirect"""

    throttle_classes = [ProfileSensitiveThrottle]

    def get(self, request, provider: str, *args, **kwargs):
        return HttpResponseRedirect(CalendarSyncProfileService.connect_url(request, provider))


class ProfileCalendarSyncCallbackView(ProfileBaseView):
    """Where Google/Microsoft send the browser back to"""

    throttle_classes = [ProfileSensitiveThrottle]

    def get(self, request, provider: str, *args, **kwargs):
        return HttpResponseRedirect(CalendarSyncProfileService.finish_connect(request, provider))
