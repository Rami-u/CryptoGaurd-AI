"""Build the main window and deliver worker results on the Tkinter thread.
Tabs collect input and display results from the controller.
"""
from queue import Empty, Queue
from tkinter import TclError, filedialog
from typing import Callable

import customtkinter as ctk

from gui.tabs.aes_tab import AesTab
from gui.tabs.classical import ClassicalTab
from gui.tabs.hash_sign import HashSignTab
from gui.tabs.rsa_tab import RsaTab
from gui.tabs.smart_scan import SmartScanTab
from gui.widgets import TEXT_FILES
from services import controller

_POLL_MS = 40
_STATUS_STYLE = {
    "ok": ("✓", ("#D9F2E5", "#163D31"), ("#184E38", "#C7F5DC")),
    "warning": ("!", ("#FFF0CC", "#503F1B"), ("#654309", "#FFE8AA")),
    "error": ("×", ("#FBE0DF", "#572B31"), ("#88252D", "#FFD8DA")),
}


class CryptoGuardApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("CryptoGuard AI")
        self.geometry("1120x760")
        self.minsize(1000, 700)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._active = 0

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(12, 0))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="CryptoGuard AI", font=ctk.CTkFont(size=26, weight="bold")).grid(row=0, sticky="w")
        self.progress = ctk.CTkProgressBar(header, mode="indeterminate", width=110)
        self.progress.grid(row=0, column=1, sticky="e")
        self.progress.grid_remove()

        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=24, pady=(6, 10))
        self.views = {}
        tab_types = {
            "Smart Scan": SmartScanTab, "Classical": ClassicalTab, "AES": AesTab,
            "RSA": RsaTab, "Hash / Sign": HashSignTab,
        }
        for name, tab_type in tab_types.items():
            view = tab_type(self.tabs.add(name), self)
            view.pack(fill="both", expand=True, padx=10, pady=10)
            self.views[name] = view
        self.tabs.set("Smart Scan")

        self.status = ctk.CTkLabel(self, text="", anchor="w", corner_radius=9, height=34, padx=12)
        self.status.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 14))
        self.show_result(controller.Result("ok", "Ready."))
        self.submit(controller.initialize_models)

    def show_result(self, result: controller.Result) -> None:
        icon, background, foreground = _STATUS_STYLE[result.status]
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
                self.progress.grid()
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
                    self.progress.grid_remove()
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
        self.tabs.set(name)
        self.show_result(controller.Result("ok", f"Text loaded into {name}."))

    def report_callback_exception(self, exc: type[BaseException], value: BaseException, trace: object) -> None:
        self.show_result(controller.Result("error", "The action could not be completed."))
