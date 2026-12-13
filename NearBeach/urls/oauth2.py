"""URL patterns for NearBeach's OAuth2 provider

Only the protocol endpoints are exposed. django-oauth-toolkit's own application management pages are left out on
purpose. A signed-in user manages their own applications in My Profile (/api/v1/profile/oauth_applications/, owned by
and acting as that user only); service-user applications for integrations are still registered in the Django admin site.
"""
from django.urls import path
from oauth2_provider import views

from NearBeach.utils.oauth2.views import ThrottledTokenView

app_name = "oauth2_provider"

urlpatterns = [
    path("authorize/", views.AuthorizationView.as_view(), name="authorize"),
    path("token/", ThrottledTokenView.as_view(), name="token"),
    path("revoke_token/", views.RevokeTokenView.as_view(), name="revoke-token"),
]
