import time

from ....constant import timeout
from ....model.browser.base.driver import BrowserDriver
from ...window.get.size import get_window_size
from ...window.set.size import set_window_size
from ..get.size import get_viewport_size

MAX_ATTEMPTS = 2
POLL_INTERVAL_SECONDS = 0.05
RESIZE_TIMEOUT_SECONDS = timeout.SHORT
SETTLE_SECONDS = 0.5


def await_and_get_viewport_size(
    browser_driver: BrowserDriver,
    expected_size: tuple[int, int],
    previous_size: tuple[int, int],
    is_window_resized: bool,
) -> tuple[int, int]:
    """The browser may resize the page shortly after the window, and so an immediate check could return the previous viewport size. Therefore, wait until the viewport gets the expected size, or until it has settled on another size, for example if the browser has a minimum width. If the window is resized, an unchanged viewport is not considered settled before the timeout."""

    start_time = time.monotonic()
    size = get_viewport_size(browser_driver)
    settled_since = time.monotonic()
    while size != expected_size:
        now = time.monotonic()
        is_awaiting_resize = is_window_resized and size == previous_size
        if now - start_time >= RESIZE_TIMEOUT_SECONDS or (
            not is_awaiting_resize and now - settled_since >= SETTLE_SECONDS
        ):
            break
        time.sleep(POLL_INTERVAL_SECONDS)
        new_size = get_viewport_size(browser_driver)
        if new_size != size:
            size, settled_since = new_size, time.monotonic()
    return size


def set_viewport_size(browser_driver: BrowserDriver, width: int, height: int) -> None:
    window_size = get_window_size(browser_driver)
    viewport_size = get_viewport_size(browser_driver)
    requested_size: tuple[int, int] | None = None

    # The outer window is usually larger than the inner viewport, so add the current difference to the window size. The 2nd attempt is for when the difference changes with the size.
    for _ in range(MAX_ATTEMPTS):
        adjusted_size = (width + window_size[0] - viewport_size[0], height + window_size[1] - viewport_size[1])
        if adjusted_size == requested_size:
            return  # The browser doesn't support the size, so don't repeat the same request.
        requested_size = adjusted_size
        set_window_size(browser_driver, *requested_size)

        previous_window_size, previous_viewport_size = window_size, viewport_size
        is_window_resized = get_window_size(browser_driver) != previous_window_size
        viewport_size = await_and_get_viewport_size(
            browser_driver, (width, height), previous_viewport_size, is_window_resized
        )
        window_size = get_window_size(browser_driver)  # Read it after the wait, so that it matches the viewport.
        is_viewport_unchanged = window_size != previous_window_size and viewport_size == previous_viewport_size
        if viewport_size == (width, height) or is_viewport_unchanged:
            return  # If the viewport is still unchanged, the difference is unknown, and a 2nd attempt would be a wrong adjustment.
