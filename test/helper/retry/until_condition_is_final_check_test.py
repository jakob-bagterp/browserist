from types import SimpleNamespace
from typing import Any, cast

from browserist import BrowserSettings, TimeoutSettings, helper_iteration
from browserist.constant import interval


def test_helper_retry_until_condition_is_checked_after_last_wait() -> None:
    """Test that there is no timeout if the condition is met while waiting for the last time."""

    results = iter([True, False])

    def get_next_result() -> bool:
        return next(results)

    browser_settings = BrowserSettings(headless=True, timeout=TimeoutSettings(), check_connection=False)
    browser_driver = cast(Any, SimpleNamespace(settings=browser_settings))
    helper_iteration.retry.until_condition_is_false(
        browser_driver, func=get_next_result, timeout=interval.DEFAULT, func_uses_browser_driver=False
    )
    assert browser_driver.settings.timeout._is_timed_out is False
