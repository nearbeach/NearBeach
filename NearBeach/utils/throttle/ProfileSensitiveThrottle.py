from rest_framework.throttling import UserRateThrottle


class ProfileSensitiveThrottle(UserRateThrottle):
    """Limits password checks, 2FA codes and secret generation per signed-in user (AuthMinuteThrottle skips them)"""

    scope = "auth_minute"
