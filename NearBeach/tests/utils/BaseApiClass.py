from collections import namedtuple
from rest_framework.test import APIClient, APIRequestFactory
from unittest.mock import patch

from django.core.cache import cache


class BaseApiClass:
    """Abstracted Base Api class for testing

    A mixin, not a test case: list it before `APITestCase` on every concrete class
    (`class MyTests(BaseApiClass, APITestCase)`). Keeping it out of the TestCase tree means the
    test runner does not collect it as an empty test class.
    """
    fixtures = ["NearBeach_basic_setup.json"]
    username = ""
    password = ""
    URLTest = namedtuple(
        "URLTest",
        ["url", "data", "status_code", "method"],
        defaults=["", {}, 200, "GET"],
    )

    def setUp(self):
        """Method run on test start-up - sets up the test by logging in and providing the client and factory"""
        # Rolled back test data does not fire the signals that clear the cache
        cache.clear()

        self.client = APIClient()
        self.factory = APIRequestFactory()

        # Disable throttling for the auth endpoint during tests
        patcher = patch(
            "NearBeach.views.api_v1.authentication.authentication_api_view.AuthenticationView.throttle_classes",
            [],
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        # Same for the signed-in profile endpoints
        throttle_patcher = patch(
            "NearBeach.utils.throttle.ProfileSensitiveThrottle.ProfileSensitiveThrottle.allow_request",
            return_value=True,
        )
        throttle_patcher.start()
        self.addCleanup(throttle_patcher.stop)

        self._login_user()

    def _login_user(self):
        """Private Method for logging user in"""
        if self.username == "":
            # No username to log in with
            return

        response = self.client.post(
            "/api/v1/authentication/",
            {
                "username": self.username,
                "password": self.password,
                "otp_token": ""
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)

    def _run_test_array(self, data_list):
        """Private method to run all the tests"""
        for data in data_list:
            with self.subTest(data):
                if data.method == "GET":
                    response = self.client.get(
                        data.url,
                    )
                elif data.method == "POST":
                    response = self.client.post(
                        data.url,
                        data.data,
                    )
                elif data.method == "PUT":
                    response = self.client.put(
                        data.url,
                        data.data,
                        format="json"
                    )
                elif data.method == "PATCH":
                    response = self.client.patch(
                        data.url,
                        data.data,
                        format="json"
                    )
                elif data.method == "DELETE":
                    response = self.client.delete(
                        data.url,
                        data.data,
                        format="json"
                    )
                else:
                    AssertionError("Method Not allowed in API")

                self.assertEqual(response.status_code, data.status_code)
