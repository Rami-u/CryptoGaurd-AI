"""Show sensitive spans, risk and a recommendation beside the text.
Every scan runs in the controller's worker and stale results are discarded.
"""
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import TextActions, get_text, set_text
from services import controller

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp

_HIGHLIGHTS = {"medium": "#F9DA98", "high": "#F8B9BA"}
_RISK_COLORS = {"low": ("#CAEEDD", "#245744"), "medium": ("#F9DA98", "#65501F"), "high": ("#F8B9BA", "#713139")}
_GOALS = {"Accidental change": "accidental", "Tampering": "tampering", "Prove author": "author"}
_ALGORITHMS = {
    "aes-256-gcm": "AES-256-GCM", "rsa-hybrid": "RSA-OAEP hybrid", "sha-256": "SHA-256",
    "hmac-sha256": "HMAC-SHA256", "rsa-pss": "RSA-PSS signature", "none": "Encryption optional",
}


class SmartScanTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.report = None
        self.recommendation = None
        self.scanned_text = None
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(self, text="Text to scan", font=theme.font_section(), text_color=theme.TEXT_PRIMARY).grid(
            row=0, sticky="w",
        )
        self.input = ctk.CTkTextbox(self, wrap="word", undo=False, font=theme.font_body(), **theme.textbox_kwargs())
        self.input.grid(row=1, column=0, sticky="nsew", padx=(0, 14), pady=6)
        self.input.bind("<<Modified>>", self._on_edit)
        for label, color in _HIGHLIGHTS.items():
            self.input.tag_config(label, background=color, foreground="#29222A")
        self.actions = TextActions(self, self._copy, self._save, self._load, self._clear)
        self.actions.grid(row=2, column=0, sticky="w", pady=(4, 0))

        details = theme.create_card(self, width=360)
        details.grid(row=0, column=1, rowspan=3, sticky="nsew")
        details.grid_columnconfigure(0, weight=1)
        details.grid_rowconfigure(6, weight=1)
        ctk.CTkLabel(details, text="Intent", anchor="w", font=theme.font_section(), text_color=theme.TEXT_PRIMARY).grid(
            row=0, sticky="ew", padx=14, pady=(12, 2),
        )
        self.intent = ctk.CTkOptionMenu(details, values=["Store", "Send", "Verify"], command=self._recommend)
        self.intent.grid(row=1, sticky="ew", padx=14, pady=4)
        self.goal = ctk.CTkOptionMenu(details, values=list(_GOALS), command=self._recommend)
        self.goal.grid(row=2, sticky="ew", padx=14, pady=4)
        self.goal.grid_remove()
        self.analyze = theme.primary_button(details, "Analyze", self._analyze)
        self.analyze.grid(row=3, sticky="ew", padx=14, pady=(6, 12))

        self.badge = ctk.CTkLabel(
            details, text="Awaiting scan", corner_radius=8, anchor="w", padx=10, height=30,
            fg_color=theme.BG_CARD_ALT, text_color=theme.TEXT_MUTED, font=theme.font_small(),
        )
        self.badge.grid(row=4, sticky="ew", padx=14)
        self.reasons = ctk.CTkLabel(
            details, text="", anchor="w", justify="left", wraplength=325, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.reasons.grid(row=5, sticky="ew", padx=14, pady=(6, 0))
        self.findings = ctk.CTkTextbox(
            details, height=110, state="disabled", wrap="word", font=theme.font_body(), **theme.textbox_kwargs(),
        )
        self.findings.grid(row=6, sticky="nsew", padx=14, pady=8)
        set_text(self.findings, "Paste text or load a .txt file, then click Analyze to detect sensitive data.")
        self.algorithm = ctk.CTkLabel(
            details, text="", anchor="w", font=theme.font_section(), text_color=theme.TEXT_PRIMARY,
        )
        self.algorithm.grid(row=7, sticky="ew", padx=14)
        self.reason = ctk.CTkLabel(
            details, text="", anchor="w", justify="left", wraplength=325, font=theme.font_small(), text_color=theme.TEXT_MUTED,
        )
        self.reason.grid(row=8, sticky="ew", padx=14, pady=(2, 6))
        self.apply = theme.primary_button(details, "Apply Recommendation", self._apply)
        self.apply.grid(row=9, sticky="ew", padx=14, pady=(4, 12))
        theme.set_button_enabled(self.apply, False, primary=True)
        self.alternative = theme.secondary_button(details, "Apply AES instead", lambda: self._apply(True))
        self.alternative.grid(row=10, sticky="ew", padx=14, pady=(0, 12))
        self.alternative.grid_remove()

    def _reset_report(self) -> None:
        self.report = self.recommendation = self.scanned_text = None
        for level in _HIGHLIGHTS:
            self.input.tag_remove(level, "1.0", "end")
        self.badge.configure(text="Awaiting scan", fg_color=theme.BG_CARD_ALT, text_color=theme.TEXT_MUTED)
        self.reasons.configure(text="")
        self.algorithm.configure(text="")
        self.reason.configure(text="")
        set_text(self.findings, "Paste text or load a .txt file, then click Analyze to detect sensitive data.")
        theme.set_button_enabled(self.apply, False, primary=True)
        self.alternative.grid_remove()

    def _on_edit(self, event: object) -> None:
        if self.input.edit_modified():
            self.input.edit_modified(False)
            if self.scanned_text is not None and self.scanned_text != get_text(self.input):
                self._reset_report()

    def _analyze(self) -> None:
        self._reset_report()
        text = get_text(self.input)

        def done(result: controller.Result) -> None:
            if text != get_text(self.input):
                self.app.show_result(controller.Result("warning", "Text changed. Analyze it again."))
                return
            self.app.show_result(result)
            if result.status == "ok":
                self.scanned_text = text
                self.report = result.data
                self._show_report()

        self.app.submit(lambda: controller.analyze(text), done, self.analyze, display=False)

    def _show_report(self) -> None:
        level = self.report.level
        bg, fg = theme.RISK_BADGE[level]
        self.badge.configure(text=f"{level.title()} risk", fg_color=bg, text_color=fg)
        self.reasons.configure(text="\n".join(self.report.reasons))
        lines = []
        for finding in self.report.findings:
            start = f"1.0 + {finding.start} any chars"
            end = f"1.0 + {finding.end} any chars"
            self.input.tag_add(finding.severity, start, end)
            lines.append(f"{finding.severity.title()}  ·  {finding.message}")
        self.input.tag_raise("high")
        set_text(self.findings, "\n".join(lines) or "No findings.")
        self._recommend()
        if self.recommendation is not None:
            self.app.record_scan("Smart Scan", level, len(self.report.findings), self.recommendation.algorithm)

    def _recommend(self, choice: str | None = None) -> None:
        intent = self.intent.get().lower()
        goal = None
        if intent == "verify":
            self.goal.grid()
            goal = _GOALS[self.goal.get()]
        else:
            self.goal.grid_remove()
        if self.report is None:
            return
        result = controller.recommend(self.report, intent, goal)
        if result.status != "ok":
            self.app.show_result(result)
            return
        self.recommendation = result.data
        algorithm = self.recommendation.algorithm
        self.algorithm.configure(text=_ALGORITHMS[algorithm])
        self.reason.configure(text="\n".join([self.recommendation.rationale, *self.recommendation.warnings]))
        theme.set_button_enabled(self.apply, algorithm != "none", primary=True)
        if algorithm == "rsa-hybrid":
            self.alternative.grid()
        else:
            self.alternative.grid_remove()

    def _apply(self, alternative: bool = False) -> None:
        text = get_text(self.input)
        if text != self.scanned_text or self.recommendation is None:
            self._reset_report()
            self.app.show_result(controller.Result("warning", "Analyze the current text before applying."))
            return
        name, algorithm = self.recommendation.tab, self.recommendation.algorithm
        if alternative:
            name, algorithm = "AES", "aes-256-gcm"
        self.app.apply_to_tab(name, text, algorithm, self.report.level, self.intent.get().lower())

    def _copy(self) -> None:
        self.app.copy_text(get_text(self.input))

    def _save(self) -> None:
        value = get_text(self.input)
        if value:
            self.app.save_output(value, ".txt", button=self.actions.buttons["Save"])

    def _load(self) -> None:
        def done(result: controller.Result) -> None:
            if result.status == "ok":
                self._reset_report()
                set_text(self.input, result.data)

        self.app.load_text(done, self.actions.buttons["Load"])

    def _clear(self) -> None:
        set_text(self.input, "")
        self._reset_report()
        self.app.show_result(controller.Result("ok", "Scan cleared."))
