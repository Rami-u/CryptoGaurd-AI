"""Centralized cybersecurity design system for CryptoGuard AI.
Defines color tokens, typography helpers, and reusable widget builders.
"""
import customtkinter as ctk

# Surface & border tokens (light, dark)
BG_APP = ("#F3F6FA", "#0B111E")
BG_SIDEBAR = ("#E9EEF6", "#111A2B")
BG_CARD = ("#FFFFFF", "#152136")
BG_CARD_ALT = ("#F7F9FC", "#1A2842")
BG_INPUT = ("#FFFFFF", "#0E1729")
BORDER_SUBTLE = ("#CBD5E1", "#243552")

# Text tokens
TEXT_PRIMARY = ("#0F172A", "#F1F5F9")
TEXT_MUTED = ("#475569", "#94A3B8")
TEXT_DISABLED = ("#94A3B8", "#64748B")

# Brand & button tokens
ACCENT_PRIMARY = ("#0284C7", "#0EA5E9")
ACCENT_HOVER = ("#0369A1", "#38BDF8")
BTN_SECONDARY = ("#E2E8F0", "#1E293B")
BTN_SECONDARY_HOVER = ("#CBD5E1", "#334155")
BTN_DISABLED = ("#E2E8F0", "#1E293B")
SIDEBAR_ACTIVE = ("#DBEAFE", "#1E3A5F")
SIDEBAR_HOVER = ("#E2E8F0", "#19263D")

# Semantic status styles: (icon, background, foreground)
STATUS_STYLE = {
    "ok": ("✓", ("#D9F2E5", "#12382B"), ("#14532D", "#86EFAC")),
    "warning": ("!", ("#FEF3C7", "#423212"), ("#78350F", "#FDE68A")),
    "error": ("×", ("#FEE2E2", "#4C1D24"), ("#7F1D1D", "#FCA5A5")),
}

RISK_BADGE = {
    "low": (("#DCFCE7", "#143D2B"), ("#166534", "#86EFAC")),
    "medium": (("#FEF3C7", "#4A3614"), ("#854D0E", "#FDE68A")),
    "high": (("#FEE2E2", "#511F26"), ("#991B1B", "#FCA5A5")),
}


def font_title() -> ctk.CTkFont:
    return ctk.CTkFont(size=22, weight="bold")


def font_section() -> ctk.CTkFont:
    return ctk.CTkFont(size=15, weight="bold")


def font_body() -> ctk.CTkFont:
    return ctk.CTkFont(size=13)


def font_small() -> ctk.CTkFont:
    return ctk.CTkFont(size=12)


def font_mono() -> ctk.CTkFont:
    return ctk.CTkFont(family="Consolas", size=12)


def font_badge() -> ctk.CTkFont:
    return ctk.CTkFont(size=11, weight="bold")


def create_card(master: ctk.CTkBaseClass, **kwargs: object) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        master,
        fg_color=BG_CARD,
        border_width=1,
        border_color=BORDER_SUBTLE,
        corner_radius=10,
        **kwargs,
    )


def textbox_kwargs() -> dict[str, object]:
    return {
        "fg_color": BG_INPUT,
        "border_width": 1,
        "border_color": BORDER_SUBTLE,
        "text_color": TEXT_PRIMARY,
        "corner_radius": 8,
    }


def entry_kwargs() -> dict[str, object]:
    return {
        "fg_color": BG_INPUT,
        "border_width": 1,
        "border_color": BORDER_SUBTLE,
        "text_color": TEXT_PRIMARY,
        "corner_radius": 8,
        "height": 34,
    }


def primary_button(master: ctk.CTkBaseClass, text: str, command: object, **kwargs: object) -> ctk.CTkButton:
    kwargs.setdefault("height", 34)
    kwargs.setdefault("corner_radius", 8)
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        fg_color=ACCENT_PRIMARY,
        hover_color=ACCENT_HOVER,
        text_color="#FFFFFF",
        text_color_disabled=TEXT_DISABLED,
        **kwargs,
    )


def secondary_button(master: ctk.CTkBaseClass, text: str, command: object, **kwargs: object) -> ctk.CTkButton:
    kwargs.setdefault("height", 34)
    kwargs.setdefault("corner_radius", 8)
    return ctk.CTkButton(
        master,
        text=text,
        command=command,
        fg_color=BTN_SECONDARY,
        hover_color=BTN_SECONDARY_HOVER,
        text_color=TEXT_PRIMARY,
        text_color_disabled=TEXT_DISABLED,
        border_width=1,
        border_color=BORDER_SUBTLE,
        **kwargs,
    )


def set_button_enabled(button: ctk.CTkButton, enabled: bool, *, primary: bool = True) -> None:
    if enabled:
        button.configure(
            state="normal",
            fg_color=ACCENT_PRIMARY if primary else BTN_SECONDARY,
        )
    else:
        button.configure(
            state="disabled",
            fg_color=BTN_DISABLED,
        )
