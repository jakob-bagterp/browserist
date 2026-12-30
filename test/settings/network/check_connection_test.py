from contextlib import nullcontext as does_not_raise
from typing import Any

import pytest

from browserist import Browser, BrowserSettings, helper


@pytest.mark.parametrize(
    "check_connection, expectation", [(True, pytest.raises(ConnectionError)), (False, does_not_raise())]
)
def test_check_connection_exception_handling_without_internet(
    check_connection: bool, expectation: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The connection check pings servers from separate processes, where a disabled network in this process has no effect, and Selenium needs the network to reach the browser driver. Therefore, only the result of the connection check is replaced."""

    monkeypatch.setattr(helper.internet, "has_connection", lambda: False)
    browser_settings = BrowserSettings(headless=True, disable_images=True, check_connection=check_connection)
    with expectation:
        with Browser(browser_settings) as browser:
            assert browser is not None
