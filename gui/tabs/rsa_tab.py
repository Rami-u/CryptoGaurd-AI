"""Build the RSA key and encryption form.
Use the controller for PEM handling, RSA operations and file I/O.
"""
from tkinter import StringVar
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import OutputPanel, PayloadInput, PemInput
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp

_HYBRID = "Hybrid"
_DIRECT = "Direct (190-byte demo)"
_NEXT_STEPS = "Send only the encrypted output. The recipient decrypts with their private key."


class RsaTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.passphrase = StringVar(master=self)
        self.grid_columnconfigure((0, 1), weight=1, uniform="columns")
        self.grid_rowconfigure(0, weight=1)

        fields = ctk.CTkFrame(self, fg_color="transparent")
        fields.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        fields.grid_columnconfigure(0, weight=1)
        fields.grid_rowconfigure(0, weight=1)

        # Encryption / Decryption section
        self.input = PayloadInput(fields, app, encrypted_text=True)
        self.input.grid(row=0, sticky="nsew")

        mode_row = ctk.CTkFrame(fields, fg_color="transparent")
        mode_row.grid(row=1, sticky="ew", pady=(8, 4))
        mode_row.grid_columnconfigure(1, weight=1)
        self.mode = ctk.CTkOptionMenu(mode_row, values=[_HYBRID, _DIRECT], command=self._mode_changed, width=170)
        self.mode.grid(row=0, column=0, sticky="w", padx=(0, 10))
        self.mode_note = ctk.CTkLabel(
            mode_row, text="RSA-OAEP wraps a random 256-bit AES-GCM key (up to 50 MB).",
            anchor="w", justify="left", wraplength=250, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.mode_note.grid(row=0, column=1, sticky="ew")

        actions = ctk.CTkFrame(fields, fg_color="transparent")
        actions.grid(row=2, sticky="w", pady=(4, 10))
        self.encrypt = theme.primary_button(actions, "Encrypt", lambda: self._process(False), width=102)
        self.encrypt.grid(row=0, column=0, padx=(0, 8))
        self.decrypt = theme.secondary_button(actions, "Decrypt", lambda: self._process(True), width=102)
        self.decrypt.grid(row=0, column=1)
        self.lesson = theme.secondary_button(actions, "Learn RSA math", self._learn, width=132)
        self.lesson.grid(row=0, column=2, padx=(8, 0))

        # Key Management section (visually separated card)
        key_card = theme.create_card(fields)
        key_card.grid(row=3, sticky="ew")
        key_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            key_card, text="RSA-2048 Key Management", anchor="w", font=theme.font_section(), text_color=theme.TEXT_PRIMARY,
        ).grid(row=0, sticky="w", padx=12, pady=(10, 4))

        self.public = PemInput(key_card, app, "Public key (safe to share — encrypt)")
        self.public.grid(row=1, sticky="ew", padx=12, pady=3)
        self.private = PemInput(
            key_card, app, "Private key (secret — protected)", protected=True,
        )
        self.private.grid(row=2, sticky="ew", padx=12, pady=3)
        ctk.CTkLabel(
            key_card, text="Private-key passphrase (optional)", anchor="w", font=theme.font_small(),
        ).grid(row=3, sticky="ew", padx=12, pady=(2, 0))
        self.passphrase_entry = ctk.CTkEntry(
            key_card, textvariable=self.passphrase, show="*", **theme.entry_kwargs(),
        )
        self.passphrase_entry.grid(row=4, sticky="ew", padx=12, pady=(2, 6))

        key_actions = ctk.CTkFrame(key_card, fg_color="transparent")
        key_actions.grid(row=5, sticky="w", padx=12, pady=(2, 12))
        self.generate = theme.primary_button(key_actions, "Generate key pair", self._generate, width=134)
        self.generate.grid(row=0, column=0)
        theme.secondary_button(
            key_actions, "Export public", lambda: self._export(self.public), width=104,
        ).grid(row=0, column=1, padx=8)
        theme.secondary_button(
            key_actions, "Export private", lambda: self._export(self.private), width=104,
        ).grid(row=0, column=2)

        self.output = OutputPanel(self, app, self._load, self._clear)
        self.output.grid(row=0, column=1, sticky="nsew")

    def _mode_changed(self, selection: str) -> None:
        if selection == _DIRECT:
            self.mode_note.configure(text="Direct RSA-OAEP without AES (max 190 bytes, educational demo).")
        else:
            self.mode_note.configure(text="RSA-OAEP wraps a random 256-bit AES-GCM key (up to 50 MB).")

    def apply_text(self, text: str, algorithm: str, risk: str, intent: str) -> None:
        self.mode.set(_HYBRID)
        self._mode_changed(_HYBRID)
        self.input.set_input(text)
        self.output.set_output(None)

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        for button in (self.generate, self.encrypt, self.decrypt, self.lesson):
            button.configure(state=state)
        self.public.set_state(state)
        self.private.set_state(state)
        self.passphrase_entry.configure(state=state)

    def _generate(self) -> None:
        passphrase = self.passphrase.get() or None
        self._set_busy(True)
        revision = self.output.revision

        def done(result: controller.Result) -> None:
            self._set_busy(False)
            if revision != self.output.revision:
                return
            self.app.show_result(result)
            if result.status == "ok":
                private, public = result.data
                self.private.set_value(private)
                self.public.set_value(public)

        self.app.submit(lambda: controller.generate_rsa(passphrase), done, display=False)

    def _export(self, key: PemInput) -> None:
        value = key.get_value()
        if not value.strip():
            self.app.show_result(controller.Result("error", "Enter a key first"))
            return
        self.app.save_output(value, ".pem")

    def _process(self, decrypt: bool) -> None:
        text, path = self.input.values()
        direct = self.mode.get() == _DIRECT
        key = self.private.get_value() if decrypt else self.public.get_value()
        passphrase = self.passphrase.get() or None
        self.output.set_output(None)
        revision = self.output.revision
        self._set_busy(True)

        def work() -> controller.Result:
            if decrypt:
                return controller.decrypt_rsa(text, key, passphrase, path, direct)
            return controller.encrypt_rsa(text, key, path, direct)

        def done(result: controller.Result) -> None:
            self._set_busy(False)
            if revision != self.output.revision:
                return
            self.app.show_result(result)
            if result.status == "ok":
                extension = ".txt" if path is None else (".bin" if decrypt else ".cgrsa")
                self.output.set_output(result.data, "" if decrypt else _NEXT_STEPS, extension, not decrypt)

        self.app.submit(work, done, display=False)

    def _load(self) -> None:
        self.input.load(self.output.actions.buttons["Load"])

    def _learn(self) -> None:
        result = controller.learn_rsa_math()
        self.app.show_result(result)
        if result.status == "ok":
            self.output.set_output("\n".join(result.data))

    def _clear(self) -> None:
        self.input.clear()
        self.public.set_value("")
        self.private.set_value("")
        self.passphrase.set("")
        self.output.set_output(None)
        self.app.show_result(controller.Result("ok", "RSA inputs cleared."))
