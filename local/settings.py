"""
Django Settings for TESTING PURPOSES

Do not utilise this settings.py file for your own project. Even if it is not
a production environment.

This file is only for the automatic testing and is not built for server use.
"""

import os
import sys
from datetime import timedelta
from NearBeach import __version__ as version
from rest_framework.settings import api_settings

from dotenv import load_dotenv

load_dotenv()

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOGGING: dict = {}

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/2.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'jz0k8%ecl#k!z+(9+5(^do1w!11ysus21m41m@i9c#u)*vk($o'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0', '192.168.1.105']

KNOX_TOKEN_MODEL = 'knox.AuthToken'

# Application definition

INSTALLED_APPS = [
    'NearBeach.apps.NearBeachConfig',
    'rest_framework',
    'knox',
    'oauth2_provider',
    'django_vite',
    'silk',
    'drf_spectacular',
    'drf_spectacular_sidecar',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_otp',
    'django_otp.plugins.otp_static',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_email',
    'axes',
]

MIDDLEWARE = [
    'silk.middleware.SilkyMiddleware',
    'local.silk_profile_middleware.SilkProfileAllRequestsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'axes.middleware.AxesMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# Silk writes its own rows (and sometimes runs a clean-up query) on every request, which makes the query count tests
# flaky - so it only profiles when the server runs, not during `manage.py test`
if 'test' in sys.argv:
    MIDDLEWARE = [m for m in MIDDLEWARE if not m.startswith(('silk.', 'local.silk_'))]

ROOT_URLCONF = 'local.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# Database
# https://docs.djangoproject.com/en/2.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3'),
    }
}

# Cache - holds the permission lookups (NearBeach/utils/permission_cache.py) and the initial data lists.
# Without REDIS_URL Django uses a per-process memory cache: with several workers a permission change can take up to
# PERMISSION_CACHE_TTL seconds to reach the other workers. Set REDIS_URL (needs `pip install redis`) to share the
# cache between workers so changes apply at once.
if "REDIS_URL" in os.environ:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": os.environ["REDIS_URL"],
        }
    }

# Seconds a permission lookup is cached for. 0 turns the permission cache off.
PERMISSION_CACHE_TTL = int(os.environ.get("PERMISSION_CACHE_TTL", 300))

# Password validation
# https://docs.djangoproject.com/en/2.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


#####################################################################################################
### ACCOUNT LOCKOUT (django-axes)
#####################################################################################################
# AxesStandaloneBackend must stay first so locked out users are stopped before any other backend runs
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AXES_FAILURE_LIMIT = int(os.environ.get('AXES_FAILURE_LIMIT', 5))
AXES_COOLOFF_TIME = timedelta(minutes=int(os.environ.get('AXES_COOLOFF_MINUTES', 15)))
# Lock the username + IP pair, so a stranger can't lock a real user out from everywhere
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_CALLABLE = 'NearBeach.utils.axes_lockout.lockout_response'
# Axes' own tests of the login flow use the Django test client, which has no request to hand to axes
if 'test' in sys.argv:
    AXES_ENABLED = False


#####################################################################################################
### REST FRAMEWORK
#####################################################################################################
THROTTLE_AUTH_MINUTE = '10/minute'
THROTTLE_AUTH_HOUR = '100/hour'
THROTTLE_USER_MINUTE = '100/minute'
if "THROTTLE_AUTH_MINUTE" in os.environ:
    THROTTLE_AUTH_MINUTE = os.environ["THROTTLE_AUTH_MINUTE"]

if "THROTTLE_AUTH_HOUR" in os.environ:
    THROTTLE_AUTH_HOUR = os.environ["THROTTLE_AUTH_HOUR"]

if "THROTTLE_USER_MINUTE" in os.environ:
    THROTTLE_USER_MINUTE = os.environ["THROTTLE_USER_MINUTE"]

# How many reverse proxies sit in front of NearBeach. The login rate limits identify a visitor by their address, and
# can only trust the X-Forwarded-For header when they know how many proxies added to it. 0 ignores the header.
NUM_PROXIES = int(os.environ.get("NUM_PROXIES", 0))

# The public address of this NearBeach (e.g. https://nearbeach.example.com), used to build links in emails
SITE_URL = os.environ.get("SITE_URL", "")

# GDPR - how many days audit log entries are kept before `manage.py prune_audit` removes them. Audit entries hold
# personal data, so there is deliberately no "keep forever" default. 730 days (2 years) is a placeholder until the
# team confirms the period. Run prune_audit on a schedule (cron) - NearBeach has no task runner.
AUDIT_RETENTION_DAYS = int(os.environ.get("AUDIT_RETENTION_DAYS", 730))

# My Planner -> the user's own calendar (see Architecture.md > My Planner). A provider is offered in My Profile
# only when both its client id and secret are set.
GOOGLE_CALENDAR_CLIENT_ID = os.getenv("GOOGLE_CALENDAR_CLIENT_ID", "")
GOOGLE_CALENDAR_CLIENT_SECRET = os.getenv("GOOGLE_CALENDAR_CLIENT_SECRET", "")
MICROSOFT_CALENDAR_CLIENT_ID = os.getenv("MICROSOFT_CALENDAR_CLIENT_ID", "")
MICROSOFT_CALENDAR_CLIENT_SECRET = os.getenv("MICROSOFT_CALENDAR_CLIENT_SECRET", "")
MICROSOFT_CALENDAR_TENANT = os.getenv("MICROSOFT_CALENDAR_TENANT", "common")
# Fernet key for the stored refresh tokens (python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())").
# Falls back to a key derived from SECRET_KEY, so rotating SECRET_KEY then means users reconnect.
CALENDAR_TOKEN_KEY = os.getenv("CALENDAR_TOKEN_KEY", "")
# Push in a background thread after the commit. Tests set this to False to push inline.
CALENDAR_SYNC_ASYNC = 'test' not in sys.argv

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'NearBeach.utils.authentication.basic_authentication.TwoFactorSafeBasicAuthentication',
        'knox.auth.TokenAuthentication',
        'NearBeach.utils.oauth2.authentication.NearBeachOAuth2Authentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
        'NearBeach.utils.oauth2.permissions.OAuth2ScopePermission',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'auth_minute': THROTTLE_AUTH_MINUTE,
        'auth_hour': THROTTLE_AUTH_HOUR,
        'user': THROTTLE_USER_MINUTE,
        'anon': '1/min',
    },
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'NUM_PROXIES': NUM_PROXIES,
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 100,
}

# OAuth2 provider - lets other systems get bearer tokens for the API (see docs/003-administration-tasks/oauth2-api.rst)
LOGIN_URL = '/login/'

OAUTH2_PROVIDER = {
    'SCOPES': {
        'read': 'Read data you can see in NearBeach',
        'write': 'Create, change and delete data you have permission to change',
    },
    'DEFAULT_SCOPES': ['read'],
    'ACCESS_TOKEN_EXPIRE_SECONDS': 3600,
    'REFRESH_TOKEN_EXPIRE_SECONDS': 60 * 60 * 24 * 14,
    'ROTATE_REFRESH_TOKEN': True,
    'PKCE_REQUIRED': True,
    'ALLOWED_REDIRECT_URI_SCHEMES': ['https'],
}

# Knox API tokens never expire unless told to - set KNOX_TOKEN_TTL_HOURS to give them a lifetime
KNOX_TOKEN_TTL = timedelta(hours=int(os.environ["KNOX_TOKEN_TTL_HOURS"])) if "KNOX_TOKEN_TTL_HOURS" in os.environ else None

REST_KNOX = {
    'SECURE_HASH_ALGORITHM': 'hashlib.sha512',
    'AUTH_TOKEN_CHARACTER_LENGTH': 64,
    'TOKEN_TTL': KNOX_TOKEN_TTL,
    'USER_SERIALIZER': 'knox.serializers.UserSerializer',
    'TOKEN_LIMIT_PER_USER': None,
    'AUTO_REFRESH': False,
    'AUTO_REFRESH_MAX_TTL': None,
    'MIN_REFRESH_INTERVAL': 60,
    'AUTH_HEADER_PREFIX': 'Token',
    'EXPIRY_DATETIME_FORMAT': api_settings.DATETIME_FORMAT,
    'TOKEN_MODEL': 'NearBeach.ExtendsAuthToken',
}

# Internationalization
# https://docs.djangoproject.com/en/2.1/topics/i18n/

TIME_ZONE = 'UTC'

USE_I18N = True
LANGUAGE_CODE = 'en-us'
LANGUAGES = [
    ('en', 'English'),
    ('ja', 'Japanese'),
]

USE_L10N = True

USE_TZ = True

PROJECT_PATH = os.path.abspath(os.path.dirname(__file__))
PRIVATE_MEDIA_ROOT = os.path.join(PROJECT_PATH, 'private')
PRIVATE_MEDIA_SERVER = 'DefaultServer'
PRIVATE_MEDIA_URL = '/private/'

# Static files setup
# Check to see if we are importing Azure Credentials
if "CLOUDFLARE_ACCOUNT_ID" in os.environ:
    # Get the cloudflare account id
    CLOUDFLARE_ACCOUNT_ID = os.environ["CLOUDFLARE_ACCOUNT_ID"]

    # Setup the variables for the django-storages
    AWS_ACCESS_KEY_ID: str | None = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_STORAGE_BUCKET_NAME = os.getenv("AWS_STORAGE_BUCKET_NAME")
    AWS_DEFAULT_ACL = 'public-read'
    AWS_S3_REGION_NAME = 'auto'
    AWS_LOCATION = F"{version}"
    AWS_S3_ENDPOINT_URL: str | None = F"https://{CLOUDFLARE_ACCOUNT_ID}.r2.cloudflarestorage.com"

    # To use a selfsigned cert you can put the path to the cert bundle
    # here e.g. AWS_VERIFY_TLS = path/to/cert/bundle.pem
    # AWS_VERIFY_TLS = False

    # AWS_CONFIG can be used to set configure the botocore config
    # see https://botocore.amazonaws.com/v1/documentation/api/latest/reference/config.html

    # Defining STORAGES
    STORAGES = {"staticfiles": {"BACKEND": "storages.backends.s3boto3.S3StaticStorage"}}

    STATIC_URL = '/static/'
    STATIC_ROOT = os.path.join(BASE_DIR, 'NearBeach/static/')
else:
    STATIC_URL = '/static/'
    STATIC_ROOT = os.path.join(BASE_DIR, 'NearBeach/static/')

STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "NearBeach/static/NearBeach")
]

# Check to see if we are importing AWS credentials
if "AWS_ACCESS_KEY_ID" in os.environ and "CLOUDFLARE_ACCOUNT_ID" not in os.environ:
    AWS_ACCESS_KEY_ID = os.environ["AWS_ACCESS_KEY_ID"]
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    AWS_STORAGE_BUCKET_NAME = os.getenv("AWS_STORAGE_BUCKET_NAME")
    AWS_S3_ENDPOINT_URL = os.getenv("AWS_S3_ENDPOINT_URL")

# Check to see if we are importing Azure Credentials
if "AZURE_STORAGE_CONNECTION_STRING" in os.environ:
    AZURE_STORAGE_CONNECTION_STRING = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
    AZURE_STORAGE_CONTAINER_NAME = os.getenv("AZURE_STORAGE_CONTAINER_NAME")

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media/')

MAX_FILE_SIZE_UPLOAD = 104857600
if "MAX_FILE_SIZE_UPLOAD" in os.environ:
    # Compared against the upload size in bytes, so it has to be an int
    MAX_FILE_SIZE_UPLOAD = int(os.environ["MAX_FILE_SIZE_UPLOAD"])

# If user wants to use a custom auth user model
# Requested in Issue-533
if "OVERRIDE_AUTH_USER_MODEL" in os.environ:
    AUTH_USER_MODEL = os.environ["OVERRIDE_AUTH_USER_MODEL"]

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_USE_TLS = False
EMAIL_HOST = os.getenv('SMTP_EMAIL_HOST')
EMAIL_PORT = os.getenv('SMTP_EMAIL_PORT')
EMAIL_HOST_USER = os.getenv('SMTP_EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.getenv('SMTP_EMAIL_HOST_PASSWORD')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER

# DRF - drf-spectacular
SPECTACULAR_SETTINGS = {
    'TITLE': 'NearBeach API',
    'DESCRIPTION': """
# NearBeach API Guide

NearBeach is an open source project management system, built using Django for the backend, and VueJS for the frontend.

The following documentation covers all API endpoints for NearBeach. You can use these endpoints to help;
- **C**reate objects
- **R**ead objects
- **U**pdate objects
- **D**elete objects

# Features

- **Basic Organisation/Customer**: Users will be able to gather information on Organisations/Customers
- **Customer Requirements**: Users will be able to gather requirements from customers
- **Kanban Board**: Users will be able to track tasks within a kanban board
- **Project/Tasks**: Users will be able to create projects/tasks
- **Request for Change**: Users will be able to setup a RFC for deployment processes

# Helpful Links

[NearBeach Documentation Guide](https://nearbeach.readthedocs.io/en/latest/)

[Discord](https://discord.gg/64uhRztS6n)

[Self-hosting](https://nearbeach.org/self-hosting/)

[Source Code](https://github.com/NearBeach/NearBeach)
    """,
    'VERSION': '0.0.1',
    'SERVE_INCLUDE_SCHEMA': False,
    'SERVE_PERMISSIONS': ['rest_framework.permissions.IsAuthenticated'],
    'SWAGGER_UI_DIST': 'SIDECAR',  # shorthand to use the sidecar instead
    'SWAGGER_UI_FAVICON_HREF': 'SIDECAR',
    'REDOC_DIST': 'SIDECAR',
    # Only bearer tokens are advertised in the API docs - session, basic and Knox auth stay out of them
    'AUTHENTICATION_WHITELIST': ['NearBeach.utils.oauth2.authentication.NearBeachOAuth2Authentication'],
    'OAUTH2_FLOWS': ['clientCredentials', 'authorizationCode'],
    'OAUTH2_AUTHORIZATION_URL': '/o/authorize/',
    'OAUTH2_TOKEN_URL': '/o/token/',
    'OAUTH2_REFRESH_URL': '/o/token/',
    'POSTPROCESSING_HOOKS': [
        'drf_spectacular.hooks.postprocess_schema_enums',
        'NearBeach.api_docs.hooks.make_conditional_fields_optional',
    ],
    # OTHER SETTINGS
}

# NEW SETTINGS TO PORT OVER TO DJANGO

# One time passwords
OTP_EMAIL_SUBJECT = 'NearBeach 2FA'
OTP_EMAIL_BODY_HTML_TEMPLATE_PATH = 'NearBeach/authentication/two_factor_authentication_email.html'

DJANGO_VITE = {
    "default": {
        "dev_mode": True,
    }
}

DJANGO_VITE_STATIC_URL_PREFIX = 'bundler'

PASSWORD_RESET_TIMEOUT = 300
APPEND_SLASH = True

# Silk profiling (dev only) - UI at /silk/
SILKY_PYTHON_PROFILER = True
SILKY_MAX_RECORDED_REQUESTS = 1000
SILKY_MAX_REQUEST_BODY_SIZE = 64  # KB
SILKY_MAX_RESPONSE_BODY_SIZE = 64  # KB
