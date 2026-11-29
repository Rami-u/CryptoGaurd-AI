"""Share the text and output controls used by the desktop tabs.
Keep file actions on the controller while widgets display their results.
"""
from pathlib import Path
from tkinter import filedialog
from typing import TYPE_CHECKING, Callable

import customtkinter as ctk

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp
    from services.controller import Result

ALL_FILES = (("All files", "*.*"),)
TEXT_FILES = (("Text files", "*.txt"),) + ALL_FILES
PEM_FILES = (("PEM keys", "*.pem"),) + ALL_FILES


def get_text(widget: ctk.CTkTextbox) -> str:
    return widget.get("1.0", "end-1c")


def set_text(widget: ctk.CTkTextbox, text: str) -> None:
    state = widget.cget("state")
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    if text:
        widget.insert("1.0", text)
    widget.configure(state=state)


class TextActions(ctk.CTkFrame):
    def __init__(
        self, master: ctk.CTkFrame, copy: Callable[[], None], save: Callable[[], None],
        load: Callable[[], None], clear: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.buttons = {}
        for column, (label, command) in enumerate(zip(("Copy", "Save", "Load", "Clear"), (copy, save, load, clear))):
            button = ctk.CTkButton(self, text=label, width=76, command=command)
            button.grid(row=0, column=column, padx=(0, 8))
            self.buttons[label] = button


class OutputPanel(ctk.CTkFrame):
    def __init__(
        self, master: ctk.CTkFrame, app: "CryptoGuardApp", load: Callable[[], None], clear: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.value: str | bytes | None = None
        self.revision = 0
        self.extension = ".txt"
        self.encrypted = False
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self, text="Output", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, sticky="w")
        self.text = ctk.CTkTextbox(self, state="disabled", wrap="word", height=120)
        self.text.grid(row=1, sticky="nsew", pady=(6, 0))
        self.next_steps = ctk.CTkLabel(self, text="", anchor="w", justify="left", wraplength=420)
        self.next_steps.grid(row=2, sticky="ew", pady=(6, 4))
        self.actions = TextActions(self, self._copy, self._save, load, clear)
        self.actions.grid(row=3, sticky="w")
        self.set_output(None)

    def set_output(
        self, value: str | bytes | None, next_steps: str = "", extension: str = ".txt", encrypted: bool = False,
    ) -> None:
        self.revision += 1
        self.value, self.extension, self.encrypted = value, extension, encrypted
        display = f"{len(value):,} bytes ready to save." if isinstance(value, bytes) else (value or "")
        set_text(self.text, display)
        self.next_steps.configure(text=next_steps)
        self.actions.buttons["Copy"].configure(state="normal" if isinstance(value, str) else "disabled")
        self.actions.buttons["Save"].configure(state="normal" if value is not None else "disabled")

    def _copy(self) -> None:
        if isinstance(self.value, str):
            self.app.copy_text(self.value)

    def _save(self) -> None:
        if self.value is not None:
            self.app.save_output(self.value, self.extension, self.encrypted, self.actions.buttons["Save"])


class PayloadInput(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp", *, encrypted_text: bool = False) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.path: str | None = None
        self.revision = 0
        self.encrypted_text = encrypted_text
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.mode = ctk.CTkSegmentedButton(self, values=["Text", "File"], command=self._switch)
        self.mode.grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.mode.set("Text")
        self.text = ctk.CTkTextbox(self, height=120, wrap="word", undo=False)
        self.text.grid(row=1, column=0, sticky="nsew")
        self.files = ctk.CTkFrame(self)
        self.files.grid(row=1, column=0, sticky="nsew")
        self.file_note = ctk.CTkLabel(self.files, text="No file selected", anchor="w", wraplength=390)
        self.file_note.pack(anchor="w", padx=12, pady=(12, 4))
        ctk.CTkButton(self.files, text="Choose file…", command=self._choose_file).pack(anchor="w", padx=12, pady=4)
        self.files.grid_remove()

    def values(self) -> tuple[str, str | None]:
        if self.mode.get() == "File":
            return "", self.path or ""
        return get_text(self.text), None

    def set_input(self, text: str) -> None:
        self.clear()
        self.mode.set("Text")
        self._switch("Text")
        set_text(self.text, text)

    def clear(self) -> None:
        self.revision += 1
        self.path = None
        self.file_note.configure(text="No file selected")
        set_text(self.text, "")

    def load(self, button: ctk.CTkButton) -> None:
        if self.mode.get() == "File":
            self._choose_file()
            return

        revision = self.revision

        def done(result: "Result") -> None:
            if result.status == "ok" and revision == self.revision and self.mode.get() == "Text":
                self.set_input(result.data)

        self.app.load_text(done, button, encrypted=self.encrypted_text)

    def _switch(self, mode: str) -> None:
        if mode == "File":
            self.text.grid_remove()
            self.files.grid()
        else:
            self.files.grid_remove()
            self.text.grid()

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(parent=self.app, filetypes=ALL_FILES)
        if path:
            self.revision += 1
            self.path = path
            self.file_note.configure(text=Path(path).name)


class PemInput(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp", label: str) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.revision = 0
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text=label, anchor="w").grid(row=0, column=0, sticky="ew")
        self.load_button = ctk.CTkButton(self, text="Load PEM", width=84, height=23, command=self._load)
        self.load_button.grid(row=0, column=1, sticky="e", pady=(0, 3))
        self.text = ctk.CTkTextbox(self, height=60, wrap="none", undo=False)
        self.text.grid(row=1, column=0, columnspan=2, sticky="ew")

    def get_value(self) -> str:
        return get_text(self.text)

    def set_value(self, value: str) -> None:
        self.revision += 1
        set_text(self.text, value)

    def set_state(self, state: str) -> None:
        self.text.configure(state=state)
        self.load_button.configure(state=state)

    def _load(self) -> None:
        revision, previous = self.revision, self.get_value()

        def done(result: "Result") -> None:
            if result.status == "ok" and revision == self.revision and self.get_value() == previous:
                self.set_value(result.data)

        self.app.load_text(done, self.load_button, filetypes=PEM_FILES)
