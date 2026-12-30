import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
from _helper import directory, file

from browserist import BrowserSettings
from browserist.browser.wait.until.download_file.size_does_not_increase import (
    wait_until_download_file_size_does_not_increase,
)
from browserist.constant import idle_timeout

FILE_NAME = "file.txt"


def test_wait_until_download_file_size_does_not_increase_when_file_disappears(
    tmpdir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that the wait ends without errors if the file disappears between two checks, e.g. when the browser renames the temporary file."""

    download_dir = directory.create_and_get_temporary_download_dir(tmpdir)
    file_path = os.path.join(download_dir, FILE_NAME)
    file.create(file_path)
    get_size = os.path.getsize
    number_of_checks = 0

    def get_size_and_remove_file_before_second_check(path: str) -> int:
        nonlocal number_of_checks
        number_of_checks += 1
        if number_of_checks == 2:
            os.remove(file_path)
        return get_size(path)

    monkeypatch.setattr(os.path, "getsize", get_size_and_remove_file_before_second_check)
    browser_settings = BrowserSettings(headless=True, download_dir=download_dir, check_connection=False)
    browser_driver = cast(Any, SimpleNamespace(settings=browser_settings))
    wait_until_download_file_size_does_not_increase(browser_driver, FILE_NAME, idle_timeout.VERY_SHORT)
    assert number_of_checks == 2
    assert os.path.exists(file_path) is False
