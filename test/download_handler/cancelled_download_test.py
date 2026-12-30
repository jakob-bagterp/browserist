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
