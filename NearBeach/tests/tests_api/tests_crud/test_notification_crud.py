"""Notification endpoints - behaviour. Fixture: notification 1 (location all, runs to 2099); admin is a superuser."""
from datetime import timedelta

from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from NearBeach.models.misc.misc import Notification
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase


def payload(**overrides):
    now = timezone.now()
    return {
        "header": "Release",
        "message": "New version on Friday",
        "start_date": (now - timedelta(days=1)).isoformat(),
        "end_date": (now + timedelta(days=1)).isoformat(),
        "location": "dashboard",
        **overrides,
    }


class NotificationCrudTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def test_create_retrieve_update_delete(self):
        response = self.client.post("/api/v1/notification/", payload(), format="json")
        self.assertEqual(response.status_code, 201)
        url = f"/api/v1/notification/{response.data['id']}/"

        self.assertEqual(self.client.get(url).data["header"], "Release")

        response = self.client.patch(url, {"header": "Renamed", "location": "login"}, format="json")
        self.assertEqual((response.status_code, response.data["header"], response.data["location"]), (200, "Renamed", "login"))

        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_invalid_create_is_400_with_field_errors(self):
        response = self.client.post("/api/v1/notification/", payload(header=""), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("header", response.data)

    def test_list_is_paginated_and_searchable(self):
        self.client.post("/api/v1/notification/", payload(header="Searchable thing"), format="json")

        everything = self.client.get("/api/v1/notification/")
        found = self.client.get("/api/v1/notification/?search=searchable")

        self.assertEqual(everything.status_code, 200)
        self.assertIn("results", everything.data)
        self.assertEqual([n["header"] for n in found.data["results"]], ["Searchable thing"])

    def test_list_query_count_does_not_grow_with_rows(self):
        def count():
            with CaptureQueriesContext(connection) as queries:
                self.assertEqual(self.client.get("/api/v1/notification/").status_code, 200)
            return len(queries)

        count()  # warms caches
        small = count()
        for index in range(5):
            self.client.post("/api/v1/notification/", payload(header=f"Row {index}"), format="json")

        self.assertEqual(small, count())

    def test_active_returns_only_what_is_showing_for_the_location(self):
        now = timezone.now()
        self.client.post("/api/v1/notification/", payload(header="Dash", location="dashboard"), format="json")
        self.client.post("/api/v1/notification/", payload(header="Login", location="login"), format="json")
        self.client.post(
            "/api/v1/notification/",
            payload(header="Old", start_date=(now - timedelta(days=3)).isoformat(),
                    end_date=(now - timedelta(days=2)).isoformat()),
            format="json",
        )

        dashboard = self.client.get("/api/v1/notification/active/?location=dashboard")
        default = self.client.get("/api/v1/notification/active/")

        headers = sorted(n["header"] for n in dashboard.data)
        self.assertEqual(headers, ["A simple notification for everyone", "Dash"])
        self.assertEqual(default.data, dashboard.data)
        self.assertEqual(self.client.get("/api/v1/notification/active/?location=bad").status_code, 400)

    def test_deleted_notification_is_not_shown(self):
        self.client.delete("/api/v1/notification/1/")

        self.assertEqual(self.client.get("/api/v1/notification/active/").data, [])
        self.assertTrue(Notification.objects.get(pk=1).is_deleted)


class NotificationPublicLoginTests(BaseApiClass, APITestCase):
    """Nobody is logged in"""

    def test_login_endpoint_shows_only_id_header_and_message(self):
        response = self.client.get("/api/v1/notification/login/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(set(response.data[0]), {"id", "header", "message"})

    def test_login_endpoint_hides_dashboard_only_notifications(self):
        Notification.objects.update(location="dashboard")

        self.assertEqual(self.client.get("/api/v1/notification/login/").data, [])

    def test_login_endpoint_is_not_throttled_per_visit(self):
        for _ in range(5):
            self.assertEqual(self.client.get("/api/v1/notification/login/").status_code, 200)

    def test_nothing_else_is_public(self):
        for url in ("/api/v1/notification/", "/api/v1/notification/1/", "/api/v1/notification/active/"):
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 403)
