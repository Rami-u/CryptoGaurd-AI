"""Main security dashboard with live model status, risk summary, recent activity, and quick actions."""
from typing import TYPE_CHECKING

import customtkinter as ctk

from gui import theme
from gui.widgets import set_text

if TYPE_CHECKING:
    from gui.app import CryptoGuardApp


class DashboardTab(ctk.CTkFrame):
    def __init__(self, master: ctk.CTkFrame, app: "CryptoGuardApp") -> None:
        super().__init__(master, fg_color="transparent")
        self.app = app
        self._scan_count = 0
        self._risk_counts = {"low": 0, "medium": 0, "high": 0}
        self._history: list[str] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Row 0: Overview metric cards
        cards = ctk.CTkFrame(self, fg_color="transparent")
        cards.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="cards")

        self.ai_value = self._metric_card(cards, 0, "AI Models", "Checking…")
        self.scans_value = self._metric_card(cards, 1, "Scans This Session", "0")
        self.risk_value = self._metric_card(cards, 2, "Latest Risk Level", "None")
        self._metric_card(cards, 3, "Crypto Profile", "AES-256 · RSA-2048")

        # Row 1: Quick actions
        actions_card = theme.create_card(self)
        actions_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        actions_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            actions_card, text="Quick Actions", font=theme.font_section(), text_color=theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))

        btn_grid = ctk.CTkFrame(actions_card, fg_color="transparent")
        btn_grid.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        btn_grid.grid_columnconfigure((0, 1, 2), weight=1, uniform="qa")
        quick = (
            ("⌕  Scan Text & PII", lambda: self.app.navigate("Smart Scan"), True),
            ("▤  Scan Local File", lambda: self.app.navigate("File Scan"), True),
            ("◈  Encrypt with AES-256", lambda: self.app.navigate("AES"), False),
            ("⚿  RSA Keys & Encrypt", lambda: self.app.navigate("RSA"), False),
            ("✓  Hash & HMAC", lambda: self.app.open_integrity("SHA-256"), False),
            ("✎  Digital Signatures", lambda: self.app.open_integrity("Signature"), False),
        )
        for idx, (label, cmd, is_primary) in enumerate(quick):
            r, c = divmod(idx, 3)
            builder = theme.primary_button if is_primary else theme.secondary_button
            builder(btn_grid, label, cmd).grid(
                row=r, column=c, sticky="ew", padx=(0 if c == 0 else 8, 0), pady=(0 if r == 0 else 8, 0),
            )

        # Row 2: Risk summary + Recent scan activity
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=2, column=0, sticky="nsew")
        bottom.grid_columnconfigure(0, weight=2)
        bottom.grid_columnconfigure(1, weight=3)
        bottom.grid_rowconfigure(0, weight=1)

        risk_card = theme.create_card(bottom)
        risk_card.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        risk_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            risk_card, text="Session Risk Summary", font=theme.font_section(), text_color=theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 10))

        self._risk_pills: dict[str, ctk.CTkLabel] = {}
        for idx, lvl in enumerate(("low", "medium", "high"), start=1):
            row = ctk.CTkFrame(risk_card, fg_color=theme.BG_CARD_ALT, corner_radius=8)
            row.grid(row=idx, column=0, sticky="ew", padx=16, pady=4)
            row.grid_columnconfigure(0, weight=1)
            bg, fg = theme.RISK_BADGE[lvl]
            ctk.CTkLabel(
                row, text=f"{lvl.title()} Risk", font=theme.font_small(),
                fg_color=bg, text_color=fg, corner_radius=6, padx=8, height=22,
            ).grid(row=0, column=0, sticky="w", padx=10, pady=7)
            count_lbl = ctk.CTkLabel(row, text="0", font=theme.font_section(), text_color=theme.TEXT_PRIMARY)
            count_lbl.grid(row=0, column=1, sticky="e", padx=12, pady=7)
            self._risk_pills[lvl] = count_lbl

        self.risk_summary = ctk.CTkLabel(
            risk_card,
            text="Run Smart Scan or File Scan to record real-time session activity.",
            anchor="nw", justify="left", font=theme.font_small(), text_color=theme.TEXT_MUTED, wraplength=300,
        )
        self.risk_summary.grid(row=4, column=0, sticky="nsew", padx=16, pady=(10, 14))

        activity_card = theme.create_card(bottom)
        activity_card.grid(row=0, column=1, sticky="nsew")
        activity_card.grid_columnconfigure(0, weight=1)
        activity_card.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            activity_card, text="Recent Scan Activity", font=theme.font_section(), text_color=theme.TEXT_PRIMARY, anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 8))
        self.activity_box = ctk.CTkTextbox(
            activity_card, state="disabled", wrap="word", font=theme.font_mono(), **theme.textbox_kwargs(),
        )
        self.activity_box.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 14))
        set_text(self.activity_box, "No scans recorded in this session yet.")

    def _metric_card(self, parent: ctk.CTkFrame, col: int, title: str, initial: str) -> ctk.CTkLabel:
        card = theme.create_card(parent)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 10, 0))
        ctk.CTkLabel(card, text=title, font=theme.font_small(), text_color=theme.TEXT_MUTED, anchor="w").pack(
            anchor="w", padx=14, pady=(12, 2),
        )
        value = ctk.CTkLabel(card, text=initial, font=theme.font_section(), text_color=theme.TEXT_PRIMARY, anchor="w")
        value.pack(anchor="w", padx=14, pady=(0, 12))
        return value

    def set_model_status(self, status: str, message: str) -> None:
        if status == "ok":
            self.ai_value.configure(text="Ready (Local)")
        else:
            self.ai_value.configure(text="Limited (Rules)")

    def record_scan(self, source: str, level: str, findings_count: int, algorithm: str) -> None:
        self._scan_count += 1
        if level in self._risk_counts:
            self._risk_counts[level] += 1
            self._risk_pills[level].configure(text=str(self._risk_counts[level]))
        self.scans_value.configure(text=str(self._scan_count))
        self.risk_value.configure(text=level.title())
        self.risk_summary.configure(
            text=f"Latest source: {source}\nLatest recommendation: {algorithm}",
        )
        entry = f"[{source:10s}] Risk: {level.upper():6s} | Findings: {findings_count:2d} | Rec: {algorithm}"
        self._history.insert(0, entry)
        self._history = self._history[:25]
        set_text(self.activity_box, "\n".join(self._history))
