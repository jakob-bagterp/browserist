from collections.abc import Generator
from operator import attrgetter
from typing import Any

import pytest
from _helper.timeout import (
    reset_to_not_timed_out,
    set_timeout_strategy_to_continue,
    set_timeout_strategy_to_stop,
    set_to_timed_out,
)
from _mock_data import does_not_exist
from _mock_data.url import internal_url
from _mock_data.xpath.mini_site.feature_1 import (
    MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH,
    MINI_SITE_FEATURE_1_IMAGE_1_XPATH,
)

from browserist import Browser, BrowserSettings, TimeoutSettings

METHODS_WITH_RETURN_VALUES: list[tuple[str, list[str]]] = [
    ("check_if.contains_any_text", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("check_if.contains_text", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH, "Feature 1"]),
    ("check_if.does_exist", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("check_if.is_clickable", ["/html/body/header/nav/ul/li[1]/a"]),
    ("check_if.is_disabled", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("check_if.is_displayed", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("check_if.is_enabled", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("check_if.is_image_loaded", [MINI_SITE_FEATURE_1_IMAGE_1_XPATH]),
    ("check_if.is_selected", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("get.attribute.value", ["/html/body/header/nav/ul/li[1]/a", "href"]),
    ("get.attribute.values", ["//a", "href"]),
    ("get.dimensions", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("get.element", ["//*[@id='main']/p[1]"]),
    ("get.elements", ["//p"]),
    ("get.elements_by_tag", ["p"]),
    ("get.html.element_inner", ["//body"]),
    ("get.html.element_outer", ["//body"]),
    ("get.html.page_source", []),
    ("get.page_title", []),
    ("get.text", [MINI_SITE_FEATURE_1_HEADLINE_H1_XPATH]),
    ("get.texts", ["//h2"]),
    ("get.url.current", []),
    ("get.url.from_image", [MINI_SITE_FEATURE_1_IMAGE_1_XPATH]),
    ("get.url.from_images", ["//img"]),
    ("get.url.from_link", ["/html/body/header/nav/ul/li[1]/a"]),
    ("get.url.from_links", ["//a"]),
    ("scroll.check_if.is_end_of_page", []),
    ("scroll.check_if.is_top_of_page", []),
    ("scroll.get.position", []),
    ("scroll.get.total_height", []),
    ("tool.is_input_valid", [does_not_exist.TEXT, does_not_exist.TEXT]),
    ("tool.is_url_valid", [does_not_exist.URL]),
    ("tool.count_elements", ["//h2"]),
    ("viewport.get.height", []),
    ("viewport.get.size", []),
    ("viewport.get.width", []),
    ("window.get.height", []),
    ("window.get.position", []),
    ("window.get.size", []),
    ("window.get.width", []),
    ("window.handle.all", []),
    ("window.handle.count", []),
    ("window.handle.current", []),
]


@pytest.fixture(scope="module")
def browser_timeout_1_second() -> Generator[Browser, None, None]:
    browser_settings = BrowserSettings(
        headless=True, disable_images=True, timeout=TimeoutSettings(seconds=1), check_connection=False
    )
    with Browser(browser_settings) as browser:
        yield browser


@pytest.mark.parametrize("method, args", METHODS_WITH_RETURN_VALUES)
@pytest.mark.xdist_group(name="serial_timeout_strategy_tests")
def test_timeout_strategy_stop(method: str, args: Any, browser_timeout_1_second: Browser) -> None:
    """Ensure that methods with return values are skipped when the timeout is set to stop."""

    browser = set_timeout_strategy_to_stop(browser_timeout_1_second)
    browser.open.url(internal_url.MINI_SITE_FEATURE_1)
    browser = set_to_timed_out(browser)
    assert attrgetter(method)(browser)(*args) is None
    browser = reset_to_not_timed_out(browser)
    assert attrgetter(method)(browser)(*args) is not None


@pytest.mark.parametrize("method, args", METHODS_WITH_RETURN_VALUES)
@pytest.mark.xdist_group(name="serial_timeout_strategy_tests")
def test_timeout_strategy_continue(method: str, args: Any, browser_timeout_1_second: Browser) -> None:
    """Ensure that methods with return values aren't skipped when the timeout is set to continue."""

    browser = set_timeout_strategy_to_continue(browser_timeout_1_second)
    browser.open.url(internal_url.MINI_SITE_FEATURE_1)
    browser = set_to_timed_out(browser)
    assert attrgetter(method)(browser)(*args) is not None
    browser = reset_to_not_timed_out(browser)
    assert attrgetter(method)(browser)(*args) is not None
