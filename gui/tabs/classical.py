"""Present the educational Caesar and Vigenere tools.
The controller handles all validation, transforms and candidate ranking.
"""
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import OutputPanel, get_text, set_text
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp


class ClassicalTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.grid_columnconfigure((0, 1), weight=1, uniform="columns")
        self.grid_rowconfigure(0, weight=1)
        fields = ctk.CTkFrame(self, fg_color="transparent")
        fields.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        fields.grid_columnconfigure(0, weight=1)
        fields.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(
            fields, text="Educational only, not secure", anchor="w",
            font=theme.font_badge(), fg_color=theme.STATUS_STYLE["warning"][1],
            text_color=theme.STATUS_STYLE["warning"][2], corner_radius=6, padx=10, height=26,
        ).grid(row=0, sticky="w", pady=(0, 6))
        ctk.CTkLabel(fields, text="Text", anchor="w", font=theme.font_section()).grid(row=1, sticky="ew")
        self.input = ctk.CTkTextbox(
            fields, wrap="word", undo=False, font=theme.font_body(), **theme.textbox_kwargs(),
        )
        self.input.grid(row=2, sticky="nsew", pady=(4, 10))
        self.algorithm = ctk.CTkOptionMenu(fields, values=["Caesar", "Vigenere"], command=self._select)
        self.algorithm.grid(row=3, sticky="ew", pady=4)
        self.key = ctk.CTkEntry(fields, placeholder_text="Shift (1–25)", **theme.entry_kwargs())
        self.key.grid(row=4, sticky="ew", pady=4)

        actions = ctk.CTkFrame(fields, fg_color="transparent")
        actions.grid(row=5, sticky="w", pady=(8, 0))
        encrypt = theme.primary_button(actions, "Encrypt", lambda: self._run(encrypt), width=98)
        encrypt.grid(row=0, column=0)
        decrypt = theme.secondary_button(actions, "Decrypt", lambda: self._run(decrypt, decrypt=True), width=98)
        decrypt.grid(row=0, column=1, padx=8)
        self.break_button = theme.secondary_button(actions, "Break it", self._break, width=98)
        self.break_button.grid(row=0, column=2)
        self.output = OutputPanel(self, app, self._load, self._clear)
        self.output.grid(row=0, column=1, sticky="nsew")

    def _select(self, algorithm: str) -> None:
        self.key.delete(0, "end")
        self.key.configure(placeholder_text="Shift (1–25)" if algorithm == "Caesar" else "Key (letters A–Z)")
        if algorithm == "Caesar":
            self.break_button.grid()
        else:
            self.break_button.grid_remove()

    def _run(self, button: ctk.CTkButton, decrypt: bool = False) -> None:
        text, algorithm, key = get_text(self.input), self.algorithm.get(), self.key.get()
        self.output.set_output(None)
        revision = self.output.revision

        def done(result: controller.Result) -> None:
            if revision == self.output.revision and result.status == "ok":
                self.output.set_output(result.data)

        self.app.submit(lambda: controller.transform_classical(text, algorithm, key, decrypt), done, button)

    def _break(self) -> None:
        text = get_text(self.input)
        self.output.set_output(None)
        revision = self.output.revision

        def done(result: controller.Result) -> None:
            if revision == self.output.revision and result.status == "ok":
                rows = [f"Shift {shift:2d}  ·  {score:.4f}\n{candidate}" for shift, candidate, score in result.data]
                self.output.set_output("\n\n".join(rows))

        self.app.submit(lambda: controller.break_caesar(text), done, self.break_button)

    def _load(self) -> None:
        def done(result: controller.Result) -> None:
            if result.status == "ok":
                set_text(self.input, result.data)

        self.app.load_text(done, self.output.actions.buttons["Load"])

    def _clear(self) -> None:
        set_text(self.input, "")
        self.key.delete(0, "end")
        self.output.set_output(None)
        self.app.show_result(controller.Result("ok", "Classical inputs cleared."))
