"""Present SHA-256, HMAC and signature operations in one form.
The controller computes digests and signatures and reports match or mismatch.
"""
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import OutputPanel, PayloadInput, PemInput, get_text, set_text
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp

_MODES = {"SHA-256": "sha-256", "HMAC": "hmac-sha256", "Signature": "rsa-pss"}
_NEXT_STEPS = "Share the hash or signature through a separate trusted channel."


class HashSignTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._busy = False
        self.grid_columnconfigure((0, 1), weight=1, uniform="columns")
        self.grid_rowconfigure(0, weight=1)
        fields = ctk.CTkFrame(self, fg_color="transparent")
        fields.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        fields.grid_columnconfigure(0, weight=1)
        fields.grid_rowconfigure(2, weight=1)
        self.mode = ctk.CTkOptionMenu(fields, values=list(_MODES), command=self._select)
        self.mode.grid(row=0, sticky="ew")
        self.help = ctk.CTkLabel(
            fields, text="", anchor="w", justify="left", wraplength=400, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.help.grid(row=1, sticky="ew", pady=4)
        self.input = PayloadInput(fields, app)
        self.input.grid(row=2, sticky="nsew")
        self.secret = ctk.CTkEntry(fields, placeholder_text="Shared HMAC secret", show="*", **theme.entry_kwargs())
        self.secret.grid(row=3, sticky="ew", pady=(8, 0))
        self.key = PemInput(fields, app, "PEM key (private to sign, public to verify)")
        self.key.grid(row=4, sticky="ew", pady=(8, 0))
        self.passphrase = ctk.CTkEntry(
            fields, placeholder_text="Private-key passphrase (optional)", show="*", **theme.entry_kwargs(),
        )
        self.passphrase.grid(row=5, sticky="ew", pady=(6, 0))
        self.expected_label = ctk.CTkLabel(fields, text="", anchor="w", font=theme.font_small())
        self.expected_label.grid(row=6, sticky="ew", pady=(6, 0))
        self.expected = ctk.CTkTextbox(
            fields, height=58, wrap="word", undo=False, font=theme.font_mono(), **theme.textbox_kwargs(),
        )
        self.expected.grid(row=7, sticky="ew")

        actions = ctk.CTkFrame(fields, fg_color="transparent")
        actions.grid(row=8, sticky="w", pady=(10, 0))
        self.compute = theme.primary_button(actions, "Compute", lambda: self._process(False), width=110)
        self.compute.grid(row=0, column=0, padx=(0, 8))
        self.verify = theme.secondary_button(actions, "Verify", lambda: self._process(True), width=110)
        self.verify.grid(row=0, column=1)
        self.output = OutputPanel(self, app, self._load, self._clear)
        self.output.grid(row=0, column=1, sticky="nsew")
        self._select("SHA-256")

    def select_mode(self, label: str) -> None:
        if label in _MODES:
            self.mode.set(label)
            self._select(label)

    def apply_text(self, text: str, algorithm: str, risk: str, intent: str) -> None:
        for label, code in _MODES.items():
            if code == algorithm:
                self.mode.set(label)
                self._select(label)
                break
        self.input.set_input(text)
        set_text(self.expected, "")
        self.output.set_output(None)

    def _select(self, selection: str) -> None:
        signature = selection == "Signature"
        if signature:
            self.key.grid()
            self.passphrase.grid()
        else:
            self.key.grid_remove()
            self.passphrase.grid_remove()
        if selection == "HMAC":
            self.secret.grid()
        else:
            self.secret.grid_remove()
        self.compute.configure(text="Sign" if signature else "Compute")
        self.expected_label.configure(text="Expected Base64 signature" if signature else "Expected hex digest")
        self.help.configure(text={
            "SHA-256": "A plain hash detects accidental changes when you have a trusted expected hash.",
            "HMAC": "Both sides need the same secret to compute or verify the tag.",
            "Signature": "Sign with the private key and verify with the public key.",
        }[selection])
        self.output.set_output(None)

    def _process(self, verify: bool) -> None:
        if self._busy:
            return
        mode = _MODES[self.mode.get()]
        key = self.secret.get() if mode == "hmac-sha256" else self.key.get_value()
        text, path = self.input.values()
        expected = get_text(self.expected)
        passphrase = self.passphrase.get() or None
        self.output.set_output(None)
        revision = self.output.revision
        self._busy = True
        for button in (self.compute, self.verify):
            button.configure(state="disabled")

        def work() -> controller.Result:
            if verify:
                return controller.verify_integrity(mode, text, expected, key, path)
            return controller.compute_integrity(mode, text, key, path, passphrase)

        def done(result: controller.Result) -> None:
            self._busy = False
            for button in (self.compute, self.verify):
                button.configure(state="normal")
            if revision != self.output.revision:
                return
            self.app.show_result(result)
            if verify and isinstance(result.data, bool):
                self.output.set_output("Match" if result.data else "Mismatch")
            elif not verify and result.status == "ok":
                steps = "Share the HMAC tag through a separate trusted channel." if mode == "hmac-sha256" else _NEXT_STEPS
                self.output.set_output(result.data, steps)

        self.app.submit(work, done, display=False)

    def _load(self) -> None:
        self.input.load(self.output.actions.buttons["Load"])

    def _clear(self) -> None:
        self.input.clear()
        self.key.set_value("")
        self.secret.delete(0, "end")
        self.passphrase.delete(0, "end")
        set_text(self.expected, "")
        self.output.set_output(None)
        self.app.show_result(controller.Result("ok", "Integrity inputs cleared."))
