import tempfile
import unittest
import warnings
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

from tools.patch_lovejs_fullscreen.archive import patch_archive


class PatchArchiveTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary_directory.cleanup)

        self.archive_path = Path(self.temporary_directory.name) / "game.zip"

    def read_entries(self) -> list[tuple[ZipInfo, bytes]]:
        with ZipFile(self.archive_path, "r") as archive:
            return [(item, archive.read(item)) for item in archive.infolist()]

    def write_archive(
        self,
        entries: list[tuple[str | ZipInfo, bytes]],
        comment: bytes = b"",
    ) -> None:
        with ZipFile(self.archive_path, "w") as archive:
            archive.comment = comment

            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)

                for item, content in entries:
                    archive.writestr(item, content)

    def test_replaces_function_in_the_only_index_html(self) -> None:
        index = ZipInfo("game/index.html", date_time=(2024, 1, 2, 3, 4, 6))
        index.comment = b"index comment"
        index.external_attr = 0o100644 << 16

        self.write_archive(
            [
                ("game/data.bin", b"\x00\x01"),
                (index, b"before old function after"),
            ],
            comment=b"archive comment",
        )

        with patch(
            "tools.patch_lovejs_fullscreen.archive.find_function",
            return_value=(7, 19),
        ) as find_function:
            patch_archive(self.archive_path, "new function\n")

        find_function.assert_called_once_with(
            "before old function after",
            "goFullScreen",
        )
        with ZipFile(self.archive_path, "r") as archive:
            self.assertEqual(archive.comment, b"archive comment")
            self.assertEqual(archive.read("game/data.bin"), b"\x00\x01")
            self.assertEqual(
                archive.read("game/index.html"),
                b"before new function\n after",
            )

            patched_index = archive.getinfo("game/index.html")
            self.assertEqual(patched_index.date_time, index.date_time)
            self.assertEqual(patched_index.comment, index.comment)
            self.assertEqual(patched_index.external_attr, index.external_attr)

    def test_preserves_entries_with_duplicate_names(self) -> None:
        self.write_archive(
            [
                ("game/duplicate.txt", b"first"),
                ("game/duplicate.txt", b"second"),
                ("game/index.html", b"function"),
            ]
        )

        with patch(
            "tools.patch_lovejs_fullscreen.archive.find_function",
            return_value=(0, 8),
        ):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)

                patch_archive(self.archive_path, "replacement")

        entries = self.read_entries()
        self.assertEqual(
            [(item.filename, content) for item, content in entries],
            [
                ("game/duplicate.txt", b"first"),
                ("game/duplicate.txt", b"second"),
                ("game/index.html", b"replacement"),
            ],
        )

    def test_rejects_archive_without_index_html(self) -> None:
        self.write_archive([("game/other.html", b"content")])

        original = self.archive_path.read_bytes()

        with patch(
            "tools.patch_lovejs_fullscreen.archive.find_function"
        ) as find_function:
            with self.assertRaisesRegex(RuntimeError, "found 0"):
                patch_archive(self.archive_path, "replacement")

        find_function.assert_not_called()
        self.assertEqual(self.archive_path.read_bytes(), original)

    def test_rejects_archive_with_multiple_index_files(self) -> None:
        self.write_archive(
            [
                ("first/index.html", b"first"),
                ("second/index.html", b"second"),
            ]
        )

        original = self.archive_path.read_bytes()

        with patch(
            "tools.patch_lovejs_fullscreen.archive.find_function"
        ) as find_function:
            with self.assertRaisesRegex(RuntimeError, "found 2"):
                patch_archive(self.archive_path, "replacement")

        find_function.assert_not_called()
        self.assertEqual(self.archive_path.read_bytes(), original)

    def test_does_not_replace_archive_when_function_search_fails(self) -> None:
        self.write_archive([("game/index.html", b"content")])

        original = self.archive_path.read_bytes()

        with patch(
            "tools.patch_lovejs_fullscreen.archive.find_function",
            side_effect=ValueError("function not found"),
        ):
            with self.assertRaisesRegex(ValueError, "function not found"):
                patch_archive(self.archive_path, "replacement")

        self.assertEqual(self.archive_path.read_bytes(), original)
