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
from browserist.model.download.handler import DownloadHandler

EXISTING_FILE_NAME = "existing.zip"
FINAL_FILE_NAME = "file.zip"


def create_download_dir_with_existing_file(tmpdir: Path) -> Path:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / EXISTING_FILE_NAME)
    return download_dir


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_waits_for_new_file_when_download_dir_has_files(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    """Test that a file is awaited that didn't exist before the download, even if it takes a moment to be created."""

    download_dir = create_download_dir_with_existing_file(tmpdir)

    def finish_download() -> None:
        time.sleep(0.4)
        file.create(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=finish_download)
    thread.start()
    try:
        final_file = get_download_handler(handler_type, download_dir, [EXISTING_FILE_NAME]).await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_times_out_when_no_new_file_is_created(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    download_dir = create_download_dir_with_existing_file(tmpdir)
    with pytest.raises(RetryTimeoutException):
        get_download_handler(handler_type, download_dir, [EXISTING_FILE_NAME]).await_and_get_final_file()


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_continues_when_no_new_file_is_created(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    download_dir = create_download_dir_with_existing_file(tmpdir)
    download_handler = get_download_handler(handler_type, download_dir, [EXISTING_FILE_NAME], TimeoutStrategy.CONTINUE)
    assert download_handler.await_and_get_final_file() == Path("")


@pytest.mark.parametrize(
    "handler_type, temporary_file_name",
    [(ChromeDownloadHandler, "file.zip.crdownload"), (EdgeDownloadHandler, "Unconfirmed 123456.crdownload")],
)
def test_download_handler_ignores_temporary_file_of_earlier_download(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path
) -> None:
    """Test that the temporary file of an earlier, stalled download doesn't interfere with a new download."""

    download_dir = create_download_dir_with_existing_file(tmpdir)
    existing_temporary_file_name = f"{EXISTING_FILE_NAME}.crdownload"
    file.create(download_dir / existing_temporary_file_name)
    file.create(download_dir / temporary_file_name)

    def finish_download() -> None:
        time.sleep(0.6)
        (download_dir / temporary_file_name).rename(download_dir / FINAL_FILE_NAME)

    thread = Thread(target=finish_download)
    thread.start()
    try:
        final_file = get_download_handler(
            handler_type, download_dir, [EXISTING_FILE_NAME, existing_temporary_file_name]
        ).await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME
