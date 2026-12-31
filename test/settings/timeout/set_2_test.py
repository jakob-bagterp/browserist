from collections.abc import Generator
from operator import attrgetter
from typing import Any

import pytest
from _config import timeout_settings
from _helper import script
from _helper.timeout import reset_to_not_timed_out
from _mock_data import does_not_exist
from _mock_data.url import internal_url
from _mock_data.xpath.mini_site.homepage import (
    MINI_SITE_HOMEPAGE_BUTTON_FEATURE_1_XPATH,
    MINI_SITE_HOMEPAGE_HEADLINE_H1_XPATH,
)

from browserist import Browser, BrowserSettings
from browserist.constant import timeout


@pytest.fixture(scope="module")
def browser_timeout_continue() -> Generator[Browser, None, None]:
    browser_settings = BrowserSettings(
        headless=True, disable_images=True, timeout=timeout_settings.DEFAULT_CONTINUE, check_connection=False
    )
    with Browser(browser_settings) as browser:
        yield browser


@pytest.mark.parametrize(
    "method, args",
    [
        (
            "click.button_if_contains_text",
            [MINI_SITE_HOMEPAGE_BUTTON_FEATURE_1_XPATH, does_not_exist.TEXT, timeout.VERY_SHORT],
        ),
        ("input.select", [MINI_SITE_HOMEPAGE_BUTTON_FEATURE_1_XPATH, timeout.VERY_SHORT]),
        ("wait.for_element", [does_not_exist.XPATH, timeout.VERY_SHORT]),
        ("wait.until.number_of_window_handles_is", [2, timeout.VERY_SHORT]),
        ("wait.until.page_title.contains", [does_not_exist.TEXT, timeout.VERY_SHORT]),
        ("wait.until.page_title.changes", ["Homepage", timeout.VERY_SHORT]),
        ("wait.until.page_title.equals", [does_not_exist.TEXT, timeout.VERY_SHORT]),
        ("wait.until.text.contains", [MINI_SITE_HOMEPAGE_HEADLINE_H1_XPATH, does_not_exist.TEXT, timeout.VERY_SHORT]),
        ("wait.until.text.changes", [MINI_SITE_HOMEPAGE_HEADLINE_H1_XPATH, "Welcome", timeout.VERY_SHORT]),
        ("wait.until.text.equals", [MINI_SITE_HOMEPAGE_HEADLINE_H1_XPATH, does_not_exist.TEXT, timeout.VERY_SHORT]),
        ("wait.until.url.contains", [does_not_exist.URL, timeout.VERY_SHORT]),
        ("wait.until.url.changes", [internal_url.MINI_SITE_HOMEPAGE, timeout.VERY_SHORT]),
        ("wait.until.url.equals", [does_not_exist.URL, timeout.VERY_SHORT]),
    ],
)
@pytest.mark.xdist_group(name="serial_timeout_tests")
def test_set_timeout(method: str, args: Any, browser_timeout_continue: Browser) -> None:
    browser = reset_to_not_timed_out(browser_timeout_continue)
    browser.open.url(internal_url.MINI_SITE_HOMEPAGE)
    assert browser._browser_driver.settings.timeout._is_timed_out is False
    _ = attrgetter(method)(browser)(*args)
    assert browser._browser_driver.settings.timeout._is_timed_out is True


@pytest.mark.parametrize("method, args", [("scroll.page.to_end", [])])
@pytest.mark.xdist_group(name="serial_timeout_tests")
def test_set_timeout_for_page_without_body(method: str, args: Any, browser_timeout_continue: Browser) -> None:
    browser = reset_to_not_timed_out(browser_timeout_continue)
    browser.open.url(internal_url.NO_BODY)
    browser.tool.execute_script(script.REMOVE_BODY_ELEMENT)
    assert browser._browser_driver.settings.timeout._is_timed_out is False
    _ = attrgetter(method)(browser)(*args)
    assert browser._browser_driver.settings.timeout._is_timed_out is True


# TODO: Add more tests for None return type methods.
