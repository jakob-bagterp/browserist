import time

from ....constant import timeout
from ....model.browser.base.driver import BrowserDriver
from ...window.get.size import get_window_size
from ...window.set.size import set_window_size
from ..get.size import get_viewport_size

MAX_ATTEMPTS = 2
POLL_INTERVAL_SECONDS = 0.05


def is_viewport_size_reached(browser_driver: BrowserDriver, width: int, height: int) -> bool:
    """The browser may resize the page shortly after the window, and so an immediate check could return the previous viewport size. Therefore, wait briefly for the viewport to get the expected size."""

    stop_time = time.monotonic() + timeout.VERY_SHORT
    while get_viewport_size(browser_driver) != (width, height):
        if time.monotonic() >= stop_time:
            return False
        time.sleep(POLL_INTERVAL_SECONDS)
    return True


def set_viewport_size(browser_driver: BrowserDriver, width: int, height: int) -> None:
    # The outer window is usually larger than the inner viewport, so add the current difference to the window size. The 2nd attempt is for when the difference changes with the size.
    for _ in range(MAX_ATTEMPTS):
        window_width, window_height = get_window_size(browser_driver)
        viewport_width, viewport_height = get_viewport_size(browser_driver)
        set_window_size(browser_driver, width + window_width - viewport_width, height + window_height - viewport_height)
        if is_viewport_size_reached(browser_driver, width, height):
            return
