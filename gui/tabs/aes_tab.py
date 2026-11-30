"""Collect AES text or file inputs and manage the password controls.
Only the controller derives keys, scores passwords and performs encryption.
"""
from tkinter import StringVar
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import OutputPanel, PayloadInput
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp

# Wait after the last edit so the model does not score every keystroke.
_SCORE_DELAY_MS = 200
_STRENGTH_LEVELS = {"weak": (0.33, "#B66B06"), "medium": (0.67, "#967624"), "strong": (1.0, "#23825B")}
_NEXT_STEPS = {
    "store": "Save the file, clear the original text and remember your password. It cannot be recovered.",
    "send": "Share the password through a different channel than the encrypted text.",
}


class AesTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.intent = "store"
        self.risk = "low"
        self._timer = None
        self._edit = 0
        self._ready = self._weak = self._busy = False
        self.password = StringVar(master=self)
        self.confirm = StringVar(master=self)
        self.grid_columnconfigure((0, 1), weight=1, uniform="columns")
        self.grid_rowconfigure(0, weight=1)

        fields = ctk.CTkFrame(self, fg_color="transparent")
        fields.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        fields.grid_columnconfigure(0, weight=1)
        fields.grid_rowconfigure(0, weight=1)
        self.input = PayloadInput(fields, app, encrypted_text=True)
        self.input.grid(row=0, sticky="nsew")

        key_card = theme.create_card(fields)
        key_card.grid(row=1, sticky="ew", pady=(10, 8))
        key_card.grid_columnconfigure(0, weight=1)

        password_row = ctk.CTkFrame(key_card, fg_color="transparent")
        password_row.grid(row=0, sticky="ew", padx=12, pady=(10, 4))
        password_row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(password_row, text="Password", anchor="w", font=theme.font_small()).grid(
            row=0, column=0, sticky="ew",
        )
        self.password_entry = ctk.CTkEntry(
            password_row, textvariable=self.password, show="*", **theme.entry_kwargs(),
        )
        self.password_entry.grid(row=1, column=0, sticky="ew")
        self.show_password = ctk.CTkCheckBox(
            password_row, text="Show", width=60, font=theme.font_small(), command=self._toggle_password,
        )
        self.show_password.grid(row=1, column=1, padx=(10, 0), sticky="e")

        confirm_row = ctk.CTkFrame(key_card, fg_color="transparent")
        confirm_row.grid(row=1, sticky="ew", padx=12, pady=(2, 0))
        confirm_row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(confirm_row, text="Confirm password to encrypt", anchor="w", font=theme.font_small()).grid(
            row=0, sticky="ew",
        )
        self.confirm_entry = ctk.CTkEntry(
            confirm_row, textvariable=self.confirm, show="*", **theme.entry_kwargs(),
        )
        self.confirm_entry.grid(row=1, sticky="ew")
        self.confirm_note = ctk.CTkLabel(
            key_card, text="", anchor="w", height=18, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.confirm_note.grid(row=2, sticky="ew", padx=12)

        self.strength = ctk.CTkProgressBar(key_card, height=8, corner_radius=4)
        self.strength.grid(row=3, sticky="ew", padx=12, pady=(2, 4))
        self.strength.set(0)
        self.strength_label = ctk.CTkLabel(
            key_card, text="Password strength", anchor="w", font=theme.font_small(), text_color=theme.TEXT_PRIMARY,
        )
        self.strength_label.grid(row=4, sticky="ew", padx=12)
        self.strength_note = ctk.CTkLabel(
            key_card, text="", anchor="w", justify="left", wraplength=390, font=theme.font_small(),
        )
        self.strength_note.grid(row=5, sticky="ew", padx=12, pady=(0, 6))
        self.override = ctk.CTkCheckBox(
            key_card, text="Use this password anyway", font=theme.font_small(), command=self._sync_buttons,
        )
        self.override.grid(row=6, sticky="w", padx=12, pady=(0, 8))
        self.override.grid_remove()

        self.runtime_info = ctk.CTkLabel(
            fields,
            text="AES-256-GCM · PBKDF2-HMAC-SHA256 (600,000 rounds) · Intent: store · Risk: low",
            anchor="w", font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.runtime_info.grid(row=2, sticky="ew", pady=(0, 6))

        actions = ctk.CTkFrame(fields, fg_color="transparent")
        actions.grid(row=3, sticky="w")
        self.encrypt = theme.primary_button(actions, "Encrypt", lambda: self._process(False), width=110)
        self.encrypt.grid(row=0, column=0, padx=(0, 8))
        self.decrypt = theme.secondary_button(actions, "Decrypt", lambda: self._process(True), width=110)
        self.decrypt.grid(row=0, column=1)
        self.output = OutputPanel(self, app, self._load, self._clear)
        self.output.grid(row=0, column=1, sticky="nsew")

        self.password.trace_add("write", self._password_changed)
        self.confirm.trace_add("write", self._sync_buttons)
        self._sync_buttons()

    def apply_text(self, text: str, algorithm: str, risk: str, intent: str) -> None:
        self.intent, self.risk = intent, risk
        self.runtime_info.configure(
            text=f"AES-256-GCM · PBKDF2-HMAC-SHA256 (600,000 rounds) · Intent: {intent} · Risk: {risk}",
        )
        self.input.set_input(text)
        self.output.set_output(None)
        self._password_changed()

    def _toggle_password(self) -> None:
        mask = "" if self.show_password.get() else "*"
        self.password_entry.configure(show=mask)
        self.confirm_entry.configure(show=mask)

    def _password_changed(self, *args: str) -> None:
        if self._timer is not None:
            self.after_cancel(self._timer)
            self._timer = None
        self._edit += 1
        self._ready = self._weak = False
        self.override.deselect()
        self.override.grid_remove()
        self.strength.set(0)
        self.strength_note.configure(text="")
        if self.password.get():
            self.strength_label.configure(text="Checking password…")
            edit = self._edit
            self._timer = self.after(_SCORE_DELAY_MS, lambda: self._score(edit))
        else:
            self.strength_label.configure(text="Password strength")
        self._sync_buttons()

    def _score(self, edit: int) -> None:
        self._timer = None
        password, high_risk = self.password.get(), self.risk == "high"

        def done(result: controller.Result) -> None:
            if edit != self._edit:
                return
            self._ready = result.status != "error"
            if result.data is None:
                self.strength_label.configure(text="Assessment unavailable")
                self.strength_note.configure(text=result.message, text_color=("#875206", "#F5C875"))
            else:
                level = result.data.label
                self._weak = level == "weak"
                fill, color = _STRENGTH_LEVELS[level]
                self.strength.configure(progress_color=color)
                self.strength.set(fill)
                self.strength_label.configure(text=level.title())
                note = result.message if result.status == "warning" else " ".join(result.data.hints)
                note_color = ("#875206", "#F5C875") if result.status == "warning" else ("#34445B", "#CBD6E3")
                self.strength_note.configure(text=note, text_color=note_color)
                if self._weak:
                    self.override.grid()
            self._sync_buttons()

        self.app.submit(lambda: controller.assess_password(password, high_risk), done, display=False, progress=False)

    def _sync_buttons(self, *args: str) -> None:
        password, confirm = self.password.get(), self.confirm.get()
        confirmed = bool(password) and password == confirm
        allowed = self._ready and confirmed and (not self._weak or bool(self.override.get()))
        theme.set_button_enabled(self.encrypt, allowed and not self._busy, primary=True)
        theme.set_button_enabled(self.decrypt, not self._busy, primary=False)
        self.confirm_note.configure(text="Passwords must match." if confirm and not confirmed else "")

    def _process(self, decrypt: bool) -> None:
        text, path = self.input.values()
        password = self.password.get()
        operation = controller.decrypt_aes if decrypt else controller.encrypt_aes
        self._busy = True
        self.output.set_output(None)
        revision, intent = self.output.revision, self.intent
        self._sync_buttons()

        def done(result: controller.Result) -> None:
            self._busy = False
            self._sync_buttons()
            if revision != self.output.revision:
                return
            self.app.show_result(result)
            if result.status == "ok":
                extension = ".bin" if decrypt and path is not None else ".txt"
                if not decrypt and path is not None:
                    extension = ".cgaes"
                self.output.set_output(result.data, "" if decrypt else _NEXT_STEPS[intent], extension, not decrypt)

        self.app.submit(lambda: operation(text, password, path), done, display=False)

    def _load(self) -> None:
        self.input.load(self.output.actions.buttons["Load"])

    def _clear(self) -> None:
        self.input.clear()
        self.intent, self.risk = "store", "low"
        self.runtime_info.configure(
            text="AES-256-GCM · PBKDF2-HMAC-SHA256 (600,000 rounds) · Intent: store · Risk: low",
        )
        self.show_password.deselect()
        self._toggle_password()
        self.password.set("")
        self.confirm.set("")
        self.output.set_output(None)
        self.app.show_result(controller.Result("ok", "AES inputs cleared."))
