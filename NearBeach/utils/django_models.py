"""Accessors for the Django model members whose names start with an underscore.

`_meta`, `_default_manager` and `_base_manager` are documented, public Django API: the underscore only stops the names
clashing with a model's own field names. Static analysis (pylint W0212) cannot know that, so the access lives here, in
one place with one explained suppression, and the rest of the code stays free of protected-member access.
"""

from typing import Any, Union

from django.db import models
from django.db.models.options import Options

ModelOrInstance = Union[type[models.Model], models.Model]


def model_meta(model: ModelOrInstance) -> "Options[Any]":
    """The model's `_meta` options (fields, relations, verbose names, ...) from a model class or an instance"""
    return model._meta  # skipcq: PYL-W0212


def default_manager(model: type[models.Model]) -> "models.Manager[Any]":
    """The manager Django uses by default for the model (`_default_manager`)"""
    return model._default_manager  # skipcq: PYL-W0212


def base_manager(model: type[models.Model]) -> "models.Manager[Any]":
    """The plain manager that also sees rows the default manager may hide (`_base_manager`)"""
    return model._base_manager  # skipcq: PYL-W0212
