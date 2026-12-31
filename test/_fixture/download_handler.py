from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

from browserist import Browser, BrowserSettings, TimeoutSettings, TimeoutStrategy, factory
from browserist.constant import idle_timeout
from browserist.model.download.handler import DownloadHandler


def get(
    browser: Browser, download_dir_entries_before_download: list[str], uses_temporary_file: bool
) -> DownloadHandler:
    def ensure_uses_temporary_file_is_set_predictably(
        download_handler: DownloadHandler, value: bool
    ) -> DownloadHandler:
        """As not all browsers support temporary files, let's ensure that the `_uses_temporary_file` value is set as predicted by the test."""

        property(
            fget=lambda value: value,
            fset=setattr(download_handler, "_uses_temporary_file.setter", lambda: value),
            fdel=None,
        )
        return download_handler

    download_handler = factory.get.download_handler(
        browser_driver=browser._browser_driver,
        download_dir_entries_before_download=download_dir_entries_before_download,
        idle_download_timeout=idle_timeout.VERY_SHORT,
    )
    return ensure_uses_temporary_file_is_set_predictably(download_handler, uses_temporary_file)


def get_without_browser(
    handler_type: type[DownloadHandler],
    download_dir: str | Path,
    download_dir_entries_before_download: list[str] | None = None,
    timeout_strategy: TimeoutStrategy = TimeoutStrategy.STOP,
    idle_download_timeout: float = idle_timeout.VERY_SHORT,
) -> DownloadHandler:
    """Get the download handler of any browser type without starting a browser, as the handler only uses the settings of the browser driver."""

    browser_settings = BrowserSettings(
        headless=True,
        download_dir=download_dir,
        timeout=TimeoutSettings(strategy=timeout_strategy),
        check_connection=False,
    )
    browser_driver = cast(Any, SimpleNamespace(settings=browser_settings))
    return handler_type(browser_driver, download_dir_entries_before_download or [], idle_download_timeout)
