import time
from pathlib import Path
from threading import Thread

import pytest
from _fixture.download_handler import get_without_browser as get_download_handler
from _helper import directory, file

from browserist import TimeoutStrategy
from browserist.constant import idle_timeout
from browserist.exception.retry import RetryTimeoutException
from browserist.model.download.chrome import ChromeDownloadHandler
from browserist.model.download.edge import EdgeDownloadHandler
from browserist.model.download.firefox import FirefoxDownloadHandler
from browserist.model.download.handler import DownloadHandler

TEMPORARY_FILES = [
    (ChromeDownloadHandler, "file.zip.crdownload"),
    (EdgeDownloadHandler, "Unconfirmed 123456.crdownload"),
]


def get_final_file_of_cancelled_download(
    handler_type: type[DownloadHandler], temporary_file_name: str, timeout_strategy: TimeoutStrategy, tmpdir: Path
) -> Path:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)

    def cancel_download() -> None:
        time.sleep(0.3)
        (download_dir / temporary_file_name).unlink()

    thread = Thread(target=cancel_download)
    thread.start()
    try:
        return get_download_handler(handler_type, download_dir, [], timeout_strategy).await_and_get_final_file()
    finally:
        thread.join()


@pytest.mark.parametrize("handler_type, temporary_file_name", TEMPORARY_FILES)
def test_download_handler_times_out_when_download_is_cancelled(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path
) -> None:
    with pytest.raises(RetryTimeoutException):
        get_final_file_of_cancelled_download(handler_type, temporary_file_name, TimeoutStrategy.STOP, tmpdir)


@pytest.mark.parametrize("handler_type, temporary_file_name", TEMPORARY_FILES)
def test_download_handler_continues_when_download_is_cancelled(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path
) -> None:
    final_file = get_final_file_of_cancelled_download(
        handler_type, temporary_file_name, TimeoutStrategy.CONTINUE, tmpdir
    )
    assert final_file == Path("")


def test_download_handler_times_out_when_expected_firefox_download_is_cancelled(tmpdir: Path) -> None:
    """Test that it isn't considered a success when both the placeholder and the temporary file of Firefox disappear."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    placeholder, temporary_file = download_dir / "file.zip", download_dir / "a1b2.zip.part"
    placeholder.touch()
    file.create(temporary_file)

    def cancel_download() -> None:
        time.sleep(0.3)
        placeholder.unlink()
        temporary_file.unlink()

    thread = Thread(target=cancel_download)
    thread.start()
    try:
        with pytest.raises(RetryTimeoutException):
            get_download_handler(FirefoxDownloadHandler, download_dir, []).wait_for_expected_file(placeholder.name)
    finally:
        thread.join()


@pytest.mark.parametrize(
    "handler_type, temporary_file_name, new_file_names",
    [
        (ChromeDownloadHandler, "file.zip.crdownload", [".com.google.Chrome.1a2b3c", "file (1).zip.crdownload"]),
        (
            EdgeDownloadHandler,
            "Unconfirmed 1.crdownload",
            [".com.microsoft.edgemac.1a2b3c", "Unconfirmed 2.crdownload"],
        ),
    ],
)
def test_download_handler_gets_final_file_when_cancelled_download_is_retried(
    handler_type: type[DownloadHandler], temporary_file_name: str, new_file_names: list[str], tmpdir: Path
) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    final_file_path = download_dir / "file (1).zip"

    def cancel_and_retry_download() -> None:
        time.sleep(0.2)
        (download_dir / temporary_file_name).unlink()
        time.sleep(0.8)
        file_path = download_dir / new_file_names[0]
        file.create(file_path)
        for new_file_path in [download_dir / new_file_names[1], final_file_path]:
            time.sleep(0.4)
            file_path = file_path.rename(new_file_path)

    thread = Thread(target=cancel_and_retry_download)
    thread.start()
    try:
        final_file = get_download_handler(
            handler_type, download_dir, [], idle_download_timeout=idle_timeout.SHORT
        ).await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == final_file_path


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_times_out_when_download_never_starts_with_very_short_timeout(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    with pytest.raises(RetryTimeoutException):
        get_download_handler(handler_type, download_dir, [], idle_download_timeout=0.1).await_and_get_final_file()
