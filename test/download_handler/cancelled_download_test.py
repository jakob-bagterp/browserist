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
from browserist.model.type.path import FilePath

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


@pytest.mark.parametrize("handler_type, temporary_file_name", TEMPORARY_FILES)
def test_download_handler_does_not_return_file_of_other_download_created_during_last_retry(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that a file isn't returned if it's created just after the check that finds no final file of the cancelled download."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    attempt_to_get_final_file = DownloadHandler._attempt_to_get_final_file

    def attempt_to_get_final_file_and_then_create_other_file(download_handler: DownloadHandler) -> FilePath | None:
        final_file = attempt_to_get_final_file(download_handler)
        file.create(download_dir / "other.zip")
        return final_file

    def cancel_download(download_handler: DownloadHandler) -> None:
        (download_dir / temporary_file_name).unlink()

    monkeypatch.setattr(handler_type, "_await_temporary_file", cancel_download)
    monkeypatch.setattr(
        handler_type, "_attempt_to_get_final_file", attempt_to_get_final_file_and_then_create_other_file
    )
    with pytest.raises(RetryTimeoutException):
        get_download_handler(handler_type, download_dir, []).await_and_get_final_file()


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


@pytest.mark.parametrize("timeout_strategy", [TimeoutStrategy.STOP, TimeoutStrategy.CONTINUE])
@pytest.mark.parametrize("handler_type, temporary_file_name", TEMPORARY_FILES)
def test_download_handler_does_not_return_file_of_other_download_when_download_is_cancelled(
    handler_type: type[DownloadHandler], temporary_file_name: str, timeout_strategy: TimeoutStrategy, tmpdir: Path
) -> None:
    """Test that a cancelled download isn't replaced by another download that starts shortly after in the same directory."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    download_handler = get_download_handler(
        handler_type, download_dir, [], timeout_strategy, idle_download_timeout=idle_timeout.SHORT
    )

    def cancel_download_and_finish_other_download() -> None:
        time.sleep(0.2)
        (download_dir / temporary_file_name).unlink()
        time.sleep(1.2)
        file.create(download_dir / "other.zip")

    thread = Thread(target=cancel_download_and_finish_other_download)
    thread.start()
    try:
        if timeout_strategy is TimeoutStrategy.STOP:
            with pytest.raises(RetryTimeoutException):
                download_handler.await_and_get_final_file()
        else:
            assert download_handler.await_and_get_final_file() == Path("")
    finally:
        thread.join()


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_times_out_when_download_never_starts_with_very_short_timeout(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    with pytest.raises(RetryTimeoutException):
        get_download_handler(handler_type, download_dir, [], idle_download_timeout=0.1).await_and_get_final_file()
