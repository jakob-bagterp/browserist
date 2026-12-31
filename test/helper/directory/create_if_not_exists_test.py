import os
from pathlib import Path

import pytest

from browserist import helper
from browserist.model.type.path import FilePath


def test_create_if_not_exists(tmp_path: Path) -> None:
    directory = tmp_path / "parent" / "downloads"
    for _ in range(2):
        helper.directory.create_if_not_exists(FilePath(str(directory)))
        assert directory.is_dir()


def test_create_if_not_exists_when_created_by_another_process_after_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "downloads"
    path_exists = os.path.exists

    def create_after_check(path: str | os.PathLike[str]) -> bool:
        exists = path_exists(path)
        if os.fspath(path) == str(directory):
            directory.mkdir(exist_ok=True)
        return exists

    monkeypatch.setattr(os.path, "exists", create_after_check)
    helper.directory.create_if_not_exists(FilePath(str(directory)))
    assert directory.is_dir()
