import os
from pathlib import Path

import pytest
from _fixture.download_handler import get as get_download_handler
from _helper import directory, file
from _helper.timeout import reset_to_not_timed_out

from browserist import Browser, BrowserSettings, BrowserType
from browserist.helper.directory import get_entries as get_directory_entries
from browserist.model.download import handler

FINAL_FILE_NAME = "file.txt"


@pytest.mark.xdist_group(name="serial_download_tests")
def test_download_handler_gets_final_file_when_temporary_file_is_renamed_during_check(
    tmpdir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that `DownloadHandler` doesn't take a temporary file for the final file if the browser renames the temporary file to the final file just after the download directory has been listed."""

    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    browser_settings = BrowserSettings(headless=True, download_dir=download_dir, check_connection=False)
    if browser_settings.type not in [BrowserType.CHROME, BrowserType.EDGE]:
        pytest.skip(f"This test is only supported by Chrome and Edge, not {browser_settings.type}.")

    with Browser(browser_settings) as browser:
        browser = reset_to_not_timed_out(browser)
        download_handler = get_download_handler(browser, [], uses_temporary_file=True)
        temporary_file_name = f"{FINAL_FILE_NAME}{download_handler._temporary_file_extension}"
        temporary_file_path = os.path.join(download_dir, temporary_file_name)
        file.create(Path(temporary_file_path))
        _ = download_handler._attempt_to_get_temporary_file()

        def get_entries_and_then_rename_temporary_file(path: str) -> list[str]:
            entries = get_directory_entries(path)
            if os.path.exists(temporary_file_path):
                os.rename(temporary_file_path, os.path.join(download_dir, FINAL_FILE_NAME))
            return entries

        monkeypatch.setattr(handler, "get_directory_entries", get_entries_and_then_rename_temporary_file)
        final_file = download_handler._attempt_to_get_final_file()
        assert final_file is not None
        assert final_file.name == FINAL_FILE_NAME
