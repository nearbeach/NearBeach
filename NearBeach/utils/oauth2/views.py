from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from oauth2_provider.views import TokenView

from NearBeach.utils.throttle.AuthHourThrottle import AuthHourThrottle
from NearBeach.utils.throttle.AuthMinuteThrottle import AuthMinuteThrottle


# API clients have no CSRF cookie. The library exempts TokenView.dispatch, so overriding it has to exempt it again
@method_decorator(csrf_exempt, name="dispatch")
class ThrottledTokenView(TokenView):
    """The token endpoint, held to the same rate limits as the login endpoint to slow down credential guessing"""

    def dispatch(self, request, *args, **kwargs):
        for throttle in (AuthMinuteThrottle(), AuthHourThrottle()):
            if not throttle.allow_request(request, self):
                return JsonResponse({"error": "too_many_requests"}, status=429)

        return super().dispatch(request, *args, **kwargs)
