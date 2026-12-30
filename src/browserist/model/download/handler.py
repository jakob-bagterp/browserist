import os
import re
from abc import ABC, abstractmethod
from pathlib import Path

from ... import helper_iteration
from ...browser.wait.until.download_file.exists import wait_until_download_file_exists
from ...browser.wait.until.download_file.size_does_not_increase import wait_until_download_file_size_does_not_increase
from ...constant import interval
from ...exception.download import DownloadHandlerMultipleFinalFilesError, DownloadHandlerMultipleTemporaryFilesError
from ...helper.directory import get_entries as get_directory_entries
from ...helper.file import exists as file_exists
from ...helper.file import get_size as get_file_size
from ..browser.base.driver import BrowserDriver
from ..type.path import FilePath

# Chromium browsers on Windows name the preliminary temporary file with a GUID, for example `3f2504e0-4f89-41d3-9a0c-0305e82c3301.tmp`.
PRELIMINARY_TEMPORARY_FILE_PATTERN = re.compile(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}\.tmp", re.IGNORECASE)


class DownloadHandler(ABC):
    """Abstract class that contains the download handler methods for various browser types."""

    __slots__ = [
        "_browser_driver",
        "_download_dir",
        "_download_dir_entries_before_download",
        "_idle_download_timeout",
        "_temporary_file",
        "_final_file",
    ]

    def __init__(
        self,
        browser_driver: BrowserDriver,
        download_dir_entries_before_download: list[str],
        idle_download_timeout: float,
    ) -> None:
        self._browser_driver: BrowserDriver = browser_driver
        self._download_dir: FilePath = browser_driver.settings._download_dir
        self._download_dir_entries_before_download: list[str] = download_dir_entries_before_download
        self._idle_download_timeout: float = idle_download_timeout
        self._temporary_file: FilePath | None = None
        self._final_file: FilePath | None = None

    @property
    @abstractmethod
    def _uses_temporary_file(self) -> bool:
        """Configuration property to set if the browser uses temporary files for downloads."""

        raise NotImplementedError  # pragma: no cover

    @property
    @abstractmethod
    def _temporary_file_predicts_final_file(self) -> bool:
        """Some browsers add a temporary file extension to the download file, making it easier to determine what the name of the final file is."""

        raise NotImplementedError  # pragma: no cover

    @property
    @abstractmethod
    def _temporary_file_extension(self) -> str:
        """Property to define the temporary file extension used by the given browser.

        For example: `.download` for Safari, `.crdownload` for Chrome, `.part` for Firefox, etc."""

        raise NotImplementedError  # pragma: no cover

    @property
    def _uses_placeholder_file(self) -> bool:
        """While downloading, some browsers keep an empty placeholder with the name of the final file next to the temporary file, and may also rename the temporary file. This applies to Firefox."""

        return False

    @abstractmethod
    def _is_preliminary_temporary_file(self, file_name: str) -> bool:
        """Some browsers may use transient preliminary download files, for example `.com.google.Chrome.1a2b3c` for Chrome, that evaporates quickly until a temporary file is created. Check whether a file name appears to be a preliminary temporary file for the specific browser."""

        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    def _is_temporary_file(self, file_name: str) -> bool:
        """If browsers use temporary download files, they all have different formats. Check whether a file name appears to be a temporary file for the specific browser."""

        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    def _get_temporary_file_from_expected_file(self, expected_file_name: str) -> str:
        """If a browser's temporary download file predicts the final file name – for instance by adding an extension – this method will yield a candidate for the name of the temporary file."""

        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    def _get_temporary_file_without_extension(self) -> str:
        """If a browser's temporary download file predicts the final file name – for instance by adding an extension – this method will yield a candidate for the name of the final file."""

        raise NotImplementedError  # pragma: no cover

    def _as_download_dir_path(self, file_name: str) -> FilePath:
        """Get the path of a given file in the download directory."""

        return FilePath(os.path.join(self._download_dir, file_name))

    def _get_new_download_dir_entries(self) -> list[str]:
        """Get the files in the download directory that didn't exist before the download."""

        return [
            file
            for file in get_directory_entries(self._download_dir)
            if file not in self._download_dir_entries_before_download
        ]

    def _await_no_preliminary_temporary_file(self) -> None:
        """If the browser uses preliminary temporary files transiently before a temporary file is created, wait until any preliminary files has evaporated."""

        def has_any_new_preliminary_temporary_files() -> bool:
            return any(self._is_preliminary_temporary_file(file) for file in self._get_new_download_dir_entries())

        helper_iteration.retry.until_condition_is_false(
            self._browser_driver,
            func=has_any_new_preliminary_temporary_files,
            timeout=self._idle_download_timeout,
            func_uses_browser_driver=False,
        )

    def _attempt_to_get_temporary_file(self) -> FilePath | None:
        """Attempt to get the name of the temporary file of the current download."""

        def get_temporary_file_candidates() -> list[str]:
            return [file for file in self._get_new_download_dir_entries() if self._is_temporary_file(file)]

        if self._uses_temporary_file:
            temporary_file_candidates = get_temporary_file_candidates()
            match len(temporary_file_candidates):
                case 0:  # It may be that the download has already finished, and so the temporary file may have been cleaned up.
                    self._temporary_file = None
                case 1:
                    self._temporary_file = self._as_download_dir_path(temporary_file_candidates[0])
                case _:
                    self._temporary_file = None
                    raise DownloadHandlerMultipleTemporaryFilesError(temporary_file_candidates)
        return self._temporary_file

    def _await_temporary_file(self) -> None:
        """Wait until there is no temporary file of the current download. If the temporary file stays idle, the download is stalled and times out."""

        last_temporary_file = self._temporary_file
        while (temporary_file := self._attempt_to_get_temporary_file()) is not None:
            last_temporary_file = temporary_file
            wait_until_download_file_size_does_not_increase(
                self._browser_driver, temporary_file.name, self._idle_download_timeout
            )
            # As the idle time has already passed, a single retry is enough. Never time out if the timeout is bypassed.
            helper_iteration.retry.until_condition_is_false(
                self._browser_driver,
                temporary_file.name,
                func=self._is_temporary_file,
                timeout=interval.DEFAULT if self._idle_download_timeout > 0 else 0,
                func_uses_browser_driver=False,
            )
            if self._is_temporary_file(temporary_file.name):
                break  # The download is stalled, but the timeout strategy is to continue.
            if not self._uses_placeholder_file:
                break  # The temporary file isn't renamed during the download, so any other temporary file belongs to another download.
        self._temporary_file = last_temporary_file  # Is needed later to predict the final file.

    def _attempt_to_get_final_file(self) -> FilePath | None:
        """Attempt to get the file name of the current download."""

        def get_final_file_candidate() -> str | None:
            file_candidates = self._get_new_download_dir_entries()
            if self._uses_placeholder_file:  # Prefer the placeholder over the temporary file.
                file_candidates = [
                    file for file in file_candidates if not file.endswith(self._temporary_file_extension)
                ] or file_candidates
            match len(file_candidates):
                case 0:
                    return None
                case 1:
                    return file_candidates[0]
                case _:
                    raise DownloadHandlerMultipleFinalFilesError(file_candidates)

        def quick_exit_is_possibly_and_final_file_is_already_downloaded() -> bool:
            if self._temporary_file_predicts_final_file and self._temporary_file is not None:
                file_candidate = self._get_temporary_file_without_extension()
                file_candidate_path = self._as_download_dir_path(file_candidate)
                if file_exists(file_candidate_path):
                    self._final_file = file_candidate_path
                    return True
            return False

        def is_temporary_file_or_renamed_since_listed(file_name: str) -> bool:
            """The browser may rename the temporary file to the final file just after the download directory is listed, and so a temporary file candidate may no longer exist when checked."""

            if self._is_temporary_file(file_name):
                return True
            return file_name.endswith(self._temporary_file_extension) and not file_exists(
                self._as_download_dir_path(file_name)
            )

        if quick_exit_is_possibly_and_final_file_is_already_downloaded():
            return self._final_file

        file_candidate = get_final_file_candidate()
        if file_candidate is None:
            self._final_file = None
            return self._final_file
        if is_temporary_file_or_renamed_since_listed(
            file_candidate
        ):  # In esoteric cases where the temporary file has passed through earlier checks, the final file candidate may be a temporary file.
            if self._temporary_file_predicts_final_file and self._temporary_file is not None:
                file_candidate = self._get_temporary_file_without_extension()
            else:
                temporary_file = file_candidate
                self._await_temporary_file()
                file_candidate = get_final_file_candidate()
                if file_candidate is None:
                    # The temporary file is gone without a final file to replace it, e.g. if the download was cancelled. Keep the temporary file as the candidate, so that waiting for it times out instead of returning an empty path.
                    file_candidate = temporary_file
        self._final_file = self._as_download_dir_path(file_candidate)
        return self._final_file

    def _await_files_in_download_dir(self) -> None:
        """Ensure that the browser has a short moment to do file operations on the disk. Files that existed before the download are ignored."""

        def has_new_files_in_download_dir() -> bool:
            return len(self._get_new_download_dir_entries()) > 0

        helper_iteration.retry.until_condition_is_true(
            self._browser_driver,
            func=has_new_files_in_download_dir,
            timeout=max(self._idle_download_timeout, interval.DEFAULT) if self._idle_download_timeout > 0 else 0,
            func_uses_browser_driver=False,
        )

    def wait_for_expected_file(self, expected_file_name: str) -> None:
        """Wait for the expected file to be downloaded. If not found, an exception is raised."""

        def is_placeholder_of_unfinished_download() -> bool:
            return (
                self._uses_placeholder_file
                and get_file_size(expected_file_path, suppress_file_not_found_error=True) == 0
                and self._attempt_to_get_temporary_file() is not None
            )

        def quick_exit_is_possibly_with_confirmed_final_file_and_then_await_download(expected_file_name: str) -> bool:
            """If it's a small, fast download, the temporary file may only be short-lived, or maybe the final file is already ready, and so let's check for the final file first for quick return."""

            if file_exists(expected_file_path):
                wait_until_download_file_size_does_not_increase(
                    self._browser_driver, expected_file_name, self._idle_download_timeout
                )
                if is_placeholder_of_unfinished_download():
                    self._await_temporary_file()
                return file_exists(expected_file_path)
            else:
                return False

        def temporary_file_yields_final_file_then_await_download(expected_file_name: str) -> bool:
            if self._temporary_file_predicts_final_file:
                expected_temporary_file_name = self._get_temporary_file_from_expected_file(expected_file_name)
                wait_until_download_file_size_does_not_increase(
                    self._browser_driver, expected_temporary_file_name, self._idle_download_timeout
                )
                wait_until_download_file_size_does_not_increase(
                    self._browser_driver, expected_file_name, self._idle_download_timeout
                )
                return True if file_exists(expected_file_path) else False
            else:
                return False

        def temporary_file_is_found_then_await_download_of_final_file(expected_file_name: str) -> bool:
            if not self._temporary_file_predicts_final_file:
                if self._attempt_to_get_temporary_file() and self._temporary_file is not None:
                    wait_until_download_file_size_does_not_increase(
                        self._browser_driver, self._temporary_file.name, self._idle_download_timeout
                    )
                wait_until_download_file_size_does_not_increase(
                    self._browser_driver, expected_file_name, self._idle_download_timeout
                )
                return True if file_exists(expected_file_path) else False
            else:
                return False

        self._await_files_in_download_dir()
        expected_file_path = self._as_download_dir_path(expected_file_name)
        if quick_exit_is_possibly_with_confirmed_final_file_and_then_await_download(expected_file_name):
            return
        # If no quick exit is possible, let's fall back to checking for the temporary and final files.
        self._await_no_preliminary_temporary_file()
        if temporary_file_yields_final_file_then_await_download(expected_file_name):
            return
        elif temporary_file_is_found_then_await_download_of_final_file(expected_file_name):
            return
        wait_until_download_file_exists(self._browser_driver, expected_file_name, self._idle_download_timeout)
        wait_until_download_file_size_does_not_increase(
            self._browser_driver, expected_file_name, self._idle_download_timeout
        )

    def await_and_get_final_file(self) -> Path:
        """Await the download to finish and return the file path."""

        def await_temporary_files_and_attempt_to_get_final_file() -> None:
            self._temporary_file = None
            self._await_no_preliminary_temporary_file()
            self._await_temporary_file()
            self._attempt_to_get_final_file()

        self._await_files_in_download_dir()
        has_download_started = len(self._get_new_download_dir_entries()) > 0
        await_temporary_files_and_attempt_to_get_final_file()
        if self._final_file is None and has_download_started:
            # The files are gone without a final file to replace them, e.g. if the download was cancelled. Wait for a new file, so that it times out instead of returning an empty path.
            self._await_files_in_download_dir()
            await_temporary_files_and_attempt_to_get_final_file()
        if self._final_file is not None:
            self.wait_for_expected_file(self._final_file)
        return self._final_file.path if self._final_file is not None else Path("")
