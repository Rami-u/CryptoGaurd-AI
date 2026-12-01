"""Dedicated File Scan tab for scanning local UTF-8 text files up to 50 MB."""
from pathlib import Path
from tkinter import filedialog
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import TEXT_FILES, set_text
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp

_GOALS = {"Accidental change": "accidental", "Tampering": "tampering", "Prove author": "author"}
_ALGORITHMS = {
    "aes-256-gcm": "AES-256-GCM",
    "rsa-hybrid": "RSA-OAEP hybrid",
    "sha-256": "SHA-256",
    "hmac-sha256": "HMAC-SHA256",
    "rsa-pss": "RSA-PSS signature",
    "none": "Encryption optional",
}
_EMPTY_PREVIEW = "No file selected.\n\nChoose a UTF-8 text file (.txt, .csv, .json, .log, up to 50 MB) to preview and scan locally."
_EMPTY_FINDINGS = "Select a file and click Scan Selected File to inspect sensitive patterns and get a recommendation."


class FileScanTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.file_path: str | None = None
        self.file_text: str | None = None
        self.report = None
        self.recommendation = None

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        top_card = theme.create_card(self)
        top_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        top_card.grid_columnconfigure(1, weight=1)
        self.choose_btn = theme.primary_button(top_card, "Choose Text File…", self._choose_file, width=164)
        self.choose_btn.grid(row=0, column=0, padx=14, pady=12)
        self.file_info = ctk.CTkLabel(
            top_card, text="No file selected (UTF-8 text files up to 50 MB)", anchor="w",
            font=theme.font_body(), text_color=theme.TEXT_MUTED,
        )
        self.file_info.grid(row=0, column=1, sticky="ew", padx=(0, 14), pady=12)
        self.clear_btn = theme.secondary_button(top_card, "Clear", self._clear, width=82)
        self.clear_btn.grid(row=0, column=2, padx=(0, 14), pady=12)

        preview_card = theme.create_card(self)
        preview_card.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        preview_card.grid_columnconfigure(0, weight=1)
        preview_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            preview_card, text="File Preview (Read-Only)", font=theme.font_section(), text_color=theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 6))
        self.preview = ctk.CTkTextbox(
            preview_card, state="disabled", wrap="word", font=theme.font_mono(), **theme.textbox_kwargs(),
        )
        self.preview.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        set_text(self.preview, _EMPTY_PREVIEW)

        details = theme.create_card(self)
        details.grid(row=1, column=1, sticky="nsew")
        details.grid_columnconfigure(0, weight=1)
        details.grid_rowconfigure(5, weight=1)
        ctk.CTkLabel(details, text="Intent", anchor="w", font=theme.font_section(), text_color=theme.TEXT_PRIMARY).grid(
            row=0, sticky="ew", padx=14, pady=(12, 4),
        )
        self.intent = ctk.CTkOptionMenu(details, values=["Store", "Send", "Verify"], command=self._recommend)
        self.intent.grid(row=1, sticky="ew", padx=14, pady=4)
        self.goal = ctk.CTkOptionMenu(details, values=list(_GOALS), command=self._recommend)
        self.goal.grid(row=2, sticky="ew", padx=14, pady=4)
        self.goal.grid_remove()

        self.scan_btn = theme.primary_button(details, "Scan Selected File", self._scan)
        self.scan_btn.grid(row=3, sticky="ew", padx=14, pady=(8, 12))
        theme.set_button_enabled(self.scan_btn, False, primary=True)

        self.badge = ctk.CTkLabel(
            details, text="Awaiting file scan", corner_radius=8, anchor="w", padx=10, height=30,
            fg_color=theme.BG_CARD_ALT, text_color=theme.TEXT_MUTED, font=theme.font_small(),
        )
        self.badge.grid(row=4, sticky="ew", padx=14)
        self.findings = ctk.CTkTextbox(
            details, height=110, state="disabled", wrap="word", font=theme.font_body(), **theme.textbox_kwargs(),
        )
        self.findings.grid(row=5, sticky="nsew", padx=14, pady=8)
        set_text(self.findings, _EMPTY_FINDINGS)
        self.algorithm = ctk.CTkLabel(details, text="", anchor="w", font=theme.font_section(), text_color=theme.TEXT_PRIMARY)
        self.algorithm.grid(row=6, sticky="ew", padx=14)
        self.reason = ctk.CTkLabel(
            details, text="", anchor="w", justify="left", wraplength=320, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.reason.grid(row=7, sticky="ew", padx=14, pady=(2, 8))
        self.apply = theme.primary_button(details, "Apply Recommendation", self._apply)
        self.apply.grid(row=8, sticky="ew", padx=14, pady=(0, 14))
        theme.set_button_enabled(self.apply, False, primary=True)

    def _choose_file(self) -> None:
        path = filedialog.askopenfilename(parent=self.app, filetypes=TEXT_FILES)
        if not path:
            return

        def done(result: controller.Result) -> None:
            if result.status == "ok":
                self._reset_scan()
                self.file_path = path
                self.file_text = result.data
                size_bytes = Path(path).stat().st_size if Path(path).is_file() else len(result.data.encode("utf-8"))
                self.file_info.configure(
                    text=f"{Path(path).name}  ·  {size_bytes:,} bytes  ·  {len(result.data):,} chars  ·  UTF-8",
                )
                set_text(self.preview, result.data[:10_000])
                theme.set_button_enabled(self.scan_btn, True, primary=True)

        self.app.submit(lambda: controller.load_text(path), done, self.choose_btn)

    def _reset_scan(self) -> None:
        self.report = self.recommendation = None
        self.badge.configure(text="Awaiting file scan", fg_color=theme.BG_CARD_ALT, text_color=theme.TEXT_MUTED)
        set_text(self.findings, _EMPTY_FINDINGS)
        self.algorithm.configure(text="")
        self.reason.configure(text="")
        theme.set_button_enabled(self.apply, False, primary=True)

    def _scan(self) -> None:
        if not self.file_text:
            self.app.show_result(controller.Result("error", "Choose a non-empty text file first."))
            return
        text = self.file_text

        def done(result: controller.Result) -> None:
            self.app.show_result(result)
            if result.status == "ok":
                self.report = result.data
                bg, fg = theme.RISK_BADGE[self.report.level]
                self.badge.configure(text=f"{self.report.level.title()} risk", fg_color=bg, text_color=fg)
                lines = [f"{f.severity.title()} · {f.message}" for f in self.report.findings]
                set_text(self.findings, "\n".join(lines) or "\n".join(self.report.reasons))
                self._recommend()
                if self.recommendation is not None:
                    self.app.record_scan("File Scan", self.report.level, len(self.report.findings), self.recommendation.algorithm)

        self.app.submit(lambda: controller.analyze(text), done, self.scan_btn, display=False)

    def _recommend(self, _choice: str | None = None) -> None:
        intent = self.intent.get().lower()
        goal = None
        if intent == "verify":
            self.goal.grid()
            goal = _GOALS[self.goal.get()]
        else:
            self.goal.grid_remove()
        if self.report is None:
            return
        res = controller.recommend(self.report, intent, goal)
        if res.status != "ok":
            self.app.show_result(res)
            return
        self.recommendation = res.data
        algo = self.recommendation.algorithm
        self.algorithm.configure(text=_ALGORITHMS[algo])
        self.reason.configure(text="\n".join([self.recommendation.rationale, *self.recommendation.warnings]))
        theme.set_button_enabled(self.apply, algo != "none", primary=True)

    def _apply(self) -> None:
        if self.file_text is None or self.recommendation is None or self.report is None:
            return
        self.app.apply_to_tab(
            self.recommendation.tab, self.file_text, self.recommendation.algorithm,
            self.report.level, self.intent.get().lower(),
        )

    def _clear(self) -> None:
        self.file_path = self.file_text = None
        self.file_info.configure(text="No file selected (UTF-8 text files up to 50 MB)")
        set_text(self.preview, _EMPTY_PREVIEW)
        theme.set_button_enabled(self.scan_btn, False, primary=True)
        self._reset_scan()
        self.app.show_result(controller.Result("ok", "File scan cleared."))
