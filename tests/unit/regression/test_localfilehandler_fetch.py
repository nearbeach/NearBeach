"""
Regression test for the LocalFileHandler.fetch() stored-XSS fix.

Plain Django SimpleTestCase: no database, no migrations. Only the class
under test is exercised with a temporary directory and a fake document.
The allowlist constant below is the exact one the fix enforces.
"""

import mimetypes
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from django.test import SimpleTestCase

from NearBeach.views.document_views import LocalFileHandler

INLINE_CONTENT_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}

class TestLocalFileHandlerFetch(SimpleTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        handler = LocalFileHandler(
            SimpleNamespace(PRIVATE_MEDIA_ROOT=self._tmp.name)
        )
        self.addCleanup(self._tmp.cleanup)
        self.handler = handler

    def _document(self, file_name, description="test document"):
        """The view code only reads str(document_results.document) and
        document_results.document_description, so a plain namespace is
        enough and no database row is needed."""
        relative_path = Path("private") / "doc-key" / file_name
        target = Path(self.handler.root) / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"content")
        return SimpleNamespace(
            document=relative_path,
            document_description=description,
        )

    def test_html_is_served_as_attachment(self):
        document = self._document("notes.html", description="notes.html")
        response = self.handler.fetch(document)

        self.assertTrue(response["Content-Disposition"].startswith("attachment"))
        self.assertIn("notes.html", response["Content-Disposition"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        response.close()

    def test_svg_is_served_as_attachment(self):
        """SVG can carry script; even if guess_type returns image/svg+xml
        it must still be forced to download because it is outside the
        allowlist."""
        document = self._document("drawing.svg", description="drawing.svg")
        response = self.handler.fetch(document)

        self.assertTrue(response["Content-Disposition"].startswith("attachment"))
        self.assertIn("drawing.svg", response["Content-Disposition"])
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        response.close()

    def test_unknown_extension_is_served_as_attachment(self):
        document = self._document("payload.unknown-ext")
        response = self.handler.fetch(document)

        self.assertTrue(response["Content-Disposition"].startswith("attachment"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        response.close()

    def test_png_is_served_inline_with_correct_content_type(self):
        document = self._document("photo.png")
        response = self.handler.fetch(document)

        content_type, _ = mimetypes.guess_type("photo.png")
        self.assertIn(content_type, INLINE_CONTENT_TYPES)
        self.assertEqual(response["Content-Type"], content_type)
        disposition = response.get("Content-Disposition", "")
        self.assertFalse(disposition.startswith("attachment"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        response.close()

    def test_every_allowlisted_raster_type_is_inline(self):
        for file_name, expected in (
            ("a.png", "image/png"),
            ("b.jpg", "image/jpeg"),
            ("c.gif", "image/gif"),
            ("d.webp", "image/webp"),
        ):
            with self.subTest(file_name=file_name):
                document = self._document(file_name)
                response = self.handler.fetch(document)

                guessed, _ = mimetypes.guess_type(file_name)
                self.assertEqual(guessed, expected)
                self.assertEqual(response["Content-Type"], expected)
                disposition = response.get("Content-Disposition", "")
                self.assertFalse(disposition.startswith("attachment"))
                self.assertEqual(response["X-Content-Type-Options"], "nosniff")
                response.close()

    def test_nosniff_present_on_all_branched_paths(self):
        for file_name in ("notes.html", "photo.png"):
            with self.subTest(file_name=file_name):
                document = self._document(file_name)
                response = self.handler.fetch(document)

                self.assertEqual(response["X-Content-Type-Options"], "nosniff")
                response.close()

if __name__ == "__main__":
    unittest.main()
