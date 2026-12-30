import time
from typing import Any

from selenium.webdriver.remote.webelement import WebElement

from ..constant import interval, timeout
from ..exception.retry import RetryTimeoutException
from ..helper.timeout import set_is_timed_out, should_continue
from ..model.browser.base.driver import BrowserDriver
from ..model.type.callable import DriverGetBoolCallable, DriverGetTextCallable


def calculate_number_of_retries(total_time: int | float, interval: int | float) -> int:
    return int(total_time // interval)


def get_text(
    browser_driver: BrowserDriver,
    input: str,
    func: DriverGetTextCallable,
    timeout: float = timeout.DEFAULT,
    wait_interval_seconds: float = interval.DEFAULT,
) -> str | None:
    text = func(browser_driver, input)
    retries_left = calculate_number_of_retries(timeout, wait_interval_seconds)
    while not text and retries_left > 0:
        time.sleep(wait_interval_seconds)
        text = func(browser_driver, input)
        retries_left -= 1
        if retries_left == 0:
            browser_driver.settings = set_is_timed_out(browser_driver.settings)
            if not should_continue(browser_driver.settings):
                raise RetryTimeoutException(func)
    return text


def until_condition_is_true_or_false(
    browser_driver: BrowserDriver,
    *args: Any,
    func: DriverGetBoolCallable,
    timeout: float,
    wait_interval_seconds: float,
    condition: bool,
    func_uses_browser_driver: bool,
) -> None:
    def is_condition_met() -> bool:
        result = func(browser_driver, *args) if func_uses_browser_driver else func(*args)
        return result is condition

    retries_left = calculate_number_of_retries(timeout, wait_interval_seconds)
    is_met = is_condition_met()
    while not is_met and retries_left > 0:
        time.sleep(wait_interval_seconds)
        retries_left -= 1
        is_met = is_condition_met()  # Also check after the last wait, before it's considered a timeout.
        if not is_met and retries_left == 0:
            browser_driver.settings = set_is_timed_out(browser_driver.settings)
            if not should_continue(browser_driver.settings):
                raise RetryTimeoutException(func)


def until_condition_is_true(
    browser_driver: BrowserDriver,
    *args: str | int | list[WebElement],
    func: DriverGetBoolCallable,
    timeout: float = timeout.DEFAULT,
    wait_interval_seconds: float = interval.DEFAULT,
    func_uses_browser_driver: bool = True,
) -> None:
    until_condition_is_true_or_false(
        browser_driver,
        *args,
        func=func,
        timeout=timeout,
        wait_interval_seconds=wait_interval_seconds,
        condition=True,
        func_uses_browser_driver=func_uses_browser_driver,
    )


def until_condition_is_false(
    browser_driver: BrowserDriver,
    *args: str | int | list[WebElement],
    func: DriverGetBoolCallable,
    timeout: float = timeout.DEFAULT,
    wait_interval_seconds: float = interval.DEFAULT,
    func_uses_browser_driver: bool = True,
) -> None:
    until_condition_is_true_or_false(
        browser_driver,
        *args,
        func=func,
        timeout=timeout,
        wait_interval_seconds=wait_interval_seconds,
        condition=False,
        func_uses_browser_driver=func_uses_browser_driver,
    )
