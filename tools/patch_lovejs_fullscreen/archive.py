"""Utilities for patching files inside a ZIP archive."""

import shutil
import tempfile
from pathlib import Path
from zipfile import ZipFile

from .javascript import find_function


def patch_archive(archive_path: Path, replacement: str) -> None:
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir) / archive_path.name

        with ZipFile(archive_path, "r") as source:
            index_entries = [
                item
                for item in source.infolist()
                if item.filename.endswith("/index.html")
            ]
            if len(index_entries) != 1:
                raise RuntimeError(
                    f"expected exactly one */index.html "
                    f"in {str(archive_path)!r}, found {len(index_entries)}"
                )

            index_filename = index_entries[0].filename
            with ZipFile(tmp_path, "w") as destination:
                destination.comment = source.comment

                for item in source.infolist():
                    content = source.read(item)
                    if item.filename == index_filename:
                        html = content.decode("utf-8")
                        start, finish = find_function(html, "goFullScreen")
                        content = \
                            (html[:start] + replacement + html[finish:]) \
                            .encode("utf-8")

                    destination.writestr(item, content)

        shutil.copyfile(tmp_path, archive_path)
