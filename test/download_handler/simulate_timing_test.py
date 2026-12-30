import time
from pathlib import Path
from threading import Thread

import pytest
from _fixture.download_handler import get_without_browser as get_download_handler
from _helper import directory, file

from browserist.constant import idle_timeout
from browserist.model.download.chrome import ChromeDownloadHandler
from browserist.model.download.edge import EdgeDownloadHandler
from browserist.model.download.handler import DownloadHandler

FINAL_FILE_NAME = "file.txt"
PRELIMINARY_TEMPORARY_FILE_NAME_CHROME = ".com.google.Chrome.1a2b3c"
PRELIMINARY_TEMPORARY_FILE_NAME_CHROME_FOR_TESTING = ".com.google.chrome.for.testing.1a2b3c"
PRELIMINARY_TEMPORARY_FILE_NAME_EDGE = ".com.microsoft.edgemac.1a2b3c"
TEMPORARY_FILE_NAME_CHROME = "file.txt.crdownload"
TEMPORARY_FILE_NAME_EDGE = "Unconfirmed 123456.crdownload"


class SimulateFileDownloadInStagesThread(Thread):
    """NB: This is only intended to work for Chrome and Edge."""

    def __init__(
        self,
        download_dir: str,
        preliminary_temporary_file_name: str,
        temporary_file_name: str,
        preliminary_temporary_file_time: float,
        temporary_file_time: float,
    ) -> None:
        Thread.__init__(self)
        self.preliminary_temporary_file_time = preliminary_temporary_file_time
        self.temporary_file_time = temporary_file_time
        self._preliminary_temporary_file_path = Path(download_dir) / preliminary_temporary_file_name
        self._temporary_file_path = Path(download_dir) / temporary_file_name
        self._final_file_path = Path(download_dir) / FINAL_FILE_NAME

    def run(self) -> None:
        if self.preliminary_temporary_file_time > 0:
            file.create(self._preliminary_temporary_file_path)
            time.sleep(self.preliminary_temporary_file_time)
            self._preliminary_temporary_file_path.rename(self._temporary_file_path)
        else:
            file.create(self._temporary_file_path)
        time.sleep(self.temporary_file_time)
        self._temporary_file_path.rename(self._final_file_path)


@pytest.mark.parametrize(
    "preliminary_temporary_file_time, temporary_file_time",
    [
        (0, 0),
        (0, 0.1),
        (0, 0.2),
        (0, 1),
        (0.01, 0),
        (0.01, 0.1),
        (0.01, 0.2),
        (0.01, 1),
        (0.1, 0),
        (0.1, 0.1),
        (0.1, 0.2),
        (0.1, 1),
        (0.2, 0),
        (0.2, 0.1),
        (0.2, 0.2),
        (0.2, 1),
    ],
)
@pytest.mark.parametrize(
    "handler_type, preliminary_temporary_file_name, temporary_file_name",
    [
        (ChromeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_CHROME, TEMPORARY_FILE_NAME_CHROME),
        (ChromeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_CHROME_FOR_TESTING, TEMPORARY_FILE_NAME_CHROME),
        (EdgeDownloadHandler, PRELIMINARY_TEMPORARY_FILE_NAME_EDGE, TEMPORARY_FILE_NAME_EDGE),
    ],
)
@pytest.mark.filterwarnings("error::pytest.PytestUnhandledThreadExceptionWarning")
@pytest.mark.xdist_group(name="serial_download_tests")
def test_simulate_file_download_in_timed_stage_scenarios_for_download_handler(
    handler_type: type[DownloadHandler],
    preliminary_temporary_file_name: str,
    temporary_file_name: str,
    preliminary_temporary_file_time: float,
    temporary_file_time: float,
    tmpdir: Path,
) -> None:
    """Test behaviour of `DownloadHandler` concurrently with simulation of the download file when it changes from preliminary to temporary to final file."""

    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    # The idle timeout must be longer than any stage of the simulated download, as the file size doesn't increase meanwhile:
    download_handler = get_download_handler(handler_type, download_dir, idle_download_timeout=idle_timeout.SHORT)
    simulate_file_download_thread = SimulateFileDownloadInStagesThread(
        download_dir,
        preliminary_temporary_file_name,
        temporary_file_name,
        preliminary_temporary_file_time,
        temporary_file_time,
    )
    simulate_file_download_thread.start()
    final_file = download_handler.await_and_get_final_file()
    simulate_file_download_thread.join()
    assert final_file.name == FINAL_FILE_NAME
    if download_handler._temporary_file is not None:
        assert download_handler._temporary_file.name == temporary_file_name
