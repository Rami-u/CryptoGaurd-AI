"""Build the main window and deliver worker results on the Tkinter thread.
Sidebar navigation routes between the dashboard, scan views, and crypto workspaces.
"""
from queue import Empty, Queue
from tkinter import TclError, filedialog
from typing import Callable

import customtkinter as ctk

from gui import theme
from gui.tabs.aes_tab import AesTab
from gui.tabs.classical import ClassicalTab
from gui.tabs.dashboard import DashboardTab
from gui.tabs.file_scan import FileScanTab
from gui.tabs.hash_sign import HashSignTab
from gui.tabs.rsa_tab import RsaTab
from gui.tabs.smart_scan import SmartScanTab
from gui.widgets import TEXT_FILES
from services import controller

_POLL_MS = 40
_NAV_ITEMS = (
    ("Dashboard", "▣  Dashboard", "Security Overview", lambda app: app.navigate("Dashboard")),
    ("Smart Scan", "⌕  Smart Scan", "Text & PII Detection", lambda app: app.navigate("Smart Scan")),
    ("File Scan", "▤  File Scan", "Local File Risk Scan", lambda app: app.navigate("File Scan")),
    ("AES", "◈  AES-256-GCM", "Symmetric Encryption & Password Check", lambda app: app.navigate("AES")),
    ("RSA", "⚿  RSA-2048", "Asymmetric Hybrid Encryption & Keys", lambda app: app.navigate("RSA")),
    ("Hash / Sign", "✓  Hash & HMAC", "SHA-256 & HMAC Integrity", lambda app: app.open_integrity("SHA-256")),
    ("Signatures", "✎  Signatures", "RSA-PSS Digital Signatures", lambda app: app.open_integrity("Signature")),
    ("Classical", "⟲  Classical", "Educational Ciphers (Insecure)", lambda app: app.navigate("Classical")),
)


class CryptoGuardApp(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        super().__init__()
        self.title("CryptoGuard AI")
        self.geometry("1180x780")
        self.minsize(1000, 700)
        self.configure(fg_color=theme.BG_APP)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._active = 0
        self._current_nav = "Dashboard"

        # Sidebar navigation
        sidebar = ctk.CTkFrame(self, width=220, fg_color=theme.BG_SIDEBAR, corner_radius=0)
        sidebar.grid(row=0, column=0, rowspan=3, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(10, weight=1)

        ctk.CTkLabel(
            sidebar, text="CryptoGuard AI", font=theme.font_title(), text_color=theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(18, 2))
        ctk.CTkLabel(
            sidebar, text="Cybersecurity Suite", font=theme.font_small(), text_color=theme.ACCENT_PRIMARY, anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))

        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        for idx, (nav_key, label, _subtitle, handler) in enumerate(_NAV_ITEMS, start=2):
            btn = ctk.CTkButton(
                sidebar, text=label, anchor="w", height=36, corner_radius=8,
                fg_color="transparent", text_color=theme.TEXT_PRIMARY, hover_color=theme.SIDEBAR_HOVER,
                command=lambda fn=handler: fn(self),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=12, pady=3)
            self.nav_buttons[nav_key] = btn

        self.theme_switch = ctk.CTkSwitch(
            sidebar, text="Dark Mode", command=self._toggle_theme, font=theme.font_small(),
        )
        self.theme_switch.grid(row=11, column=0, sticky="w", padx=16, pady=(8, 16))
        self.theme_switch.select()

        # Top header with breadcrumb & offline badge
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=1, sticky="ew", padx=22, pady=(14, 6))
        header.grid_columnconfigure(0, weight=1)
        self.breadcrumb = ctk.CTkLabel(
            header, text="CryptoGuard AI  /  Dashboard", font=theme.font_small(), text_color=theme.ACCENT_PRIMARY, anchor="w",
        )
        self.breadcrumb.grid(row=0, column=0, sticky="w")
        self.page_title = ctk.CTkLabel(
            header, text="Dashboard", font=theme.font_title(), text_color=theme.TEXT_PRIMARY, anchor="w",
        )
        self.page_title.grid(row=1, column=0, sticky="w")
        self.page_subtitle = ctk.CTkLabel(
            header, text="Security Overview",
            font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w",
        )
        self.page_subtitle.grid(row=2, column=0, sticky="w")

        right_header = ctk.CTkFrame(header, fg_color="transparent")
        right_header.grid(row=0, column=1, rowspan=3, sticky="e")
        ctk.CTkLabel(
            right_header, text="●  OFFLINE · LOCAL", font=theme.font_badge(),
            fg_color=theme.STATUS_STYLE["ok"][1], text_color=theme.STATUS_STYLE["ok"][2],
            corner_radius=12, padx=10, height=24,
        ).pack(anchor="e", pady=(0, 6))
        self.progress = ctk.CTkProgressBar(right_header, mode="indeterminate", width=130)
        self.progress.pack(anchor="e")
        self.progress.pack_forget()

        # Content stack
        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=1, column=1, sticky="nsew", padx=22, pady=(4, 8))
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        self.views: dict[str, ctk.CTkFrame] = {}
        view_types = {
            "Dashboard": DashboardTab,
            "Smart Scan": SmartScanTab,
            "File Scan": FileScanTab,
            "Classical": ClassicalTab,
            "AES": AesTab,
            "RSA": RsaTab,
            "Hash / Sign": HashSignTab,
        }
        for name, view_type in view_types.items():
            view = view_type(self.content, self)
            view.grid(row=0, column=0, sticky="nsew")
            self.views[name] = view

        # Consistent result bar
        self.status = ctk.CTkLabel(self, text="", anchor="w", corner_radius=9, height=34, padx=12)
        self.status.grid(row=2, column=1, sticky="ew", padx=22, pady=(0, 14))
        self.show_result(controller.Result("ok", "Ready."))
        self.navigate("Dashboard")
        self.submit(controller.initialize_models, done=self._on_models_initialized)

    def _on_models_initialized(self, result: controller.Result) -> None:
        dashboard = self.views.get("Dashboard")
        if isinstance(dashboard, DashboardTab):
            dashboard.set_model_status(result.status, result.message)

    def _toggle_theme(self) -> None:
        ctk.set_appearance_mode("dark" if self.theme_switch.get() else "light")

    def navigate(self, name: str, *, nav_highlight: str | None = None) -> None:
        if name not in self.views:
            return
        self.views[name].tkraise()
        active_key = nav_highlight or name
        self._current_nav = active_key
        subtitle = next((sub for key, _lbl, sub, _ in _NAV_ITEMS if key == active_key), "")
        self.breadcrumb.configure(text=f"CryptoGuard AI  /  {active_key}")
        self.page_title.configure(text=active_key)
        self.page_subtitle.configure(text=subtitle)
        for key, btn in self.nav_buttons.items():
            btn.configure(fg_color=theme.SIDEBAR_ACTIVE if key == active_key else "transparent")

    def open_integrity(self, mode_label: str) -> None:
        hash_view = self.views["Hash / Sign"]
        if isinstance(hash_view, HashSignTab):
            hash_view.select_mode(mode_label)
        self.navigate("Hash / Sign", nav_highlight="Signatures" if mode_label == "Signature" else "Hash / Sign")

    def record_scan(self, source: str, level: str, findings_count: int, algorithm: str) -> None:
        dashboard = self.views.get("Dashboard")
        if isinstance(dashboard, DashboardTab):
            dashboard.record_scan(source, level, findings_count, algorithm)

    def show_result(self, result: controller.Result) -> None:
        icon, background, foreground = theme.STATUS_STYLE[result.status]
        self.status.configure(text=f"{icon}  {result.message}", fg_color=background, text_color=foreground)

    def submit(
        self, work: Callable[[], controller.Result], done: Callable[[controller.Result], None] | None = None,
        button: ctk.CTkButton | None = None, *, display: bool = True, progress: bool = True,
    ) -> None:
        results: Queue[controller.Result] = Queue()
        if button is not None:
            button.configure(state="disabled")
        if progress:
            self._active += 1
            if self._active == 1:
                self.progress.pack(anchor="e")
                self.progress.start()
        controller.submit(work, results)

        def poll() -> None:
            try:
                result = results.get_nowait()
            except Empty:
                self.after(_POLL_MS, poll)
                return
            if button is not None:
                button.configure(state="normal")
            if progress:
                self._active -= 1
                if self._active == 0:
                    self.progress.stop()
                    self.progress.pack_forget()
            if display:
                self.show_result(result)
            if done is not None:
                done(result)

        self.after(_POLL_MS, poll)

    def copy_text(self, value: str) -> None:
        if not value:
            self.show_result(controller.Result("warning", "There is no text to copy."))
            return
        try:
            self.clipboard_clear()
            self.clipboard_append(value)
        except TclError:
            self.show_result(controller.Result("error", "Could not copy to the clipboard."))
            return
        self.show_result(controller.Result("ok", "Copied."))

    def load_text(
        self, done: Callable[[controller.Result], None], button: ctk.CTkButton | None = None, *,
        filetypes: tuple[tuple[str, str], ...] = TEXT_FILES, encrypted: bool = False,
    ) -> None:
        path = filedialog.askopenfilename(parent=self, filetypes=filetypes)
        if path:
            self.submit(lambda: controller.load_text(path, encrypted), done, button)

    def save_output(
        self, value: str | bytes, extension: str, encrypted: bool = False, button: ctk.CTkButton | None = None,
    ) -> None:
        path = filedialog.asksaveasfilename(parent=self, defaultextension=extension)
        if path:
            self.submit(lambda: controller.save_output(path, value, encrypted), button=button)

    def apply_to_tab(self, name: str, text: str, algorithm: str, risk: str, intent: str) -> None:
        self.views[name].apply_text(text, algorithm, risk, intent)
        nav_key = "Signatures" if (name == "Hash / Sign" and algorithm == "rsa-pss") else name
        self.navigate(name, nav_highlight=nav_key)
        self.show_result(controller.Result("ok", f"Text loaded into {name}."))

    def report_callback_exception(self, exc: type[BaseException], value: BaseException, trace: object) -> None:
        self.show_result(controller.Result("error", "The action could not be completed."))
