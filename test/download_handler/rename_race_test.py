import os
from collections.abc import Callable
from pathlib import Path

import pytest
from _fixture.download_handler import get as get_download_handler
from _helper import directory, file
from _helper.timeout import reset_to_not_timed_out

from browserist import Browser, BrowserSettings, BrowserType
from browserist.helper.directory import get_entries as get_directory_entries
from browserist.model.download import handler
from browserist.model.download.handler import DownloadHandler

FINAL_FILE_NAME = "file.txt"


def run_with_temporary_file_changed_after_listing(
    tmpdir: Path,
    monkeypatch: pytest.MonkeyPatch,
    temporary_file_predicts_final_file: bool,
    change_temporary_file: Callable[[str, str], None],
) -> tuple[DownloadHandler, str]:
    """Create a temporary download file, and call `change_temporary_file(temporary_file_path, download_dir)` just after the download directory is listed while the `DownloadHandler` looks for the final file. Returns the download handler and the temporary file name.

    `temporary_file_predicts_final_file` covers both code paths: Chrome predicts the final file from the temporary file, whereas Edge and Firefox don't. Any browser can take the path without prediction, but only browsers that support prediction can take the path with it, so the test is skipped otherwise."""

    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    browser_settings = BrowserSettings(headless=True, download_dir=download_dir, check_connection=False)
    if browser_settings.type not in [BrowserType.CHROME, BrowserType.EDGE]:
        pytest.skip(f"This test is only supported by Chrome and Edge, not {browser_settings.type}.")

    with Browser(browser_settings) as browser:
        browser = reset_to_not_timed_out(browser)
        download_handler = get_download_handler(browser, [], uses_temporary_file=True)
        if temporary_file_predicts_final_file and not download_handler._temporary_file_predicts_final_file:
            pytest.skip(f"The temporary file of {browser_settings.type} doesn't predict the final file.")
        monkeypatch.setattr(
            type(download_handler),
            "_temporary_file_predicts_final_file",
            property(lambda _: temporary_file_predicts_final_file),
        )
        temporary_file_name = f"{FINAL_FILE_NAME}{download_handler._temporary_file_extension}"
        temporary_file_path = os.path.join(download_dir, temporary_file_name)
        file.create(Path(temporary_file_path))
        _ = download_handler._attempt_to_get_temporary_file()

        def get_entries_and_then_change_temporary_file(path: str) -> list[str]:
            entries = get_directory_entries(path)
            if os.path.exists(temporary_file_path):
                change_temporary_file(temporary_file_path, download_dir)
            return entries

        monkeypatch.setattr(handler, "get_directory_entries", get_entries_and_then_change_temporary_file)
        _ = download_handler._attempt_to_get_final_file()
        return download_handler, temporary_file_name


@pytest.mark.xdist_group(name="serial_download_tests")
@pytest.mark.parametrize("temporary_file_predicts_final_file", [True, False])
def test_download_handler_gets_final_file_when_temporary_file_is_renamed_during_check(
    tmpdir: Path, monkeypatch: pytest.MonkeyPatch, temporary_file_predicts_final_file: bool
) -> None:
    """Test that `DownloadHandler` doesn't take a temporary file for the final file if the browser renames the temporary file to the final file just after the download directory has been listed."""

    def rename_temporary_file(temporary_file_path: str, download_dir: str) -> None:
        os.rename(temporary_file_path, os.path.join(download_dir, FINAL_FILE_NAME))

    download_handler, _ = run_with_temporary_file_changed_after_listing(
        tmpdir, monkeypatch, temporary_file_predicts_final_file, rename_temporary_file
    )
    assert download_handler._final_file is not None
    assert download_handler._final_file.name == FINAL_FILE_NAME


@pytest.mark.xdist_group(name="serial_download_tests")
def test_download_handler_keeps_temporary_file_as_candidate_when_it_disappears_without_final_file(
    tmpdir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that `DownloadHandler` doesn't give up on the final file if the temporary file disappears without a final file, e.g. if the download was cancelled. The temporary file should stay the candidate, so that waiting for it times out instead of returning an empty path. This applies to browsers whose temporary file doesn't predict the final file, like Edge and Firefox."""

    def delete_temporary_file(temporary_file_path: str, _: str) -> None:
        os.remove(temporary_file_path)

    download_handler, temporary_file_name = run_with_temporary_file_changed_after_listing(
        tmpdir, monkeypatch, False, delete_temporary_file
    )
    assert download_handler._final_file is not None
    assert download_handler._final_file.name == temporary_file_name
