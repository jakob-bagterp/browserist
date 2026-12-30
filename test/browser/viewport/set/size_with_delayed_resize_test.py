import time
from typing import Any, cast

import pytest

from browserist.browser.viewport.set import size

START_WINDOW_SIZE = (1024, 866)
MINIMUM_WINDOW_WIDTH = 500


class DelayedWindow:
    """Simulates a browser window where the viewport is resized shortly after the window, and where the window may also report its new size late."""

    def __init__(
        self, resize_delay_seconds: float, narrow_frame_height: int = 200, window_delay_seconds: float = 0
    ) -> None:
        self.resize_delay_seconds = resize_delay_seconds
        self.narrow_frame_height = narrow_frame_height
        self.window_delay_seconds = window_delay_seconds
        self.previous_window = self.window = START_WINDOW_SIZE
        self.previous_viewport = self.viewport = (1024, 666)
        self.resized_at = self.window_reported_at = 0.0
        self.number_of_resizes = 0

    def get_window_size(self, _: Any) -> tuple[int, int]:
        return self.window if time.monotonic() >= self.window_reported_at else self.previous_window

    def set_window_size(self, _: Any, width: int, height: int) -> None:
        self.previous_viewport = self.get_viewport_size(None)
        self.previous_window = self.get_window_size(None)
        self.window = (max(width, MINIMUM_WINDOW_WIDTH), height)
        frame_height = self.narrow_frame_height if width < 1000 else 200
        self.viewport = (self.window[0], height - frame_height)
        self.resized_at = time.monotonic() + self.resize_delay_seconds
        self.window_reported_at = time.monotonic() + self.window_delay_seconds
        self.number_of_resizes += 1

    def get_viewport_size(self, _: Any) -> tuple[int, int]:
        return self.viewport if time.monotonic() >= self.resized_at else self.previous_viewport


def set_viewport_size(window: DelayedWindow, width: int, height: int, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("get_window_size", "set_window_size", "get_viewport_size"):
        monkeypatch.setattr(size, name, getattr(window, name))
    size.set_viewport_size(cast(Any, None), width, height)


@pytest.mark.parametrize("resize_delay_seconds", [0, 0.2, 1.5])
@pytest.mark.parametrize("width, height", [(1024, 600), (666, 666), (1024, 666)])
def test_set_viewport_size_when_viewport_is_resized_after_window(
    width: int, height: int, resize_delay_seconds: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = DelayedWindow(resize_delay_seconds)
    set_viewport_size(window, width, height, monkeypatch)
    assert window.viewport == (width, height)
    assert window.number_of_resizes == 1


@pytest.mark.parametrize("window_delay_seconds", [0, 0.1])
def test_set_viewport_size_when_frame_changes_with_size(
    window_delay_seconds: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = DelayedWindow(
        resize_delay_seconds=window_delay_seconds, narrow_frame_height=212, window_delay_seconds=window_delay_seconds
    )
    set_viewport_size(window, 666, 600, monkeypatch)
    assert window.viewport == (666, 600)
    assert window.number_of_resizes == 2


def test_set_viewport_size_does_not_repeat_request_for_unsupported_size(monkeypatch: pytest.MonkeyPatch) -> None:
    window = DelayedWindow(resize_delay_seconds=0.2)
    set_viewport_size(window, 375, 667, monkeypatch)
    assert window.viewport == (MINIMUM_WINDOW_WIDTH, 667)
    assert window.number_of_resizes == 1


def test_set_viewport_size_does_not_adjust_by_unchanged_viewport(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(size, "RESIZE_TIMEOUT_SECONDS", 0.7)
    window = DelayedWindow(resize_delay_seconds=60)
    set_viewport_size(window, 1024, 600, monkeypatch)
    assert window.viewport == (1024, 600)
    assert window.number_of_resizes == 1
