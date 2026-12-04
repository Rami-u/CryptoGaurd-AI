"""Open the React workspaces in a local PyWebView window.
Production reads an embedded Vite document. Development uses the loopback Vite server.
"""
import argparse
import sys
from pathlib import Path

from services.desktop_bridge import DesktopBridge

_TITLE = "CryptoGuard AI"
_DEV_URL = "http://127.0.0.1:5173/"
_FRONTEND = Path(__file__).resolve().parent / "frontend" / "dist" / "index.html"
_BUILD_MESSAGE = "Build the desktop interface with npm --prefix frontend run build, then retry."


def _frontend_html() -> str:
    try:
        html = _FRONTEND.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        raise RuntimeError(_BUILD_MESSAGE) from None
    if '<meta http-equiv="Content-Security-Policy"' not in html:
        raise RuntimeError(_BUILD_MESSAGE)
    return html


def _report_error(message: str) -> int:
    if sys.stderr is not None:
        print(message, file=sys.stderr)
    elif sys.platform == "win32":
        # A windowed executable has no terminal for startup errors.
        from ctypes import windll

        windll.user32.MessageBoxW(None, message, _TITLE, 0x10)
    return 1


def _selected_path(selection: str | tuple[str, ...] | None) -> str | None:
    if isinstance(selection, str):
        return selection or None
    return selection[0] if selection else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Launch the CryptoGuard AI desktop interface.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dev", action="store_true", help="Load the loopback Vite server for hot reload.")
    mode.add_argument("--check-build", action="store_true", help="Check the embedded build without opening a window.")
    args = parser.parse_args()
    try:
        html = None if args.dev else _frontend_html()
    except RuntimeError as error:
        return _report_error(str(error))
    if args.check_build:
        if sys.stdout is not None:
            print("Embedded desktop interface found.")
        return 0
    try:
        import webview
    except ImportError:
        return _report_error("Install the desktop dependencies with python -m pip install -r requirements.txt.")

    def open_dialog(file_types: tuple[str, ...]) -> str | None:
        return _selected_path(window.create_file_dialog(webview.FileDialog.OPEN, file_types=file_types))

    def save_dialog(filename: str, file_types: tuple[str, ...]) -> str | None:
        selection = window.create_file_dialog(webview.FileDialog.SAVE, save_filename=filename, file_types=file_types)
        return _selected_path(selection)

    bridge = DesktopBridge(open_dialog, save_dialog)
    webview.settings["ALLOW_FILE_URLS"] = False
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
    try:
        window = webview.create_window(
            _TITLE, url=_DEV_URL if args.dev else None, html=html, js_api=bridge,
            width=1280, height=820, min_size=(1000, 700), text_select=True, background_color="#101617",
        )
        webview.start(gui="edgechromium" if sys.platform == "win32" else None, private_mode=True)
    except Exception:
        return _report_error("Could not open the desktop window. On Windows, check the WebView2 Runtime installation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
