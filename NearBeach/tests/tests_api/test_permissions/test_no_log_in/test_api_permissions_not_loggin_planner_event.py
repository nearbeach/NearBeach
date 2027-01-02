"""Role checks for the planner event endpoint - no_log_in.

Planner events are private to their owner, so every role can use the endpoint - what differs is whether the
user can read the object they link the event to. Fixture data: project 1 is admin only, project 2 belongs to
group 2. This role: not logged in. Event 999 does not exist.
"""
from rest_framework.test import APITestCase

from NearBeach.tests.utils.BaseApiClass import BaseApiClass


class ApiNoLogInPlannerEventPermissionTests(BaseApiClass, APITestCase):

    def test_api_permissions_not_loggin_planner_event(self):
        """Test - API no_log_in permissions for the planner event"""
        range_query = "?start=2026-12-01T00:00:00Z&end=2027-01-01T00:00:00Z"
        data_list = [
            #########
            # READ
            #########
            self.URLTest("/api/v1/planner_event/" + range_query, {}, 403, "GET"),
            self.URLTest("/api/v1/planner_event/999/", {}, 403, "GET"),
            #########
            # UPDATE
            #########
            self.URLTest("/api/v1/planner_event/999/", {"title": "Renamed"}, 403, "PATCH"),
            #########
            # CREATE
            #########
            self.URLTest("/api/v1/planner_event/", {"title": "Focus time", "start_date": "2026-12-14T09:00:00Z", "end_date": "2026-12-14T10:00:00Z", "project": 2}, 403, "POST"),
            self.URLTest("/api/v1/planner_event/", {"title": "Focus time", "start_date": "2026-12-14T09:00:00Z", "end_date": "2026-12-14T10:00:00Z", "project": 1}, 403, "POST"),
            #########
            # DELETE
            #########
            self.URLTest("/api/v1/planner_event/999/", {}, 403, "DELETE"),
        ]
        self._run_test_array(data_list)
