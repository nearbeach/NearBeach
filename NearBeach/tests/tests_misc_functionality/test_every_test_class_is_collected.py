"""Guard: every class with test_ methods must be a TestCase, or the runner silently skips it.

`BaseApiClass` is a plain mixin, so `class XTests(BaseApiClass)` on its own is never collected (this hid
every planner event test). Shared bases built on it stay plain on purpose, so a class is only flagged when
it defines its own test_ methods and nothing in the test package subclasses it.
"""
import importlib
import inspect
import pkgutil
import unittest

from django.test import SimpleTestCase

import NearBeach.tests


def _test_classes() -> list[type]:
    classes = []
    for module_info in pkgutil.walk_packages(NearBeach.tests.__path__, prefix="NearBeach.tests."):
        module = importlib.import_module(module_info.name)
        for _, cls in inspect.getmembers(module, inspect.isclass):
            if cls.__module__ == module.__name__:
                classes.append(cls)
    return classes


class EveryTestClassIsCollectedTests(SimpleTestCase):
    def test_classes_with_test_methods_are_test_cases_or_shared_bases(self):
        classes = _test_classes()
        uncollected = [
            f"{cls.__module__}.{cls.__qualname__}"
            for cls in classes
            if not issubclass(cls, unittest.TestCase)
            and any(name.startswith("test_") and callable(value) for name, value in vars(cls).items())
            and not any(other is not cls and issubclass(other, cls) for other in classes)
        ]

        self.assertEqual(uncollected, [], "Add APITestCase (or another TestCase) as a base class")
