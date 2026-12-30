import pytest

from browserist import helper_download


@pytest.mark.parametrize(
    "file_name, file_extension, expected_file_name",
    [
        ("file.txt.download", ".download", "file.txt"),
        ("report.doc.crdownload", ".crdownload", "report.doc"),
        ("world.rar.crdownload", ".crdownload", "world.rar"),
    ],
)
def test_helper_download_remove_file_extension(file_name: str, file_extension: str, expected_file_name: str) -> None:
    assert helper_download.remove_file_extension(file_name, file_extension) == expected_file_name
