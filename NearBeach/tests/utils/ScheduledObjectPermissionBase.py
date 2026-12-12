import datetime

from NearBeach.models.misc.misc import ObjectTemplate, ObjectTemplateGroup, ScheduledObject
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from NearBeach.utils.enums.object_enums import ObjectTemplateType


class ScheduledObjectPermissionBase(BaseApiClass):
    """Seeds two scheduled objects and checks one role against a table of expected statuses.

    Fixture ids: group 1 (Administration), group 2 (QA Team). `self.so_admin` is shared with group 1 only,
    `self.so_qa` with group 2 only.
    """

    def setUp(self):
        super().setUp()
        self.so_admin = self._seed("Admin schedule", 1)
        self.so_qa = self._seed("QA schedule", 2)

    @staticmethod
    def _seed(title, group_id):
        template = ObjectTemplate.objects.create(
            type=ObjectTemplateType.TASK,
            json={
                "description": "",
                "organisation": None,
                "start_date": "2026-01-01T09:00:00+00:00",
                "end_date": "2026-01-01T10:00:00+00:00",
            },
            change_user_id=1,
            creation_user_id=1,
        )
        ObjectTemplateGroup.objects.create(
            object_template=template, group_id=group_id, change_user_id=1, creation_user_id=1,
        )
        return ScheduledObject.objects.create(
            title=title,
            frequency="Weekly",
            frequency_attribute={"day_of_the_week": "monday"},
            start_date=datetime.date(2026, 1, 1),
            object_template=template,
            change_user_id=1,
            creation_user_id=1,
        )

    def run_matrix(self, expected):
        """expected maps: list, retrieve_admin, retrieve_qa, retrieve_missing, create, patch_admin, patch_qa,
        patch_missing, delete_admin, delete_qa, delete_missing -> status code"""
        body = {
            "title": "API schedule",
            "object_type": "task",
            "object_start_date": "2026-01-01T09:00:00Z",
            "object_end_date": "2026-01-01T10:00:00Z",
            "frequency": "Weekly",
            "frequency_attribute": {"day_of_the_week": "monday"},
            "start_date": "2026-01-01",
            "group_list": [2],
        }
        base = "/api/v1/scheduled_object/"
        rows = [
            ("list", "get", base, None),
            ("retrieve_admin", "get", f"{base}{self.so_admin.pk}/", None),
            ("retrieve_qa", "get", f"{base}{self.so_qa.pk}/", None),
            ("retrieve_missing", "get", f"{base}999999/", None),
            ("create", "post", base, body),
            ("patch_admin", "patch", f"{base}{self.so_admin.pk}/", {"title": "Changed"}),
            ("patch_qa", "patch", f"{base}{self.so_qa.pk}/", {"title": "Changed"}),
            ("patch_missing", "patch", f"{base}999999/", {"title": "Changed"}),
            ("delete_admin", "delete", f"{base}{self.so_admin.pk}/", None),
            ("delete_qa", "delete", f"{base}{self.so_qa.pk}/", None),
            ("delete_missing", "delete", f"{base}999999/", None),
        ]
        for name, method, url, data in rows:
            with self.subTest(name):
                response = getattr(self.client, method)(url, data, format="json") if data is not None \
                    else getattr(self.client, method)(url)
                self.assertEqual(response.status_code, expected[name], response.content)
