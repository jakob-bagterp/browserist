import time
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from typing import Any, cast

import pytest
from _helper import directory, file

from browserist import BrowserSettings
from browserist.constant import idle_timeout
from browserist.model.download.chrome import ChromeDownloadHandler
from browserist.model.download.edge import EdgeDownloadHandler
from browserist.model.download.handler import DownloadHandler

FINAL_FILE_NAME = "file.zip"
PRELIMINARY_TEMPORARY_FILE_NAME_CHROME = ".com.google.Chrome.1a2b3c"
PRELIMINARY_TEMPORARY_FILE_NAME_EDGE = ".com.microsoft.edgemac.1a2b3c"
PRELIMINARY_TEMPORARY_FILE_NAME_WINDOWS = "3f2504e0-4f89-41d3-9a0c-0305e82c3301.tmp"
TEMPORARY_FILE_NAME_CHROME = "file.zip.crdownload"
TEMPORARY_FILE_NAME_EDGE = "Unconfirmed 123456.crdownload"


def get_download_handler(handler_type: type[DownloadHandler], download_dir: str) -> DownloadHandler:
    """Get a download handler without starting a browser."""

    browser_settings = BrowserSettings(headless=True, download_dir=download_dir, check_connection=False)
    browser_driver = cast(Any, SimpleNamespace(settings=browser_settings))
    return handler_type(browser_driver, [], idle_download_timeout=idle_timeout.DEFAULT)


@pytest.mark.parametrize(
    "handler_type, file_name, expected",
    [
        (ChromeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_CHROME, True),
        (ChromeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_WINDOWS, True),
        (ChromeDownloadHandler, TEMPORARY_FILE_NAME_CHROME, False),
        (ChromeDownloadHandler, FINAL_FILE_NAME, False),
        (ChromeDownloadHandler, "file.tmp", False),
        (EdgeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_EDGE, True),
        (EdgeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_WINDOWS, True),
        (EdgeDownloadHandler, TEMPORARY_FILE_NAME_EDGE, False),
        (EdgeDownloadHandler, FINAL_FILE_NAME, False),
        (EdgeDownloadHandler, "file.tmp", False),
    ],
)
def test_download_handler_recognises_preliminary_temporary_file(
    handler_type: type[DownloadHandler], file_name: str, expected: bool, tmpdir: Path
) -> None:
    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    file.create(Path(download_dir) / file_name)
    download_handler = get_download_handler(handler_type, download_dir)
    assert download_handler._is_preliminary_temporary_file(file_name) is expected


@pytest.mark.parametrize(
    "handler_type, preliminary_temporary_file_name, temporary_file_name",
    [
        (ChromeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_WINDOWS, TEMPORARY_FILE_NAME_CHROME),
        (EdgeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_WINDOWS, TEMPORARY_FILE_NAME_EDGE),
        (EdgeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_EDGE, TEMPORARY_FILE_NAME_EDGE),
    ],
)
def test_download_handler_waits_for_preliminary_temporary_file(
    handler_type: type[DownloadHandler], preliminary_temporary_file_name: str, temporary_file_name: str, tmpdir: Path
) -> None:
    """Test that `DownloadHandler` returns the final file when the preliminary temporary file is still there at first."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / preliminary_temporary_file_name)

    def finish_download() -> None:
        time.sleep(0.6)
        (download_dir / preliminary_temporary_file_name).rename(download_dir / temporary_file_name)
        time.sleep(0.2)
        (download_dir / temporary_file_name).rename(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=finish_download)
    thread.start()
    final_file = get_download_handler(handler_type, str(download_dir)).await_and_get_final_file()
    thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME
