import time
from typing import Any, cast

import pytest

from browserist.browser.viewport.set import size

RESIZE_DELAY_SECONDS = 0.2


class DelayedWindow:
    """Simulates a browser window where the viewport is resized shortly after the window."""

    def __init__(self) -> None:
        self.window = (1024, 866)
        self.frame = (0, 200)
        self.previous_viewport = self.viewport = (1024, 666)
        self.resized_at = 0.0

    def get_window_size(self, _: Any) -> tuple[int, int]:
        return self.window

    def set_window_size(self, _: Any, width: int, height: int) -> None:
        self.previous_viewport = self.viewport
        self.window = (width, height)
        self.viewport = (width - self.frame[0], height - self.frame[1])
        self.resized_at = time.monotonic() + RESIZE_DELAY_SECONDS

    def get_viewport_size(self, _: Any) -> tuple[int, int]:
        return self.viewport if time.monotonic() >= self.resized_at else self.previous_viewport


@pytest.mark.parametrize("width, height", [(1024, 600), (666, 666), (1024, 666)])
def test_set_viewport_size_when_viewport_is_resized_after_window(
    width: int, height: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    window = DelayedWindow()
    for name in ("get_window_size", "set_window_size", "get_viewport_size"):
        monkeypatch.setattr(size, name, getattr(window, name))
    size.set_viewport_size(cast(Any, None), width, height)
    assert window.viewport == (width, height)
