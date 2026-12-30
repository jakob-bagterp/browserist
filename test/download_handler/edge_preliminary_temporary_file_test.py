from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from _helper import directory, file

from browserist.model.download.edge import EdgeDownloadHandler


@pytest.mark.parametrize(
    "file_name, expected",
    [
        (".com.microsoft.edgemac.OtjoLR", True),
        ("3f2504e0-4f89-41d3-9a0c-0305e82c3301.tmp", True),
        ("Unconfirmed 123456.crdownload", False),
        ("file.zip", False),
        ("file.tmp", False),
    ],
)
def test_edge_download_handler_recognises_preliminary_temporary_file(
    file_name: str, expected: bool, tmpdir: Path
) -> None:
    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    file.create(Path(download_dir) / file_name)
    browser_driver = cast(Any, SimpleNamespace(settings=SimpleNamespace(_download_dir=download_dir)))
    download_handler = EdgeDownloadHandler(browser_driver, [], idle_download_timeout=1)
    assert download_handler._is_preliminary_temporary_file(file_name) is expected
