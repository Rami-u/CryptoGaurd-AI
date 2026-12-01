"""Share the text and output controls used by the desktop tabs.
Keep file actions on the controller while widgets display their results.
"""
from pathlib import Path
from tkinter import filedialog
from typing import TYPE_CHECKING, Callable

import customtkinter as ctk

from gui import theme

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
            button = theme.secondary_button(self, label, command, width=78, height=32)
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
        ctk.CTkLabel(self, text="Output", font=theme.font_section(), text_color=theme.TEXT_PRIMARY).grid(row=0, sticky="w")
        self.text = ctk.CTkTextbox(self, state="disabled", wrap="word", height=120, font=theme.font_mono(), **theme.textbox_kwargs())
        self.text.grid(row=1, sticky="nsew", pady=(6, 0))
        self.next_steps = ctk.CTkLabel(
            self, text="", anchor="w", justify="left", wraplength=420, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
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
        theme.set_button_enabled(self.actions.buttons["Copy"], isinstance(value, str), primary=False)
        theme.set_button_enabled(self.actions.buttons["Save"], value is not None, primary=False)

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
        self.text = ctk.CTkTextbox(self, height=120, wrap="word", undo=False, font=theme.font_body(), **theme.textbox_kwargs())
        self.text.grid(row=1, column=0, sticky="nsew")
        self.files = theme.create_card(self)
        self.files.grid(row=1, column=0, sticky="nsew")
        self.file_note = ctk.CTkLabel(
            self.files, text="No file selected", anchor="w", wraplength=390, text_color=theme.TEXT_MUTED,
        )
        self.file_note.pack(anchor="w", padx=14, pady=(14, 6))
        theme.secondary_button(self.files, "Choose file…", self._choose_file, width=140).pack(anchor="w", padx=14, pady=4)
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
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp", label: str, *, protected: bool = False) -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.revision = 0
        self._protected = protected
        self._hidden_value = ""
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(self, text=label, anchor="w", font=theme.font_small(), text_color=theme.TEXT_PRIMARY).grid(
            row=0, column=0, sticky="ew",
        )
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=0, column=1, sticky="e", pady=(0, 3))
        if protected:
            self.show_toggle = ctk.CTkCheckBox(
                controls, text="Show", width=56, checkbox_width=18, checkbox_height=18,
                font=theme.font_small(), command=self._toggle_visibility,
            )
            self.show_toggle.grid(row=0, column=0, padx=(0, 8))
        else:
            self.show_toggle = None
        self.load_button = theme.secondary_button(controls, "Load PEM", self._load, width=86, height=26)
        self.load_button.grid(row=0, column=1)
        self.text = ctk.CTkTextbox(
            self, height=58, wrap="none", undo=False, font=theme.font_mono(), **theme.textbox_kwargs(),
        )
        self.text.grid(row=1, column=0, columnspan=2, sticky="ew")

    def _is_masked(self) -> bool:
        return self._protected and self.show_toggle is not None and not self.show_toggle.get() and bool(self._hidden_value)

    def _toggle_visibility(self) -> None:
        if self.show_toggle is None:
            return
        if self.show_toggle.get():
            self.text.configure(state="normal")
            set_text(self.text, self._hidden_value)
        else:
            self._hidden_value = get_text(self.text) if self.text.cget("state") == "normal" else self._hidden_value
            if self._hidden_value:
                set_text(self.text, "•••••• Private key loaded (protected — check Show to view or edit) ••••••")
                self.text.configure(state="disabled")
            else:
                self.text.configure(state="normal")

    def get_value(self) -> str:
        if self._is_masked():
            return self._hidden_value
        return get_text(self.text)

    def set_value(self, value: str) -> None:
        self.revision += 1
        self._hidden_value = value
        if self._protected and self.show_toggle is not None and not self.show_toggle.get() and value:
            self.text.configure(state="normal")
            set_text(self.text, "•••••• Private key loaded (protected — check Show to view or edit) ••••••")
            self.text.configure(state="disabled")
        else:
            self.text.configure(state="normal")
            set_text(self.text, value)

    def set_state(self, state: str) -> None:
        if state == "normal" and self._is_masked():
            self.text.configure(state="disabled")
        else:
            self.text.configure(state=state)
        self.load_button.configure(state=state)
        if self.show_toggle is not None:
            self.show_toggle.configure(state=state)

    def _load(self) -> None:
        revision, previous = self.revision, self.get_value()

        def done(result: "Result") -> None:
            if result.status == "ok" and revision == self.revision and self.get_value() == previous:
                self.set_value(result.data)

        self.app.load_text(done, self.load_button, filetypes=PEM_FILES)
