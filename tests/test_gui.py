"""Smoke-test the desktop imports without creating Tkinter windows.
Skip this optional check if the package or display is missing.
"""
import importlib.util
import os
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

_HAS_DESKTOP = sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY"))
_HAS_CUSTOMTKINTER = importlib.util.find_spec("customtkinter") is not None


class GuiTests(TestCase):
    @skipUnless(_HAS_DESKTOP and _HAS_CUSTOMTKINTER, "CustomTkinter and a desktop display are required")
    def test_gui_imports_without_opening_a_window(self) -> None:
        from gui.app import CryptoGuardApp
        from gui.tabs.aes_tab import AesTab
        from gui.tabs.classical import ClassicalTab
        from gui.tabs.dashboard import DashboardTab
        from gui.tabs.file_scan import FileScanTab
        from gui.tabs.hash_sign import HashSignTab
        from gui.tabs.rsa_tab import RsaTab
        from gui.tabs.smart_scan import SmartScanTab

        for widget in (CryptoGuardApp, DashboardTab, FileScanTab, AesTab, ClassicalTab, HashSignTab, RsaTab, SmartScanTab):
            self.assertTrue(callable(widget))

    @skipUnless(_HAS_DESKTOP and _HAS_CUSTOMTKINTER, "CustomTkinter and a desktop display are required")
    def test_navigation_routes_and_dashboard_updates(self) -> None:
        from gui.app import CryptoGuardApp

        app = CryptoGuardApp()
        try:
            app.update()
            for route in ("Dashboard", "Smart Scan", "File Scan", "AES", "RSA", "Hash / Sign", "Classical"):
                app.navigate(route)
                app.update()
                self.assertEqual(app._current_nav, route)

            app.open_integrity("Signature")
            app.update()
            self.assertEqual(app._current_nav, "Signatures")
            self.assertEqual(app.views["Hash / Sign"].mode.get(), "Signature")

            app.record_scan("Smart Scan", "high", 2, "aes-256-gcm")
            self.assertEqual(app.views["Dashboard"].scans_value.cget("text"), "1")
            self.assertEqual(app.views["Dashboard"].risk_value.cget("text"), "High")

            app.apply_to_tab("AES", "sample text", "aes-256-gcm", "high", "store")
            self.assertEqual(app._current_nav, "AES")
        finally:
            app.destroy()

    @skipUnless(_HAS_DESKTOP and _HAS_CUSTOMTKINTER, "CustomTkinter and a desktop display are required")
    def test_smart_scan_and_file_scan_workflows(self) -> None:
        from gui.app import CryptoGuardApp
        from gui.widgets import set_text

        app = CryptoGuardApp()
        try:
            def pump_until(predicate, timeout: float = 4.0) -> None:
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    app.update()
                    if predicate():
                        return
                    time.sleep(0.02)
                self.fail("Timed out waiting for async GUI callback")

            # 1. Smart Scan -> Analyze -> Recommend -> Apply -> Dashboard update
            app.navigate("Smart Scan")
            smart = app.views["Smart Scan"]
            set_text(smart.input, "Hi Ahmed, my card is 4539 1488 0343 6467 and portal password: Sunshine123")
            smart._analyze()
            pump_until(lambda: smart.report is not None and smart.recommendation is not None)
            self.assertEqual(smart.report.level, "high")
            self.assertEqual(smart.recommendation.algorithm, "aes-256-gcm")
            self.assertEqual(app.views["Dashboard"].scans_value.cget("text"), "1")
            smart._apply()
            self.assertEqual(app._current_nav, "AES")

            # 2. File Scan -> Valid UTF-8 file -> Metadata -> Scan -> Dashboard update
            with TemporaryDirectory() as tmp:
                valid_file = Path(tmp) / "sample_notes.txt"
                valid_file.write_text("Contact test@example.org for details.", encoding="utf-8")
                bad_file = Path(tmp) / "binary.bin"
                bad_file.write_bytes(b"\xff\xfe\x00\x01")

                app.navigate("File Scan")
                fscan = app.views["File Scan"]
                with patch("gui.tabs.file_scan.filedialog.askopenfilename", return_value=str(valid_file)):
                    fscan._choose_file()
                pump_until(lambda: fscan.file_text is not None)
                self.assertIn("sample_notes.txt", fscan.file_info.cget("text"))
                self.assertIn("UTF-8", fscan.file_info.cget("text"))

                fscan._scan()
                pump_until(lambda: fscan.report is not None and fscan.recommendation is not None)
                self.assertEqual(fscan.report.level, "medium")
                self.assertEqual(fscan.recommendation.algorithm, "aes-256-gcm")
                self.assertEqual(app.views["Dashboard"].scans_value.cget("text"), "2")

                # 3. File Scan -> Invalid non-UTF-8 file rejected cleanly
                fscan._clear()
                with patch("gui.tabs.file_scan.filedialog.askopenfilename", return_value=str(bad_file)):
                    fscan._choose_file()
                pump_until(lambda: "UTF-8" in app.status.cget("text"))
                self.assertIsNone(fscan.file_text)
                self.assertEqual(fscan.scan_btn.cget("state"), "disabled")
        finally:
            app.destroy()
