"""Tests for POST/DELETE /api/v1/profile/picture/ - the picture is a private Document linked by UserProfilePicture."""
import io
import tempfile
from types import SimpleNamespace
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image

from NearBeach.models import UserProfilePicture
from NearBeach.models.document.document import Document
from NearBeach.services.document.file_handler.LocalFileHandler import LocalFileHandler
from NearBeach.tests.utils.BaseApiClass import BaseApiClass
from rest_framework.test import APITestCase

URL = "/api/v1/profile/picture/"


def png(name="me.png", size=(8, 8)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class ProfilePictureTests(BaseApiClass, APITestCase):
    username = "admin"
    password = "Test1234$"

    def setUp(self):
        super().setUp()
        # Keep uploaded files out of the real private folder
        self.media = tempfile.TemporaryDirectory()
        self.addCleanup(self.media.cleanup)
        # Always use a local handler: the real one follows .env and may be S3/Azure
        handler = LocalFileHandler(SimpleNamespace(PRIVATE_MEDIA_ROOT=self.media.name))
        for target in (
            "NearBeach.services.profile.ProfileService.FILE_HANDLER",
            "NearBeach.views.private_document.private_document_views.FILE_HANDLER",
        ):
            patcher = mock.patch(target, handler)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_upload_sets_the_picture_and_returns_its_path(self):
        response = self.client.post(URL, {"file": png()}, format="multipart")

        self.assertEqual(response.status_code, 200)
        picture = UserProfilePicture.objects.get(username__username="admin")
        self.assertEqual(response.data["profile_picture_path"], f"/private/{picture.document.key}/")

    def test_picture_can_be_downloaded_through_the_private_url(self):
        self.client.post(URL, {"file": png()}, format="multipart")
        path = self.client.get("/api/v1/profile/").data["profile_picture_path"]

        self.assertEqual(self.client.get(path).status_code, 200)

    def test_replacing_keeps_one_row_and_soft_deletes_the_old_document(self):
        self.client.post(URL, {"file": png("one.png")}, format="multipart")
        first = UserProfilePicture.objects.get(username__username="admin").document.key

        self.client.post(URL, {"file": png("two.png")}, format="multipart")

        self.assertEqual(UserProfilePicture.objects.filter(username__username="admin").count(), 1)
        self.assertTrue(Document.objects.get(key=first).is_deleted)

    def test_non_images_are_rejected_and_nothing_saved(self):
        fake = SimpleUploadedFile("evil.png", b"not really an image", content_type="image/png")

        response = self.client.post(URL, {"file": fake}, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(UserProfilePicture.objects.filter(username__username="admin").exists())

    def test_too_large_pictures_are_rejected(self):
        with override_settings():
            from NearBeach.services.profile import ProfileService as module
            original = module.MAX_PROFILE_PICTURE_BYTES
            module.MAX_PROFILE_PICTURE_BYTES = 10
            self.addCleanup(setattr, module, "MAX_PROFILE_PICTURE_BYTES", original)
            response = self.client.post(URL, {"file": png()}, format="multipart")

        self.assertEqual(response.status_code, 400)

    def test_delete_removes_the_picture(self):
        self.client.post(URL, {"file": png()}, format="multipart")

        response = self.client.delete(URL)

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["profile_picture"])
        self.assertFalse(UserProfilePicture.objects.filter(username__username="admin").exists())

    def test_delete_without_a_picture_is_404(self):
        self.assertEqual(self.client.delete(URL).status_code, 404)
