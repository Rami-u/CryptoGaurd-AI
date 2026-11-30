"""Smoke-test the optional desktop imports without starting a window.
The Python bridge contract is tested separately from PyWebView.
"""
import importlib.util
import os
import sys

import pytest

_HAS_DESKTOP = sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY"))


@pytest.mark.skipif(
    not _HAS_DESKTOP or importlib.util.find_spec("webview") is None,
    reason="PyWebView and a desktop display are required",
)
def test_desktop_import_smoke():
    import desktop
    import webview

    assert callable(desktop.main)
    assert callable(webview.create_window)
