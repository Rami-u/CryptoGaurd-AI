"""Build the RSA key and encryption form.
Use the controller for PEM handling, RSA operations and file I/O.
"""
from tkinter import StringVar
from typing import TYPE_CHECKING

import customtkinter as ctk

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
        fields.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            fields, text="RSA wraps the AES key. AES-GCM handles the full message or file.",
            anchor="w", justify="left", wraplength=400,
        ).grid(row=0, sticky="ew", pady=(0, 6))
        self.input = PayloadInput(fields, app, encrypted_text=True)
        self.input.grid(row=1, sticky="nsew")
        self.mode = ctk.CTkOptionMenu(fields, values=[_HYBRID, _DIRECT])
        self.mode.grid(row=2, sticky="ew", pady=(8, 4))

        self.public = PemInput(fields, app, "Public key")
        self.public.grid(row=3, sticky="ew", pady=3)
        self.private = PemInput(fields, app, "Private key")
        self.private.grid(row=4, sticky="ew", pady=3)
        ctk.CTkLabel(fields, text="Private-key passphrase (optional)", anchor="w").grid(row=5, sticky="ew")
        self.passphrase_entry = ctk.CTkEntry(fields, textvariable=self.passphrase, show="*")
        self.passphrase_entry.grid(row=6, sticky="ew")

        key_actions = ctk.CTkFrame(fields, fg_color="transparent")
        key_actions.grid(row=7, sticky="w", pady=(8, 3))
        self.generate = ctk.CTkButton(key_actions, text="Generate key pair", width=125, command=self._generate)
        self.generate.grid(row=0, column=0)
        ctk.CTkButton(
            key_actions, text="Export public", width=94, command=lambda: self._export(self.public),
        ).grid(row=0, column=1, padx=6)
        ctk.CTkButton(
            key_actions, text="Export private", width=94, command=lambda: self._export(self.private),
        ).grid(row=0, column=2)

        actions = ctk.CTkFrame(fields, fg_color="transparent")
        actions.grid(row=8, sticky="w", pady=(4, 0))
        self.encrypt = ctk.CTkButton(actions, text="Encrypt", width=100, command=lambda: self._process(False))
        self.encrypt.grid(row=0, column=0, padx=(0, 8))
        self.decrypt = ctk.CTkButton(actions, text="Decrypt", width=100, command=lambda: self._process(True))
        self.decrypt.grid(row=0, column=1)
        self.lesson = ctk.CTkButton(actions, text="Learn RSA math", width=126, command=self._learn)
        self.lesson.grid(row=0, column=2, padx=(8, 0))
        self.output = OutputPanel(self, app, self._load, self._clear)
        self.output.grid(row=0, column=1, sticky="nsew")

    def apply_text(self, text: str, algorithm: str, risk: str, intent: str) -> None:
        self.mode.set(_HYBRID)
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
