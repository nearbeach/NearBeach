"""Module providing enums for user themes"""

from django.db import models
from django.utils.translation import gettext_lazy as _


class Theme(models.TextChoices):
    """The themes a user can choose from"""

    LIGHT = "light", _("Light")
    DARK = "dark", _("Dark")
