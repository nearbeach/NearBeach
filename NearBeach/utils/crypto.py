"""Symmetric encryption for secrets NearBeach has to read back, such as calendar refresh tokens"""

import base64
import hashlib
import logging
from typing import Any, Optional

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models

logger = logging.getLogger(__name__)


def _fernet() -> Fernet:
    """CALENDAR_TOKEN_KEY when set, otherwise a key derived from SECRET_KEY"""
    key: Optional[str] = getattr(settings, "CALENDAR_TOKEN_KEY", None)
    if key:
        return Fernet(key.encode())

    digest = hashlib.sha256(f"nearbeach-token-key:{settings.SECRET_KEY}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    """Empty string when the value can not be read (e.g. the key changed) - the user has to reconnect"""
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken:
        logger.warning("Could not decrypt a stored token - was CALENDAR_TOKEN_KEY or SECRET_KEY changed?")
        return ""


class EncryptedTextField(models.TextField):
    """A text field stored encrypted. Reads give back the plain value"""

    def from_db_value(self, value: Optional[str], expression: Any, connection: Any) -> Optional[str]:
        if value in (None, ""):
            return value
        return decrypt(value)

    def get_prep_value(self, value: Any) -> Any:
        value = super().get_prep_value(value)
        if value in (None, ""):
            return value
        return encrypt(str(value))
