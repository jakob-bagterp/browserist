import math
import time

from ..... import helper, helper_download
from .....constant import interval
from .....model.browser.base.driver import BrowserDriver


def wait_until_download_file_size_does_not_increase(
    browser_driver: BrowserDriver, file_name: str, idle_download_timeout: float
) -> None:
    file_path = helper_download.get_file_path(browser_driver, file_name)

    def reset_retries() -> int:
        """Round up, so that the file is never considered idle before the timeout has passed."""

        return math.ceil(idle_download_timeout / interval.MEDIUM)

    def get_file_size() -> int | None:
        """The browser may rename or remove the file at any time, in which case the size is `None`."""

        return helper.file.get_size(file_path, suppress_file_not_found_error=True)

    retries_left = reset_retries()
    file_size = get_file_size()
    while True:
        previous_file_size = file_size
        time.sleep(interval.MEDIUM)
        retries_left -= 1
        file_size = get_file_size()
        if file_size is None:
            return
        if previous_file_size is not None and file_size > previous_file_size:
            retries_left = reset_retries()  # As long as the download is active, reset the timeout.
        if retries_left <= 0:
            return
