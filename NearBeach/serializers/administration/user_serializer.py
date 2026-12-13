"""Serializers for administering users"""
from typing import Any, Dict, Optional

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers


def _validate_new_password(password: str, user: Optional[User]) -> str:
    """Run Django's password validators, turning their errors into field errors"""
    try:
        validate_password(password, user=user)
    except DjangoValidationError as error:
        raise serializers.ValidationError(list(error.messages)) from error

    return password


class UserAdminSerializer(serializers.ModelSerializer):
    """A user, as an administrator sees them. `password1`/`password2` are only read when creating."""
    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    last_login = serializers.DateTimeField(read_only=True)
    password1 = serializers.CharField(write_only=True, required=False, max_length=128, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, required=False, max_length=128, trim_whitespace=False)

    def get_fields(self) -> Dict[str, Any]:
        fields = super().get_fields()

        # A username identifies the person everywhere (audit log, tokens), so it is chosen once
        if self.instance is not None:
            fields["username"].read_only = True

        return fields

    @staticmethod
    def validate_username(value: str) -> str:
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError(_("A user with this username already exists."))

        return value

    def validate(self, attrs: Dict[str, Any]) -> Dict[str, Any]:
        if self.instance is not None:
            # Passwords change through their own endpoint
            attrs.pop("password1", None)
            attrs.pop("password2", None)
            return attrs

        errors: Dict[str, Any] = {}
        if not attrs.get("email"):
            errors["email"] = [_("This field is required.")]
        if "password1" not in attrs:
            errors["password1"] = [_("This field is required.")]
        elif attrs["password1"] != attrs.get("password2"):
            errors["password2"] = [_("The two passwords do not match.")]
        else:
            candidate = User(
                username=attrs.get("username", ""),
                email=attrs.get("email", ""),
                first_name=attrs.get("first_name", ""),
                last_name=attrs.get("last_name", ""),
            )
            try:
                _validate_new_password(attrs["password1"], candidate)
            except serializers.ValidationError as error:
                errors["password1"] = error.detail

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data: Dict[str, Any]) -> User:
        password = validated_data.pop("password1")
        validated_data.pop("password2", None)

        user = User(**validated_data)
        user.set_password(password)
        user.save()

        return user

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
            "is_superuser",
            "last_login",
            "password1",
            "password2",
        ]
        extra_kwargs = {
            "first_name": {"required": False, "allow_blank": True},
            "last_name": {"required": False, "allow_blank": True},
        }


class UserPasswordSerializer(serializers.Serializer):
    """The new password for a user - the user (from context) is used to reject passwords that resemble their details"""
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

    def validate_password(self, value: str) -> str:
        return _validate_new_password(value, self.context.get("user"))
