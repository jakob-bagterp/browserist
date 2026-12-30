import time
from pathlib import Path
from threading import Thread

import pytest
from _fixture.download_handler import get_without_browser as get_download_handler
from _helper import directory, file

from browserist import TimeoutStrategy
from browserist.exception.download import DownloadHandlerMultipleFinalFilesError
from browserist.model.download.chrome import ChromeDownloadHandler
from browserist.model.download.edge import EdgeDownloadHandler
from browserist.model.download.handler import DownloadHandler

FINAL_FILE_NAME = "file.zip"
OTHER_FILE_NAME = "other.zip"
TEMPORARY_FILE_NAME_CHROME = "file.zip.crdownload"
TEMPORARY_FILE_NAME_EDGE = "Unconfirmed 123456.crdownload"


@pytest.mark.parametrize("number_of_other_downloads", [1, 2])
def test_download_handler_returns_own_file_when_other_downloads_start(
    number_of_other_downloads: int, tmpdir: Path
) -> None:
    """Test that Chrome doesn't return the file of another download that starts in the same directory, as the temporary file predicts the final file."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / TEMPORARY_FILE_NAME_CHROME)

    download_handler = get_download_handler(ChromeDownloadHandler, download_dir, [])

    def start_other_downloads_and_finish_own() -> None:
        time.sleep(0.3)
        (download_dir / TEMPORARY_FILE_NAME_CHROME).rename(download_dir / FINAL_FILE_NAME)
        for i in range(number_of_other_downloads):
            file.create(download_dir / f"{i}_{OTHER_FILE_NAME}.crdownload")

    thread = Thread(target=start_other_downloads_and_finish_own)
    thread.start()
    try:
        final_file = download_handler.await_and_get_final_file()
    finally:
        thread.join()
    assert final_file == download_dir / FINAL_FILE_NAME


@pytest.mark.parametrize(
    "handler_type, temporary_file_name",
    [(ChromeDownloadHandler, TEMPORARY_FILE_NAME_CHROME), (EdgeDownloadHandler, TEMPORARY_FILE_NAME_EDGE)],
)
def test_download_handler_does_not_return_file_of_other_download_when_download_stalls(
    handler_type: type[DownloadHandler], temporary_file_name: str, tmpdir: Path
) -> None:
    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    file.create(download_dir / temporary_file_name)
    file.create(download_dir / OTHER_FILE_NAME)
    with pytest.raises(DownloadHandlerMultipleFinalFilesError):
        get_download_handler(handler_type, download_dir, [], TimeoutStrategy.CONTINUE).await_and_get_final_file()


@pytest.mark.parametrize("handler_type", [ChromeDownloadHandler, EdgeDownloadHandler])
def test_download_handler_accepts_empty_expected_file_during_other_download(
    handler_type: type[DownloadHandler], tmpdir: Path
) -> None:
    """Test that only Firefox takes an empty file for a placeholder of an unfinished download."""

    download_dir = Path(directory.create_and_get_temporary_download_dir(tmpdir))
    (download_dir / FINAL_FILE_NAME).touch()
    file.create(download_dir / f"{OTHER_FILE_NAME}.crdownload")
    download_handler = get_download_handler(handler_type, download_dir, [])
    download_handler.wait_for_expected_file(FINAL_FILE_NAME)
    assert download_handler._browser_driver.settings.timeout._is_timed_out is False
