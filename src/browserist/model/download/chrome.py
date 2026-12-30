from ... import helper, helper_download
from .handler import PRELIMINARY_TEMPORARY_FILE_PATTERN, DownloadHandler


class ChromeDownloadHandler(DownloadHandler):
    @property
    def _uses_temporary_file(self) -> bool:
        return True

    @property
    def _temporary_file_predicts_final_file(self) -> bool:
        return True

    @property
    def _temporary_file_extension(self) -> str:
        return ".crdownload"

    def _is_preliminary_temporary_file(self, file_name: str) -> bool:
        """When Chrome starts a download, it may create a transient preliminary temporary file, for example `.com.google.Chrome.1a2b3c`, or `.com.google.chrome.for.testing.1a2b3c` for Chrome for Testing, or a GUID with the `.tmp` extension on Windows, that evaporates quickly until a temporary file is created."""

        return (
            file_name.lower().startswith(".com.google.chrome")
            or PRELIMINARY_TEMPORARY_FILE_PATTERN.fullmatch(file_name) is not None
        ) and helper.file.is_file(self._download_dir, file_name)

    def _is_temporary_file(self, file_name: str) -> bool:
        """When Chrome starts a download, it uses `.crdownload` as extension for temporary files.

        For example, it creates the temporary file `file.zip.crdownload` until fully downloaded and then renames it to `file.zip`."""

        return file_name.endswith(self._temporary_file_extension) and helper.file.is_file(self._download_dir, file_name)

    def _get_temporary_file_from_expected_file(self, expected_file_name: str) -> str:
        return helper_download.add_file_extension(expected_file_name, self._temporary_file_extension)

    def _get_temporary_file_without_extension(self) -> str:
        if self._temporary_file is not None:
            return helper_download.remove_file_extension(self._temporary_file.name, self._temporary_file_extension)
        else:
            return ""
