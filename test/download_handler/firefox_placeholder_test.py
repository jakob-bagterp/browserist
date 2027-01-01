import time
from pathlib import Path
from threading import Thread

import pytest
from _fixture.download_handler import get_without_browser as get_download_handler
from _helper import directory, file

from browserist import TimeoutStrategy
from browserist.exception.retry import RetryTimeoutException
from browserist.model.download.firefox import FirefoxDownloadHandler

FINAL_FILE_NAME = "file.zip"
TEMPORARY_FILE_NAME = "a1b2.zip.part"
RENAMED_TEMPORARY_FILE_NAME = "file.a1b2.zip.part"


def create_download_dir_with_placeholder(tmpdir: Path) -> Path:
    """While downloading, Firefox keeps an empty placeholder with the name of the final file next to the temporary file."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    (download_dir / FINAL_FILE_NAME).touch()
    file.create(download_dir / TEMPORARY_FILE_NAME)
    return download_dir


def get_final_file(download_dir: Path, expected_file_name: str | None, timeout_strategy: TimeoutStrategy) -> Path:
    download_handler = get_download_handler(FirefoxDownloadHandler, download_dir, [], timeout_strategy)
    if expected_file_name is None:
        return download_handler.await_and_get_final_file()
    download_handler.wait_for_expected_file(expected_file_name)
    return download_dir / expected_file_name


@pytest.mark.parametrize("expected_file_name", [None, FINAL_FILE_NAME])
def test_download_handler_times_out_when_firefox_download_stalls(expected_file_name: str | None, tmpdir: Path) -> None:
    download_dir = create_download_dir_with_placeholder(tmpdir)
    with pytest.raises(RetryTimeoutException):
        get_final_file(download_dir, expected_file_name, TimeoutStrategy.STOP)


@pytest.mark.parametrize("expected_file_name", [None, FINAL_FILE_NAME])
def test_download_handler_continues_when_firefox_download_stalls(expected_file_name: str | None, tmpdir: Path) -> None:
    download_dir = create_download_dir_with_placeholder(tmpdir)
    assert get_final_file(download_dir, expected_file_name, TimeoutStrategy.CONTINUE) == download_dir / FINAL_FILE_NAME


@pytest.mark.parametrize("expected_file_name", [None, FINAL_FILE_NAME])
def test_download_handler_awaits_firefox_download_with_renamed_temporary_file(
    expected_file_name: str | None, tmpdir: Path
) -> None:
    """Test that the download is awaited until it's finished, even if Firefox renames the temporary file on the way."""

    download_dir = create_download_dir_with_placeholder(tmpdir)

    def download_slowly() -> None:
        temporary_file_path = download_dir / TEMPORARY_FILE_NAME
        for i in range(15):
            time.sleep(0.2)
            if i == 5:
                temporary_file_path = temporary_file_path.rename(download_dir / RENAMED_TEMPORARY_FILE_NAME)
            with open(temporary_file_path, "a") as temporary_file:
                temporary_file.write("Lorem ipsum")
        temporary_file_path.replace(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=download_slowly)
    thread.start()
    try:
        final_file = get_final_file(download_dir, expected_file_name, TimeoutStrategy.STOP)
        assert final_file == download_dir / FINAL_FILE_NAME
        assert final_file.stat().st_size > 0
    finally:
        thread.join()


def test_download_handler_returns_empty_file(tmpdir: Path) -> None:
    """Test that an empty file isn't mistaken for a placeholder when there is no temporary file."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    (download_dir / FINAL_FILE_NAME).touch()
    assert get_final_file(download_dir, None, TimeoutStrategy.STOP) == download_dir / FINAL_FILE_NAME


@pytest.mark.parametrize("expected_file_name", [None, FINAL_FILE_NAME])
def test_download_handler_awaits_firefox_download_when_placeholder_is_created_late(
    expected_file_name: str | None, tmpdir: Path
) -> None:
    """Test that the placeholder isn't taken for the finished download, even if Firefox creates it after the temporary file is found."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / TEMPORARY_FILE_NAME)

    def download_slowly() -> None:
        time.sleep(0.3)
        temporary_file_path = (download_dir / TEMPORARY_FILE_NAME).rename(download_dir / RENAMED_TEMPORARY_FILE_NAME)
        (download_dir / FINAL_FILE_NAME).touch()
        for _ in range(12):
            time.sleep(0.2)
            with open(temporary_file_path, "a") as temporary_file:
                temporary_file.write("Lorem ipsum")
        temporary_file_path.replace(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=download_slowly)
    thread.start()
    try:
        final_file = get_final_file(download_dir, expected_file_name, TimeoutStrategy.STOP)
        assert final_file == download_dir / FINAL_FILE_NAME
        assert final_file.stat().st_size > 0
    finally:
        thread.join()
