import os
from datetime import datetime
from PySide6.QtCore import Qt, Signal, QTimer, QThread
from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QComboBox, QStackedWidget, QFrame, QScrollArea,
    QGraphicsDropShadowEffect, QSizePolicy, QDialog, QPlainTextEdit
)
from storage.db import get_recent_entries, search_entries
from pipeline.translate import summarize_entries

SPOKEN_LANGUAGES = [
    ("English", "en"),
    ("Auto", "auto"),
    ("Tamil", "ta"),
    ("Telugu", "te"),
    ("Arabic", "ar"),
    ("Dutch", "nl"),
    ("Korean", "ko"),
    ("Kannada", "kn"),
    ("Hindi", "hi"),
    ("Japanese", "ja"),
    ("French", "fr"),
    ("Chinese", "zh-CN"),
]

TARGET_LANGUAGES = [
    ("Tamil", "ta"),
    ("Telugu", "te"),
    ("Arabic", "ar"),
    ("Dutch", "nl"),
    ("Korean", "ko"),
    ("Kannada", "kn"),
    ("English", "en"),
    ("Hindi", "hi"),
    ("Malayalam", "ml"),
    ("Japanese", "ja"),
    ("French", "fr"),
    ("Chinese", "zh-CN"),
]

THEMES = {
    "light": {
        "bg": "#EEF2F6",
        "header": "#FFFFFF",
        "card": "#FFFFFF",
        "card_border": "#CBD5E1",
        "border": "#CBD5E1",
        "text": "#09090B",
        "orig": "#334155",
        "dim": "#64748B",
        "btn_bg": "#FFFFFF",
        "btn_hover": "#F1F5F9",
        "btn_border": "#94A3B8",
        "input_bg": "#FFFFFF",
        "tab_bg": "#E2E8F0",
        "tab_active_bg": "#0F172A",
        "tab_active_fg": "#FFFFFF",
        "spotlight_bg": "#0F172A",
        "spotlight_border": "#2563EB",
        "spotlight_orig": "#CBD5E1",
        "spotlight_trans": "#FFFFFF",
        "you_accent": "#059669",
        "you_pill_bg": "#D1FAE5",
        "you_pill_fg": "#065F46",
        "rem_accent": "#2563EB",
        "rem_pill_bg": "#DBEAFE",
        "rem_pill_fg": "#1E40AF",
        "on_bg": "#DCFCE7",
        "on_fg": "#166534",
        "on_border": "#86EFAC",
        "off_bg": "#FEE2E2",
        "off_fg": "#991B1B",
        "off_border": "#FCA5A5",
        "pause_bg": "#FEF3C7",
        "pause_fg": "#92400E",
        "pause_border": "#FCD34D",
        "hud_bg": "rgba(255, 255, 255, 250)",
        "hud_border": "#2563EB",
        "scroll": "#94A3B8",
        "shadow": QColor(15, 23, 42, 24),
    },
    "dark": {
        "bg": "#090B10",
        "header": "#11141D",
        "card": "#151924",
        "card_border": "#3B465E",
        "border": "#252C3D",
        "text": "#FFFFFF",
        "orig": "#E2E8F0",
        "dim": "#CBD5E1",
        "btn_bg": "#1B2130",
        "btn_hover": "#262E42",
        "btn_border": "#52607D",
        "input_bg": "#151924",
        "tab_bg": "#1B2130",
        "tab_active_bg": "#3B82F6",
        "tab_active_fg": "#FFFFFF",
        "spotlight_bg": "#172033",
        "spotlight_border": "#38BDF8",
        "spotlight_orig": "#E2E8F0",
        "spotlight_trans": "#FFFFFF",
        "you_accent": "#10B981",
        "you_pill_bg": "#064E3B",
        "you_pill_fg": "#6EE7B7",
        "rem_accent": "#3B82F6",
        "rem_pill_bg": "#1E3A8A",
        "rem_pill_fg": "#93C5FD",
        "on_bg": "#064E3B",
        "on_fg": "#6EE7B7",
        "on_border": "#10B981",
        "off_bg": "#450A0A",
        "off_fg": "#FCA5A5",
        "off_border": "#EF4444",
        "pause_bg": "#451A03",
        "pause_fg": "#FCD34D",
        "pause_border": "#F59E0B",
        "hud_bg": "rgba(15, 20, 32, 248)",
        "hud_border": "#38BDF8",
        "scroll": "#475569",
        "shadow": QColor(0, 0, 0, 90),
    },
}


def load_tamil_family() -> str:
    font_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "fonts", "tamil.ttf"))
    if os.path.exists(font_path):
        fid = QFontDatabase.addApplicationFont(font_path)
        if fid != -1:
            fams = QFontDatabase.applicationFontFamilies(fid)
            if fams:
                fam = fams[0]
                QFont.insertSubstitutions("Sans Serif", [fam, "DejaVu Sans"])
                QFont.insertSubstitutions("Noto Sans", [fam, "DejaVu Sans"])
                return fam
    return "Noto Sans Tamil"


def make_shadow(color: QColor, blur: int = 16, dy: int = 3) -> QGraphicsDropShadowEffect:
    eff = QGraphicsDropShadowEffect()
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(color)
    return eff


def build_stylesheet(t: dict, fam: str) -> str:
    return f"""
    QWidget#MainRoot {{
        background-color: {t["bg"]};
        color: {t["text"]};
        font-family: "{fam}", "DejaVu Sans", sans-serif;
    }}
    QFrame#Header {{
        background-color: {t["header"]};
        border-bottom: 1px solid {t["border"]};
    }}
    QFrame#TabWrap {{
        background-color: {t["tab_bg"]};
        border-radius: 9px;
    }}
    QLabel {{
        color: {t["text"]};
        background: transparent;
        border: none;
    }}
    QPushButton {{
        background-color: {t["btn_bg"]};
        border: 1px solid {t["btn_border"]};
        border-radius: 8px;
        padding: 5px 11px;
        color: {t["text"]};
        font-size: 12px;
        font-weight: 700;
    }}
    QPushButton:hover {{
        background-color: {t["btn_hover"]};
    }}
    QPushButton[tab="true"] {{
        background-color: transparent;
        border: none;
        border-radius: 7px;
        padding: 5px 14px;
        color: {t["orig"]};
        font-size: 12px;
        font-weight: 700;
    }}
    QPushButton[tab="true"][active="true"] {{
        background-color: {t["tab_active_bg"]};
        color: {t["tab_active_fg"]};
    }}
    QPushButton[state="on"] {{
        background-color: {t["on_bg"]};
        border: 1px solid {t["on_border"]};
        color: {t["on_fg"]};
    }}
    QPushButton[state="off"] {{
        background-color: {t["off_bg"]};
        border: 1px solid {t["off_border"]};
        color: {t["off_fg"]};
    }}
    QPushButton[paused="true"] {{
        background-color: {t["pause_bg"]};
        border: 1px solid {t["pause_border"]};
        color: {t["pause_fg"]};
    }}
    QComboBox {{
        background-color: {t["input_bg"]};
        border: 1px solid {t["btn_border"]};
        border-radius: 8px;
        padding: 5px 8px;
        color: {t["text"]};
        font-size: 12px;
        font-weight: 700;
        min-width: 82px;
    }}
    QComboBox:hover {{
        border-color: #38BDF8;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 20px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {t["card"]};
        color: {t["text"]};
        selection-background-color: #2563EB;
        selection-color: #FFFFFF;
        border: 1px solid {t["btn_border"]};
        font-size: 12px;
        padding: 4px;
    }}
    QLineEdit {{
        background-color: {t["input_bg"]};
        border: 1px solid {t["btn_border"]};
        border-radius: 9px;
        padding: 8px 12px;
        color: {t["text"]};
        font-size: 13px;
        font-weight: 500;
    }}
    QLineEdit:focus {{
        border-color: #38BDF8;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 0;
    }}
    QScrollBar::handle:vertical {{
        background: {t["scroll"]};
        border-radius: 4px;
        min-height: 36px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    """


class CaptionCard(QFrame):
    def __init__(self, ts: str, spk: str, orig: str, trans: str, fam: str, theme: dict, font_pt: int):
        super().__init__()
        self.spk = spk
        self.fam = fam
        self.setObjectName("CaptionCard")

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 18)
        lay.setSpacing(8)

        hdr = QHBoxLayout()
        self.badge = QLabel(spk)
        self.ts_lbl = QLabel(ts)
        hdr.addWidget(self.badge)
        hdr.addStretch()
        hdr.addWidget(self.ts_lbl)

        self.orig_lbl = QLabel(orig)
        self.orig_lbl.setWordWrap(True)
        self.orig_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self.trans_lbl = QLabel(trans)
        self.trans_lbl.setWordWrap(True)
        self.trans_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)

        lay.addLayout(hdr)
        lay.addWidget(self.orig_lbl)
        lay.addWidget(self.trans_lbl)

        self.apply_style(theme, font_pt)

    def apply_style(self, t: dict, font_pt: int):
        accent = t["you_accent"] if self.spk == "You" else t["rem_accent"]
        pill_bg = t["you_pill_bg"] if self.spk == "You" else t["rem_pill_bg"]
        pill_fg = t["you_pill_fg"] if self.spk == "You" else t["rem_pill_fg"]

        self.setStyleSheet(
            f"QFrame#CaptionCard {{ background-color: {t['card']}; "
            f"border: 1px solid {t['card_border']}; border-left: 5px solid {accent}; "
            f"border-radius: 12px; }}"
        )
        self.setGraphicsEffect(make_shadow(t["shadow"], blur=14, dy=2))
        self.badge.setStyleSheet(
            f"background-color: {pill_bg}; color: {pill_fg}; border-radius: 6px; "
            f"padding: 3px 10px; font-size: 12px; font-weight: 800;"
        )
        self.ts_lbl.setStyleSheet(f"color: {t['dim']}; font-size: 12px; font-weight: 600;")
        self.orig_lbl.setFont(QFont(self.fam, max(11, font_pt - 4)))
        self.orig_lbl.setStyleSheet(f"color: {t['orig']};")
        self.trans_lbl.setFont(QFont(self.fam, font_pt, QFont.Bold))
        self.trans_lbl.setStyleSheet(f"color: {t['text']};")


class CaptionFeed(QScrollArea):
    def __init__(self, placeholder: str, fam: str, theme: dict, font_pt: int):
        super().__init__()
        self.fam = fam
        self.theme = theme
        self.font_pt = font_pt
        self.cards = []

        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.cards_layout = QVBoxLayout(self.container)
        self.cards_layout.setContentsMargins(4, 6, 10, 12)
        self.cards_layout.setSpacing(12)

        self.empty_lbl = QLabel(placeholder)
        self.empty_lbl.setAlignment(Qt.AlignCenter)
        self.empty_lbl.setStyleSheet(f"color: {theme['dim']}; font-size: 14px; font-weight: 600; padding: 60px;")
        self.cards_layout.addWidget(self.empty_lbl)
        self.cards_layout.addStretch()

        self.setWidget(self.container)

    def add_card(self, ts: str, spk: str, orig: str, trans: str, scroll: bool = True):
        if self.empty_lbl.isVisible():
            self.empty_lbl.hide()
        card = CaptionCard(ts, spk, orig, trans, self.fam, self.theme, self.font_pt)
        self.cards.append(card)
        self.cards_layout.insertWidget(self.cards_layout.count() - 1, card)
        if scroll:
            QTimer.singleShot(25, self._scroll_bottom)

    def _scroll_bottom(self):
        sb = self.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear_cards(self):
        for c in self.cards:
            c.setParent(None)
            c.deleteLater()
        self.cards.clear()
        self.empty_lbl.show()

    def apply_style(self, theme: dict, font_pt: int):
        self.theme = theme
        self.font_pt = font_pt
        self.empty_lbl.setStyleSheet(f"color: {theme['dim']}; font-size: 14px; font-weight: 600; padding: 60px;")
        for c in self.cards:
            c.apply_style(theme, font_pt)


class MiniSubtitleBar(QWidget):
    restore_requested = Signal()
    pause_requested = Signal()

    def __init__(self, fam: str, theme: dict, font_pt: int):
        super().__init__()
        self.fam = fam
        self.theme = theme
        self.font_pt = font_pt
        self.paused = True
        self.last_speaker = "Remote"

        self.setWindowTitle("VoxBridge Floating HUD")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(460, 170)
        self.resize(540, 210)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        self.card = QFrame()
        self.card.setObjectName("HudCard")
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(18, 12, 18, 14)
        lay.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)

        self.brand = QLabel("VoxBridge")
        self.live_pill = QLabel("● LIVE")
        self.spk_pill = QLabel("Listening")

        self.btn_pause = QPushButton("▶ Start")
        self.btn_pause.clicked.connect(self.pause_requested.emit)

        self.btn_exp = QPushButton("Expand")
        self.btn_exp.clicked.connect(self.restore_requested.emit)

        top.addWidget(self.brand)
        top.addWidget(self.live_pill)
        top.addWidget(self.spk_pill)
        top.addStretch()
        top.addWidget(self.btn_pause)
        top.addWidget(self.btn_exp)

        self.orig_lbl = QLabel("Paused — click Start Capture...")
        self.orig_lbl.setWordWrap(True)

        self.trans_lbl = QLabel("")
        self.trans_lbl.setWordWrap(True)

        lay.addLayout(top)
        lay.addWidget(self.orig_lbl)
        lay.addWidget(self.trans_lbl)
        root.addWidget(self.card)

        self.apply_style(theme, font_pt)

    def apply_style(self, t: dict, font_pt: int):
        self.theme = t
        self.font_pt = font_pt
        self.card.setStyleSheet(f"""
            QFrame#HudCard {{
                background-color: {t["hud_bg"]};
                border: 2px solid {t["hud_border"]};
                border-radius: 16px;
            }}
            QLabel {{
                border: none;
                background: transparent;
                font-family: "{self.fam}", "DejaVu Sans", sans-serif;
            }}
            QPushButton {{
                background-color: {t["btn_bg"]};
                border: 1px solid {t["btn_border"]};
                border-radius: 7px;
                padding: 4px 12px;
                color: {t["text"]};
                font-size: 12px;
                font-weight: 700;
            }}
            QPushButton:hover {{
                background-color: {t["btn_hover"]};
            }}
        """)
        self.card.setGraphicsEffect(make_shadow(t["shadow"], blur=22, dy=4))
        self.brand.setStyleSheet(f"color: {t['text']}; font-size: 14px; font-weight: 800;")
        self.orig_lbl.setFont(QFont(self.fam, max(11, font_pt - 4)))
        self.orig_lbl.setStyleSheet(f"color: {t['orig']};")
        self.trans_lbl.setFont(QFont(self.fam, font_pt, QFont.Bold))
        self.trans_lbl.setStyleSheet(f"color: {t['text']};")
        self.sync_pause_state(self.paused)
        self._style_speaker(self.last_speaker)

    def sync_pause_state(self, paused: bool):
        self.paused = paused
        t = self.theme
        self.btn_pause.setText("▶ Start" if paused else "⏹ Stop")
        bg = t["pause_bg"] if paused else t["on_bg"]
        fg = t["pause_fg"] if paused else t["on_fg"]
        self.live_pill.setText("● READY" if paused else "● LIVE")
        self.live_pill.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 7px; "
            f"padding: 2px 9px; font-size: 11px; font-weight: 800;"
        )

    def _style_speaker(self, speaker: str, suffix: str = ""):
        self.last_speaker = speaker
        t = self.theme
        bg = t["you_pill_bg"] if speaker == "You" else t["rem_pill_bg"]
        fg = t["you_pill_fg"] if speaker == "You" else t["rem_pill_fg"]
        self.spk_pill.setText(f"{speaker}{suffix}")
        self.spk_pill.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 7px; "
            f"padding: 2px 9px; font-size: 11px; font-weight: 800;"
        )

    def show_interim(self, speaker: str, text: str):
        self._style_speaker(speaker, " · Live")
        self.orig_lbl.setText(text)

    def show_final(self, speaker: str, original: str, translated: str):
        self._style_speaker(speaker)
        self.orig_lbl.setText(original)
        self.trans_lbl.setText(translated)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()



class SummaryWorker(QThread):
    finished = Signal(str)

    def __init__(self, rows, target_lang: str):
        super().__init__()
        self.rows = rows
        self.target_lang = target_lang

    def run(self):
        try:
            res = summarize_entries(self.rows, self.target_lang)
        except Exception as e:
            res = f"Summary failed: {e}"
        self.finished.emit(res)


class FloatingHUD(QWidget):
    toggle_pause = Signal(bool)
    toggle_mic_mute = Signal(bool)
    toggle_remote_mute = Signal(bool)
    source_language_changed = Signal(str)
    language_changed = Signal(str)

    def __init__(self):
        super().__init__()
        self.paused = True
        self.mic_muted = False
        self.remote_muted = False
        self.theme_name = "dark"
        self.font_pt = 16
        self.fam = load_tamil_family()

        app = QApplication.instance()
        if app:
            app.setFont(QFont(self.fam, 11))

        self.setObjectName("MainRoot")
        self.setWindowTitle("VoxBridge — Live Voice Translator")
        self.setMinimumSize(920, 620)
        self.resize(960, 680)

        t = THEMES[self.theme_name]
        self.mini_hud = MiniSubtitleBar(self.fam, t, self.font_pt)
        self.mini_hud.restore_requested.connect(self._restore_from_mini)
        self.mini_hud.pause_requested.connect(self._on_pause)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ================= CLEAN 2-ROW ALIGNED HEADER =================
        header = QFrame()
        header.setObjectName("Header")
        h_lay = QVBoxLayout(header)
        h_lay.setContentsMargins(16, 12, 16, 12)
        h_lay.setSpacing(10)

        # Row 1: Brand + Live Pill + Tabs + Zoom + Theme + Mini HUD
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        brand = QLabel("VoxBridge")
        brand.setStyleSheet("font-size: 19px; font-weight: 800;")

        self.status_badge = QLabel("● LIVE")

        tab_wrap = QFrame()
        tab_wrap.setObjectName("TabWrap")
        tw_lay = QHBoxLayout(tab_wrap)
        tw_lay.setContentsMargins(3, 3, 3, 3)
        tw_lay.setSpacing(3)

        self.btn_live_tab = QPushButton("Live Feed")
        self.btn_live_tab.setProperty("tab", True)
        self.btn_live_tab.setProperty("active", True)
        self.btn_live_tab.clicked.connect(lambda: self._switch_tab(0))

        self.btn_hist_tab = QPushButton("History")
        self.btn_hist_tab.setProperty("tab", True)
        self.btn_hist_tab.setProperty("active", False)
        self.btn_hist_tab.clicked.connect(lambda: self._switch_tab(1))

        tw_lay.addWidget(self.btn_live_tab)
        tw_lay.addWidget(self.btn_hist_tab)

        btn_zoom_out = QPushButton("A-")
        btn_zoom_out.setFixedWidth(36)
        btn_zoom_out.clicked.connect(lambda: self._change_font(-2))

        btn_zoom_in = QPushButton("A+")
        btn_zoom_in.setFixedWidth(36)
        btn_zoom_in.clicked.connect(lambda: self._change_font(2))

        self.btn_theme = QPushButton("☀ Light")
        self.btn_theme.clicked.connect(self._toggle_theme)

        btn_mini = QPushButton("Mini HUD ↗")
        btn_mini.clicked.connect(self._open_mini)

        row1.addWidget(brand)
        row1.addWidget(self.status_badge)
        row1.addSpacing(6)
        row1.addWidget(tab_wrap)
        row1.addStretch()
        row1.addWidget(btn_zoom_out)
        row1.addWidget(btn_zoom_in)
        row1.addWidget(self.btn_theme)
        row1.addWidget(btn_mini)

        # Row 2: Spoken -> Target + Mic + System + Pause + Clear + Export
        row2 = QHBoxLayout()
        row2.setSpacing(6)

        self.lbl_sp = QLabel("Spoken:")
        self.lbl_sp.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        self.spoken_combo = QComboBox()
        self.spoken_combo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        for name, code in SPOKEN_LANGUAGES:
            self.spoken_combo.addItem(name, code)
        self.spoken_combo.currentIndexChanged.connect(self._on_source_lang_change)

        self.lbl_arr = QLabel("→")
        self.lbl_arr.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.lbl_arr.setStyleSheet("font-size: 14px; font-weight: 800; padding: 0 2px;")

        self.lbl_tg = QLabel("Target:")
        self.lbl_tg.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        self.lang_combo = QComboBox()
        self.lang_combo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        for name, code in TARGET_LANGUAGES:
            self.lang_combo.addItem(name, code)
        self.lang_combo.currentIndexChanged.connect(self._on_target_lang_change)

        self.btn_mic = QPushButton("Mic: ON")
        self.btn_mic.setProperty("state", "on")
        self.btn_mic.clicked.connect(self._on_mic_toggle)

        self.btn_remote = QPushButton("Sys: ON")
        self.btn_remote.setProperty("state", "on")
        self.btn_remote.clicked.connect(self._on_remote_toggle)

        self.btn_pause = QPushButton("▶ Start")
        self.btn_pause.clicked.connect(self._on_pause)

        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(self._clear_feed)

        btn_export = QPushButton("Export")
        btn_export.clicked.connect(self._export_md)

        self.btn_summary = QPushButton("✨ Summary")
        self.btn_summary.clicked.connect(self._on_summarize)

        for w in (self.btn_mic, self.btn_remote, self.btn_pause, btn_clear, btn_export, self.btn_summary):
            w.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

        row2.addWidget(self.lbl_sp)
        row2.addWidget(self.spoken_combo)
        row2.addWidget(self.lbl_arr)
        row2.addWidget(self.lbl_tg)
        row2.addWidget(self.lang_combo)
        row2.addStretch()
        row2.addWidget(self.btn_mic)
        row2.addWidget(self.btn_remote)
        row2.addWidget(self.btn_pause)
        row2.addWidget(btn_clear)
        row2.addWidget(btn_export)
        row2.addWidget(self.btn_summary)

        h_lay.addLayout(row1)
        h_lay.addLayout(row2)

        # ================= MAIN WORKSPACE =================
        body = QWidget()
        b_lay = QVBoxLayout(body)
        b_lay.setContentsMargins(16, 14, 16, 14)
        b_lay.setSpacing(12)

        self.pages = QStackedWidget()

        # Page 0: Live Spotlight + Scrollable Feed
        live_page = QWidget()
        l_lay = QVBoxLayout(live_page)
        l_lay.setContentsMargins(0, 0, 0, 0)
        l_lay.setSpacing(12)

        self.spotlight = QFrame()
        self.spotlight.setObjectName("Spotlight")
        sp_lay = QVBoxLayout(self.spotlight)
        sp_lay.setContentsMargins(20, 14, 20, 16)
        sp_lay.setSpacing(6)

        sp_top = QHBoxLayout()
        self.sp_tag = QLabel("● LIVE NOW")
        self.sp_tag.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 800; letter-spacing: 0.8px;")
        self.sp_meta = QLabel("")
        self.sp_meta.setStyleSheet("color: #94A3B8; font-size: 12px; font-weight: 600;")
        sp_top.addWidget(self.sp_tag)
        sp_top.addStretch()
        sp_top.addWidget(self.sp_meta)

        self.sp_orig = QLabel("Click '▶ Start' to begin listening...")
        self.sp_orig.setWordWrap(True)

        self.sp_trans = QLabel("")
        self.sp_trans.setWordWrap(True)

        sp_lay.addLayout(sp_top)
        sp_lay.addWidget(self.sp_orig)
        sp_lay.addWidget(self.sp_trans)

        self.feed = CaptionFeed("Start speaking or play a video — translations will appear here.", self.fam, t, self.font_pt)

        l_lay.addWidget(self.spotlight)
        l_lay.addWidget(self.feed, 1)

        # Page 1: History Archive
        hist_page = QWidget()
        hi_lay = QVBoxLayout(hist_page)
        hi_lay.setContentsMargins(0, 0, 0, 0)
        hi_lay.setSpacing(10)

        h_top = QHBoxLayout()
        h_top.setSpacing(8)
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search past transcripts (press Enter)...")
        self.search_box.returnPressed.connect(self._load_history)

        btn_s = QPushButton("Search")
        btn_s.clicked.connect(self._load_history)

        btn_all = QPushButton("Show All")
        btn_all.clicked.connect(self._reset_history)

        h_top.addWidget(self.search_box, 1)
        h_top.addWidget(btn_s)
        h_top.addWidget(btn_all)

        self.hist_status = QLabel("")
        self.history_feed = CaptionFeed("No saved transcripts yet.", self.fam, t, self.font_pt)

        hi_lay.addLayout(h_top)
        hi_lay.addWidget(self.hist_status)
        hi_lay.addWidget(self.history_feed, 1)

        self.pages.addWidget(live_page)
        self.pages.addWidget(hist_page)

        b_lay.addWidget(self.pages, 1)
        root.addWidget(header)
        root.addWidget(body, 1)

        self._apply_theme()

    def _change_font(self, delta: int):
        self.font_pt = max(12, min(26, self.font_pt + delta))
        self._apply_theme()

    def _toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()

    def _apply_theme(self):
        t = THEMES[self.theme_name]
        self.setStyleSheet(build_stylesheet(t, self.fam))
        self.btn_theme.setText("☀ Light" if self.theme_name == "dark" else "☾ Dark")

        for lbl in (self.lbl_sp, self.lbl_tg):
            lbl.setStyleSheet(f"color: {t['orig']}; font-size: 12px; font-weight: 700;")

        self.spotlight.setStyleSheet(
            f"QFrame#Spotlight {{ background-color: {t['spotlight_bg']}; "
            f"border: 2px solid {t['spotlight_border']}; border-radius: 14px; }}"
        )
        self.spotlight.setGraphicsEffect(make_shadow(t["shadow"], blur=18, dy=3))
        self.sp_orig.setFont(QFont(self.fam, max(11, self.font_pt - 3)))
        self.sp_orig.setStyleSheet(f"color: {t['spotlight_orig']};")
        self.sp_trans.setFont(QFont(self.fam, self.font_pt + 2, QFont.Bold))
        self.sp_trans.setStyleSheet(f"color: {t['spotlight_trans']};")

        self.hist_status.setStyleSheet(f"color: {t['you_accent']}; font-size: 12px; font-weight: 700;")
        self._sync_status_badge()
        self.feed.apply_style(t, self.font_pt)
        self.history_feed.apply_style(t, self.font_pt)
        self.mini_hud.apply_style(t, self.font_pt)

    def _sync_status_badge(self):
        t = THEMES[self.theme_name]
        bg = t["pause_bg"] if self.paused else t["on_bg"]
        fg = t["pause_fg"] if self.paused else t["on_fg"]
        self.status_badge.setText("● READY" if self.paused else "● LIVE")
        self.status_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 8px; "
            f"padding: 4px 10px; font-size: 11px; font-weight: 800;"
        )

    def _clear_feed(self):
        self.feed.clear_cards()
        self.sp_orig.setText("Click '▶ Start' to begin listening...")
        self.sp_trans.setText("")

    def update_interim(self, speaker: str, text: str):
        self.sp_tag.setText(f"● LIVE · {speaker.upper()}")
        self.sp_orig.setText(text)
        if self.mini_hud.isVisible():
            self.mini_hud.show_interim(speaker, text)

    def append_caption(self, ts: str, spk: str, orig: str, trans: str):
        self.sp_tag.setText(f"● LATEST · {spk.upper()}")
        self.sp_meta.setText(ts)
        self.sp_orig.setText(orig)
        self.sp_trans.setText(trans)
        self.feed.add_card(ts, spk, orig, trans, scroll=True)
        if self.mini_hud.isVisible():
            self.mini_hud.show_final(spk, orig, trans)

    def _open_mini(self):
        self.hide()
        self.mini_hud.show()

    def _restore_from_mini(self):
        self.mini_hud.hide()
        self.showMaximized()

    def _on_source_lang_change(self, idx: int):
        self.source_language_changed.emit(self.spoken_combo.itemData(idx))

    def _on_target_lang_change(self, idx: int):
        self.language_changed.emit(self.lang_combo.itemData(idx))

    def _on_pause(self):
        self.paused = not self.paused
        self.btn_pause.setText("▶ Start" if self.paused else "⏹ Stop")
        self.btn_pause.setProperty("paused", self.paused)
        self.btn_pause.style().unpolish(self.btn_pause)
        self.btn_pause.style().polish(self.btn_pause)
        self._sync_status_badge()
        self.mini_hud.sync_pause_state(self.paused)
        self.toggle_pause.emit(self.paused)

    def _on_mic_toggle(self):
        self.mic_muted = not self.mic_muted
        self.btn_mic.setText("Mic: OFF" if self.mic_muted else "Mic: ON")
        self.btn_mic.setProperty("state", "off" if self.mic_muted else "on")
        self.btn_mic.style().unpolish(self.btn_mic)
        self.btn_mic.style().polish(self.btn_mic)
        self.toggle_mic_mute.emit(self.mic_muted)

    def _on_remote_toggle(self):
        self.remote_muted = not self.remote_muted
        self.btn_remote.setText("Sys: OFF" if self.remote_muted else "Sys: ON")
        self.btn_remote.setProperty("state", "off" if self.remote_muted else "on")
        self.btn_remote.style().unpolish(self.btn_remote)
        self.btn_remote.style().polish(self.btn_remote)
        self.toggle_remote_mute.emit(self.remote_muted)

    def _switch_tab(self, idx: int):
        self.pages.setCurrentIndex(idx)
        self.btn_live_tab.setProperty("active", idx == 0)
        self.btn_hist_tab.setProperty("active", idx == 1)
        for b in (self.btn_live_tab, self.btn_hist_tab):
            b.style().unpolish(b)
            b.style().polish(b)
        if idx == 1:
            self._load_history()

    def _reset_history(self):
        self.search_box.clear()
        self._load_history()

    def _load_history(self):
        q = self.search_box.text().strip()
        rows = search_entries(q) if q else get_recent_entries(80)
        self.history_feed.clear_cards()
        for ts, spk, orig, trans in reversed(rows):
            self.history_feed.add_card(ts, spk, orig, trans, scroll=False)

    def _export_md(self):
        rows = get_recent_entries(200)
        if not rows:
            self.hist_status.setText("No transcripts to export.")
            return
        fname = f"voxbridge-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
        with open(fname, "w", encoding="utf-8") as f:
            f.write("# VoxBridge Transcript Export\n\n")
            for ts, spk, orig, trans in reversed(rows):
                f.write(f"**{spk}** `{ts}`\n- {orig}\n- **{trans}**\n\n")
        self.hist_status.setText(f"✓ Saved {fname}")
        self.sp_meta.setText(f"Exported {fname}")

    def _on_summarize(self):
        rows = get_recent_entries(60)
        if not rows:
            self.sp_meta.setText("No transcripts to summarize yet.")
            return
        self.btn_summary.setEnabled(False)
        self.btn_summary.setText("Summarizing...")
        target_lang = self.lang_combo.currentData() or "en"
        self._sum_worker = SummaryWorker(rows, target_lang)
        self._sum_worker.finished.connect(self._show_summary_dialog)
        self._sum_worker.start()

    def _show_summary_dialog(self, summary_text: str):
        self.btn_summary.setEnabled(True)
        self.btn_summary.setText("✨ Summary")
        t = THEMES[self.theme_name]
        dlg = QDialog(self)
        dlg.setWindowTitle("VoxBridge — AI Summary")
        dlg.resize(560, 400)
        dlg.setStyleSheet(
            f"QDialog {{ background-color: {t['bg']}; color: {t['text']}; }}"
            f"QPlainTextEdit {{ background-color: {t['card']}; color: {t['text']}; "
            f"border: 1px solid {t['card_border']}; border-radius: 10px; padding: 12px; font-size: 14px; }}"
            f"QPushButton {{ background-color: {t['btn_bg']}; color: {t['text']}; "
            f"border: 1px solid {t['btn_border']}; border-radius: 8px; padding: 6px 14px; font-weight: 700; }}"
        )
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(10)
        box = QPlainTextEdit(summary_text)
        box.setReadOnly(True)
        box.setFont(QFont(self.fam, 13))
        btn_row = QHBoxLayout()
        btn_copy = QPushButton("Copy")
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(summary_text))
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(dlg.accept)
        btn_row.addStretch()
        btn_row.addWidget(btn_copy)
        btn_row.addWidget(btn_close)
        lay.addWidget(box, 1)
        lay.addLayout(btn_row)
        dlg.exec()

    def closeEvent(self, event):
        self.mini_hud.close()
        super().closeEvent(event)
