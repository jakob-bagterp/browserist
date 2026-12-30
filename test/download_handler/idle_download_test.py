import time
from pathlib import Path
from threading import Thread

import pytest
from _fixture.download_handler import get_without_browser as get_download_handler
from _helper import directory, file

from browserist import TimeoutStrategy
from browserist.exception.retry import RetryTimeoutException
from browserist.model.download.chrome import ChromeDownloadHandler
from browserist.model.download.edge import EdgeDownloadHandler
from browserist.model.download.firefox import FirefoxDownloadHandler
from browserist.model.download.handler import DownloadHandler

FINAL_FILE_NAME = "file.zip"
TEMPORARY_FILE_NAME_CHROME = "file.zip.crdownload"
TEMPORARY_FILE_NAME_EDGE = "Unconfirmed 123456.crdownload"
TEMPORARY_FILE_NAME_FIREFOX = "a1b2.zip.part"


@pytest.mark.parametrize(
    "handler_type, temporary_file_name",
    [
        (ChromeDownloadHandler, TEMPORARY_FILE_NAME_CHROME),
        (EdgeDownloadHandler, TEMPORARY_FILE_NAME_EDGE),
        (FirefoxDownloadHandler, TEMPORARY_FILE_NAME_FIREFOX),
    ],
)
def test_download_handler_times_out_when_download_stalls(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path
) -> None:
    """Test that a temporary file that stays idle isn't returned as if the download has finished."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    with pytest.raises(RetryTimeoutException):
        get_download_handler(handler_type, download_dir, []).await_and_get_final_file()


@pytest.mark.parametrize(
    "handler_type, temporary_file_name, expected_file_name",
    [
        (ChromeDownloadHandler, TEMPORARY_FILE_NAME_CHROME, FINAL_FILE_NAME),
        (EdgeDownloadHandler, TEMPORARY_FILE_NAME_EDGE, TEMPORARY_FILE_NAME_EDGE),
        (FirefoxDownloadHandler, TEMPORARY_FILE_NAME_FIREFOX, TEMPORARY_FILE_NAME_FIREFOX),
    ],
)
def test_download_handler_continues_when_download_stalls(
    handler_type: type[DownloadHandler], temporary_file_name: str, expected_file_name: str, tmpdir: Path
) -> None:
    """Test that the best candidate for the final file is still returned if the timeout strategy is to continue."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    download_handler = get_download_handler(handler_type, download_dir, [], TimeoutStrategy.CONTINUE)
    assert download_handler.await_and_get_final_file() == download_dir / expected_file_name
    assert download_handler._browser_driver.settings.timeout._is_timed_out is True


@pytest.mark.parametrize("idle_download_timeout", [0.4, 0.75, 1])
@pytest.mark.parametrize(
    "handler_type, temporary_file_name",
    [
        (ChromeDownloadHandler, TEMPORARY_FILE_NAME_CHROME),
        (EdgeDownloadHandler, TEMPORARY_FILE_NAME_EDGE),
        (FirefoxDownloadHandler, TEMPORARY_FILE_NAME_FIREFOX),
    ],
)
def test_download_handler_does_not_time_out_while_download_is_active(
    handler_type: type[DownloadHandler], temporary_file_name: str, idle_download_timeout: float, tmpdir: Path
) -> None:
    """Test that a download may take much longer than the idle download timeout as long as the file size increases."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    temporary_file_path = download_dir / temporary_file_name
    file.create(temporary_file_path)

    def download_slowly() -> None:
        for _ in range(25):
            time.sleep(0.2)
            with open(temporary_file_path, "a") as temporary_file:
                temporary_file.write("Lorem ipsum")
        temporary_file_path.rename(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=download_slowly)
    thread.start()
    try:
        final_file = get_download_handler(
            handler_type, download_dir, [], idle_download_timeout=idle_download_timeout
        ).await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME


def test_download_handler_times_out_when_download_stalls_with_very_short_timeout(tmpdir: Path) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / TEMPORARY_FILE_NAME_EDGE)
    with pytest.raises(RetryTimeoutException):
        get_download_handler(
            EdgeDownloadHandler, download_dir, [], idle_download_timeout=0.1
        ).await_and_get_final_file()


def test_download_handler_does_not_shorten_idle_download_timeout(tmpdir: Path) -> None:
    """Test that the file may be idle for almost the entire timeout before the file size increases again."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    temporary_file_path = download_dir / TEMPORARY_FILE_NAME_EDGE
    file.create(temporary_file_path)

    def download_slowly() -> None:
        for _ in range(5):
            time.sleep(0.7)
            with open(temporary_file_path, "a") as temporary_file:
                temporary_file.write("Lorem ipsum")
        temporary_file_path.rename(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=download_slowly)
    thread.start()
    try:
        final_file = get_download_handler(
            EdgeDownloadHandler, download_dir, [], idle_download_timeout=0.9
        ).await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME


def test_download_handler_times_out_when_expected_file_is_missing_with_very_short_timeout(tmpdir: Path) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / "other.zip")
    with pytest.raises(RetryTimeoutException):
        get_download_handler(EdgeDownloadHandler, download_dir, [], idle_download_timeout=0.1).wait_for_expected_file(
            FINAL_FILE_NAME
        )


def test_download_handler_times_out_when_preliminary_file_stays_with_very_short_timeout(tmpdir: Path) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / ".com.microsoft.edgemac.1a2b3c")
    with pytest.raises(RetryTimeoutException):
        get_download_handler(
            EdgeDownloadHandler, download_dir, [], idle_download_timeout=0.1
        ).await_and_get_final_file()
