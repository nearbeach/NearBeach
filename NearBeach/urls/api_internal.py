from django.urls import path
from NearBeach.views.api_v1.authentication import (
    authentication_api_view,
    forgotten_password_api_view,
    oidc_api_view,
    password_reset_api_view,
)
from NearBeach.views.api_v1.user import (
    user_initial_data_api_view,
)
from NearBeach.views.api_v1.profile import profile_api_view
from NearBeach.views.api_v1.page_not_found_api_view import PageNotFoundView
from NearBeach.views.api_v1.user import user_setting_api_view

urlpatterns = [
    path('authentication/', authentication_api_view.AuthenticationView.as_view(), name='authentication'),
    path('authentication/forgotten-password/', forgotten_password_api_view.ForgottenPasswordView.as_view(),
         name='authentication'),
    path('authentication/reset-password/', password_reset_api_view.PasswordResetView.as_view(), name='authentication'),
    path('authentication/oidc/providers/', oidc_api_view.OidcProvidersView.as_view(), name='oidc-providers'),
    path('authentication/oidc/<slug:slug>/login/', oidc_api_view.OidcLoginView.as_view(), name='oidc-login'),
    path('authentication/oidc/<slug:slug>/callback/', oidc_api_view.OidcCallbackView.as_view(), name='oidc-callback'),
    path('user/initial_data/', user_initial_data_api_view.UserInitialDataView.as_view(), name='user-initial-data'),
    path('user/setting/', user_setting_api_view.UserSettingViewSet.as_view(), name='user-setting'),
    path('profile/', profile_api_view.ProfileView.as_view(), name='profile'),
    path('profile/password/', profile_api_view.ProfilePasswordView.as_view(), name='profile-password'),
    path('profile/picture/', profile_api_view.ProfilePictureView.as_view(), name='profile-picture'),
    path('profile/two_factor/', profile_api_view.ProfileTwoFactorView.as_view(), name='profile-two-factor'),
    path('profile/two_factor/<slug:action>/', profile_api_view.ProfileTwoFactorActionView.as_view(),
         name='profile-two-factor-action'),
    path('profile/calendar_sync/', profile_api_view.ProfileCalendarSyncView.as_view(), name='profile-calendar-sync'),
    path('profile/calendar_sync/retry/', profile_api_view.ProfileCalendarSyncRetryView.as_view(),
         name='profile-calendar-sync-retry'),
    path('profile/calendar_sync/<slug:provider>/', profile_api_view.ProfileCalendarSyncProviderView.as_view(),
         name='profile-calendar-sync-provider'),
    path('profile/calendar_sync/<slug:provider>/connect/', profile_api_view.ProfileCalendarSyncConnectView.as_view(),
         name='profile-calendar-sync-connect'),
    path('profile/calendar_sync/<slug:provider>/callback/',
         profile_api_view.ProfileCalendarSyncCallbackView.as_view(), name='profile-calendar-sync-callback'),
    path('profile/oauth_applications/', profile_api_view.ProfileOAuthApplicationListView.as_view(),
         name='profile-oauth-applications'),
    path('profile/oauth_applications/<int:pk>/', profile_api_view.ProfileOAuthApplicationDetailView.as_view(),
         name='profile-oauth-application'),
    path('profile/oauth_applications/<int:pk>/regenerate_secret/',
         profile_api_view.ProfileOAuthApplicationSecretView.as_view(), name='profile-oauth-application-secret'),
    path("<path:_>", PageNotFoundView.as_view(), name="page_not_found"),
]
