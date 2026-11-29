"""Smoke-test the desktop imports without creating Tkinter windows.
Skip this optional check if the package or display is missing.
"""
import importlib.util
import os
import sys
from unittest import TestCase, skipUnless

_HAS_DESKTOP = sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY"))
_HAS_CUSTOMTKINTER = importlib.util.find_spec("customtkinter") is not None


class GuiTests(TestCase):
    @skipUnless(_HAS_DESKTOP and _HAS_CUSTOMTKINTER, "CustomTkinter and a desktop display are required")
    def test_gui_imports_without_opening_a_window(self) -> None:
        from gui.app import CryptoGuardApp
        from gui.tabs.aes_tab import AesTab
        from gui.tabs.classical import ClassicalTab
        from gui.tabs.hash_sign import HashSignTab
        from gui.tabs.rsa_tab import RsaTab
        from gui.tabs.smart_scan import SmartScanTab

        for widget in (CryptoGuardApp, AesTab, ClassicalTab, HashSignTab, RsaTab, SmartScanTab):
            self.assertTrue(callable(widget))
