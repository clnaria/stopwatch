"""clna-stopwatch - several stopwatches side by side, for Windows, macOS and Linux.

A running stopwatch is stored as the wall-clock time it was started at, so it keeps counting while the app is closed.
"""

import json
import os
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field

from PySide6.QtCore import QByteArray, QEvent, QLibraryInfo, QLocale, QSize, QStandardPaths, Qt, QTimer, QTranslator, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QIcon, QKeySequence, QPainter, QPalette, QPixmap, QShortcut
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QScrollArea, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

__version__ = "0.1.0"

APP_NAME = "clna-stopwatch"
CARD_MIN_WIDTH = 330
CARD_GAP = 12
COMPACT_BELOW = 720  # px window width; narrower windows show the toolbar without labels
TICK_MS = 31
VISIBLE_LAPS = 7
NAME_MAX_LENGTH = 40

GERMAN = {
    "Stopwatch": "Stoppuhr",
    "New": "Neu",
    "New stopwatch (N)": "Neue Stoppuhr (N)",
    "Start all": "Alle starten",
    "Pause all": "Alle anhalten",
    "Always on top": "Immer im Vordergrund",
    "Remove": "Entfernen",
    "Start (Space)": "Starten (Leertaste)",
    "Pause (Space)": "Anhalten (Leertaste)",
    "Lap (L)": "Runde (L)",
    "Reset (R)": "Zurücksetzen (R)",
    "hr": "Std.",
    "min": "Min.",
    "sec": "Sek.",
    "Lap": "Runde",
    "Time": "Zeit",
    "Total": "Gesamt",
    "Fastest": "Schnellste",
    "Slowest": "Langsamste",
    "No stopwatches.": "Keine Stoppuhren.",
    "Add stopwatch": "Stoppuhr hinzufügen",
    'Remove "{name}"?': "„{name}“ entfernen?",
}
translations = {}


def tr(text):
    return translations.get(text, text)


def now_ms():
    return int(time.time() * 1000)


def resource(name):
    return os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), name)


def time_parts(ms):
    cs = ms // 10
    return [f"{n:02d}" for n in (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)]


def format_time(ms):
    h, m, s, c = time_parts(ms)
    return f"{h}:{m}:{s}{QLocale().decimalPoint()}{c}"


# ---------------------------------------------------------------- data

@dataclass
class Watch:
    name: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    elapsed: int = 0  # ms collected while paused
    started_at: int | None = None  # epoch ms while running
    laps: list = field(default_factory=list)  # total ms at each lap

    @property
    def running(self):
        return self.started_at is not None

    def total(self, now=None):
        return self.elapsed + ((now or now_ms()) - self.started_at if self.running else 0)

    def start(self, now=None):
        if not self.running:
            self.started_at = now or now_ms()

    def pause(self, now=None):
        if self.running:
            self.elapsed = self.total(now)
            self.started_at = None

    def lap(self):
        if self.running:
            self.laps.append(self.total())

    def reset(self):
        self.elapsed, self.started_at, self.laps = 0, None, []


class Store:
    """The stopwatches and settings, kept in a JSON file in the user's app data folder."""

    def __init__(self):
        folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
        self.path = os.path.join(folder, "state.json")
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            self.watches = [Watch(**w) for w in data["watches"]]
            self.counter = int(data.get("counter", len(self.watches)))
            self.pinned = bool(data.get("pinned", False))
        except (OSError, ValueError, KeyError, TypeError):
            self.watches, self.counter, self.pinned = [], 0, False
            self.new_watch()

    def new_watch(self):
        self.counter += 1
        watch = Watch(f"{tr('Stopwatch')} {self.counter}")
        self.watches.append(watch)
        return watch

    def remove(self, watch):
        self.watches.remove(watch)
        if not self.watches:
            self.counter = 0

    def save(self):
        data = dict(watches=[asdict(w) for w in self.watches], counter=self.counter, pinned=self.pinned)
        temp = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(temp, "w", encoding="utf-8") as f:
                json.dump(data, f)
            os.replace(temp, self.path)
        except OSError:
            pass  # the stopwatches keep working, they are just not remembered


# ---------------------------------------------------------------- look

ICONS = {
    "add": '<path d="M12 5v14M5 12h14"/>',
    "play": '<path d="M8 5l11 7-11 7z" fill="currentColor"/>',
    "pause": '<path d="M8 5v14M16 5v14"/>',
    "pin": '<path d="M9 4h6l-1 6 4 4H6l4-4zM12 14v6"/>',
    "remove": '<path d="M6 6l12 12M18 6L6 18"/>',
    "lap": '<path d="M6 21V4M6 4h11l-2.5 4 2.5 4H6"/>',
    "reset": '<path d="M4 12a8 8 0 1 0 2.4-5.7M4 4v4h4"/>',
}
ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{}</svg>'
)
ICON_SCALE = 3  # rendered larger than shown, so icons stay sharp on high-resolution screens


def make_icon(name, color, size=18):
    svg = ICON_SVG.format(ICONS[name]).replace("currentColor", color)
    pixmap = QPixmap(size * ICON_SCALE, size * ICON_SCALE)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(ICON_SCALE)
    return QIcon(pixmap)


@dataclass
class Theme:
    """Colors derived from the system palette, so the app follows light and dark desktop themes."""

    text: str
    text2: str
    text3: str
    card: str
    border: str
    selected: str
    control: str
    control_hover: str
    field: str
    accent: str
    accent_hover: str
    accent_text: str
    best: str
    worst: str

    @classmethod
    def current(cls):
        palette = QGuiApplication.palette()
        window = palette.color(QPalette.ColorRole.Window)
        text = palette.color(QPalette.ColorRole.WindowText)
        accent = palette.color(QPalette.ColorRole.Highlight)
        dark = window.lightness() < 128

        def mix(share):
            channels = [round(a + (b - a) * share) for a, b in zip(window.getRgb()[:3], text.getRgb()[:3])]
            return QColor(*channels).name()

        return cls(
            text=text.name(), text2=mix(0.75), text3=mix(0.5),
            card=mix(0.05), border=mix(0.16), selected=mix(0.45), control=mix(0.12), control_hover=mix(0.2),
            field=palette.color(QPalette.ColorRole.Base).name(),
            accent=accent.name(), accent_hover=accent.lighter(112).name(),
            accent_text=palette.color(QPalette.ColorRole.HighlightedText).name(),
            best="#6ccb5f" if dark else "#1a7f37", worst="#ff99a4" if dark else "#c62828",
        )


CARD_STYLE = """
#card {{ background: {t.card}; border: 1px solid {border}; border-radius: 8px; }}
#name {{ background: transparent; border: 1px solid transparent; border-radius: 4px; padding: 3px 5px;
         color: {t.text2}; font-weight: 600; }}
#name:hover {{ border-color: {t.border}; }}
#name:focus {{ border-color: {t.accent}; background: {t.field}; color: {t.text}; }}
#remove {{ background: transparent; border: none; border-radius: 4px; }}
#remove:hover {{ background: {t.control}; }}
#digit {{ color: {digits}; }}
#dim {{ color: {dim}; }}
#unit {{ color: {t.text3}; }}
#control {{ background: {t.control}; border: 1px solid {t.border}; border-radius: 22px; }}
#control:hover:enabled {{ background: {t.control_hover}; }}
#toggle {{ background: {t.accent}; border: none; border-radius: 22px; }}
#toggle:hover {{ background: {t.accent_hover}; }}
#laps {{ background: transparent; border: none; border-top: 1px solid {t.border}; color: {t.text2}; }}
#laps QHeaderView {{ background: transparent; }}
#laps QHeaderView::section {{ background: transparent; border: none; padding: 6px 7px; color: {t.text3}; }}
#laps::item {{ padding: 5px 4px; }}
"""


def tabular(font):
    """Digits of equal width, so a running time does not jitter."""
    font.setFeature(QFont.Tag("tnum"), 1)
    return font


# ---------------------------------------------------------------- one stopwatch

class Card(QFrame):
    changed = Signal()  # the watch was modified and should be saved
    pressed = Signal()
    remove_requested = Signal()

    def __init__(self, watch, theme):
        super().__init__()
        self.watch = watch
        self.theme = theme
        self.is_selected = False
        self.shown_laps = -1
        self.setObjectName("card")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(0)
        layout.addLayout(self._build_head())
        layout.addSpacing(14)
        layout.addLayout(self._build_digits())
        layout.addSpacing(18)
        layout.addLayout(self._build_controls())
        self.laps_gap = QWidget()
        self.laps_gap.setFixedHeight(18)
        layout.addWidget(self.laps_gap)
        layout.addWidget(self._build_laps())

        for child in self.findChildren(QWidget):
            child.installEventFilter(self)
        self.apply_theme(theme)

    def _build_head(self):
        self.name = QLineEdit(self.watch.name)
        self.name.setObjectName("name")
        self.name.setMaxLength(NAME_MAX_LENGTH)
        self.name.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.name.textEdited.connect(self._rename)
        self.name.returnPressed.connect(self.name.clearFocus)
        self.name.editingFinished.connect(self._name_done)

        self.remove_button = QToolButton()
        self.remove_button.setObjectName("remove")
        self.remove_button.setToolTip(tr("Remove"))
        self.remove_button.setFixedSize(28, 28)
        self.remove_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.remove_button.clicked.connect(self.remove_requested)

        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(self.name, 1)
        head.addWidget(self.remove_button)
        return head

    def _build_digits(self):
        font = tabular(QFont(self.font()))
        font.setPixelSize(52)
        font.setWeight(QFont.Weight.DemiBold)
        metrics = QFontMetrics(font)
        pair_width = max(metrics.horizontalAdvance(d * 2) for d in "0123456789")

        def label(text, name):
            widget = QLabel(text)
            widget.setObjectName(name)
            widget.setFont(font)
            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return widget

        grid = QGridLayout()
        grid.setHorizontalSpacing(1)
        grid.setVerticalSpacing(2)
        self.numbers = []
        separators = [":", ":", QLocale().decimalPoint()]
        for index, unit in enumerate([tr("hr"), tr("min"), tr("sec"), ""]):
            fraction = index == 3
            number = label("00", "dim" if fraction else "digit")
            number.setMinimumWidth(pair_width)
            self.numbers.append(number)
            grid.addWidget(number, 0, index * 2)
            unit_label = QLabel(unit)
            unit_label.setObjectName("unit")
            unit_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid.addWidget(unit_label, 1, index * 2)
            if not fraction:
                grid.addWidget(label(separators[index], "dim" if index == 2 else "digit"), 0, index * 2 + 1)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addLayout(grid)
        row.addStretch(1)
        return row

    def _build_controls(self):
        def button(name, tooltip, action):
            widget = QPushButton()
            widget.setObjectName(name)
            widget.setToolTip(tooltip)
            widget.setFixedSize(44, 44)
            widget.setIconSize(QSize(18, 18))
            widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            widget.clicked.connect(action)
            return widget

        self.toggle_button = button("toggle", "", self.toggle)
        self.lap_button = button("control", tr("Lap (L)"), self.lap)
        self.reset_button = button("control", tr("Reset (R)"), self.reset)

        row = QHBoxLayout()
        row.setSpacing(14)
        row.addStretch(1)
        for widget in (self.toggle_button, self.lap_button, self.reset_button):
            row.addWidget(widget)
        row.addStretch(1)
        return row

    def _build_laps(self):
        self.laps = QTreeWidget()
        self.laps.setObjectName("laps")
        self.laps.setFont(tabular(QFont(self.font())))
        self.laps.setHeaderLabels([tr("Lap"), tr("Time"), tr("Total")])
        self.laps.setRootIsDecorated(False)
        self.laps.setIndentation(0)
        self.laps.setUniformRowHeights(True)
        self.laps.setSelectionMode(QTreeWidget.SelectionMode.NoSelection)
        self.laps.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.laps.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        header = self.laps.header()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setStretchLastSection(False)
        header.setSectionsClickable(False)
        for column in (1, 2):
            self.laps.headerItem().setTextAlignment(column, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return self.laps

    # ---------------------------------------------------------------- actions

    def toggle(self):
        if self.watch.running:
            self.watch.pause()
        else:
            self.watch.start()
        self._commit()

    def lap(self):
        if self.watch.running:
            self.watch.lap()
            self._commit()

    def reset(self):
        self.watch.reset()
        self._commit()

    def _commit(self):
        self.changed.emit()
        self.refresh()

    def _rename(self, text):
        self.watch.name = text
        self.changed.emit()

    def _name_done(self):
        if not self.name.text().strip():
            self.name.setText(tr("Stopwatch"))
            self._rename(self.name.text())

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.MouseButtonPress:
            self.pressed.emit()
        elif watched is self.name and event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.name.clearFocus()
            return True
        return False

    def mousePressEvent(self, event):
        self.pressed.emit()
        super().mousePressEvent(event)

    # ---------------------------------------------------------------- display

    def apply_theme(self, theme):
        self.theme = theme
        self.remove_button.setIcon(make_icon("remove", theme.text3, 16))
        self.lap_button.setIcon(make_icon("lap", theme.text))
        self.reset_button.setIcon(make_icon("reset", theme.text))
        self.toggle_icons = {
            False: make_icon("play", theme.accent_text),
            True: make_icon("pause", theme.accent_text),
        }
        self.shown_laps = -1
        self.refresh()

    def set_selected(self, selected):
        if selected != self.is_selected:
            self.is_selected = selected
            self._restyle()

    def _restyle(self):
        theme, running = self.theme, self.watch.running
        self.setStyleSheet(CARD_STYLE.format(
            t=theme,
            border=theme.selected if self.is_selected else theme.border,
            digits=theme.text if running else theme.text2,
            dim=theme.text2 if running else theme.text3,
        ))

    def refresh(self):
        """Update everything except the ticking digits."""
        watch, running = self.watch, self.watch.running
        self._restyle()
        self.toggle_button.setIcon(self.toggle_icons[running])
        self.toggle_button.setToolTip(tr("Pause (Space)") if running else tr("Start (Space)"))
        self.lap_button.setEnabled(running)
        self.reset_button.setEnabled(running or watch.total() > 0 or bool(watch.laps))
        self.refresh_time()
        if self.shown_laps != len(watch.laps):
            self.shown_laps = len(watch.laps)
            self._refresh_laps()

    def refresh_time(self):
        for label, text in zip(self.numbers, time_parts(self.watch.total())):
            if label.text() != text:
                label.setText(text)

    def _refresh_laps(self):
        laps = self.watch.laps
        self.laps.clear()
        self.laps.setVisible(bool(laps))
        self.laps_gap.setVisible(bool(laps))
        if not laps:
            return
        splits = [total - (laps[i - 1] if i else 0) for i, total in enumerate(laps)]
        best = splits.index(min(splits)) if len(splits) >= 2 else -1
        worst = splits.index(max(splits)) if len(splits) >= 2 else -1
        right = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        for index in reversed(range(len(laps))):
            number = str(index + 1)
            item = QTreeWidgetItem([number, format_time(splits[index]), format_time(laps[index])])
            if index in (best, worst):
                item.setText(0, f"{number}   {tr('Fastest') if index == best else tr('Slowest')}")
                item.setForeground(0, QColor(self.theme.best if index == best else self.theme.worst))
            item.setTextAlignment(1, right)
            item.setTextAlignment(2, right)
            self.laps.addTopLevelItem(item)
        rows = min(len(laps), VISIBLE_LAPS)
        self.laps.setFixedHeight(self.laps.header().sizeHint().height() + rows * self.laps.sizeHintForRow(0) + 3)


# ---------------------------------------------------------------- main window

class Grid(QScrollArea):
    """Lays the cards out in as many equally wide columns as fit."""

    def __init__(self):
        super().__init__()
        self.cards = []
        self.columns = 0
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        self.grid = QGridLayout(content)
        self.grid.setContentsMargins(16, 8, 16, 16)
        self.grid.setSpacing(CARD_GAP)
        self.setWidget(content)

    def set_cards(self, cards):
        self.cards = list(cards)
        self.arrange(force=True)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()

    def arrange(self, force=False):
        margins = self.grid.contentsMargins()
        width = self.viewport().width() - margins.left() - margins.right()
        columns = max(1, (width + CARD_GAP) // (CARD_MIN_WIDTH + CARD_GAP))
        if columns == self.columns and not force:
            return
        for column in range(self.grid.columnCount()):
            self.grid.setColumnStretch(column, 0)
            self.grid.setColumnMinimumWidth(column, 0)
        for row in range(self.grid.rowCount()):
            self.grid.setRowStretch(row, 0)
        while self.grid.count():
            self.grid.takeAt(0)
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
        for column in range(columns):
            self.grid.setColumnStretch(column, 1)
            self.grid.setColumnMinimumWidth(column, CARD_MIN_WIDTH)
        self.grid.setRowStretch(len(self.cards) // columns + 1, 1)
        self.columns = columns


class Window(QWidget):
    def __init__(self, store):
        super().__init__()
        self.store = store
        self.theme = Theme.current()
        self.cards = []
        self.selected = None
        self.theming = False

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(resource(os.path.join("assets", "icon.png"))))
        self.setMinimumSize(380, 420)
        self.resize(1100, 720)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(self._build_toolbar())
        self.grid = Grid()
        layout.addWidget(self.grid, 1)
        self.empty = self._build_empty()
        layout.addWidget(self.empty, 1)

        self._add_shortcuts()
        for watch in store.watches:
            self._mount(watch)
        self._cards_changed()
        self.select(self.cards[0] if self.cards else None)
        self._apply_icons()
        if self.can_pin:
            self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, store.pinned)
            self.pin_button.setChecked(store.pinned)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(TICK_MS)

    def _build_toolbar(self):
        def button(label, tooltip, action):
            widget = QPushButton(label)
            widget.setToolTip(tooltip)
            widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            widget.clicked.connect(action)
            return widget

        self.add_button = button(tr("New"), tr("New stopwatch (N)"), self.add_watch)
        self.start_all_button = button(tr("Start all"), tr("Start all"), self.start_all)
        self.pause_all_button = button(tr("Pause all"), tr("Pause all"), self.pause_all)
        self.pin_button = button("", tr("Always on top"), self.set_pinned)
        self.pin_button.setCheckable(True)
        # Wayland gives a window no way to keep itself on top, so there the button would do nothing.
        self.can_pin = QGuiApplication.platformName() != "wayland"
        self.pin_button.setVisible(self.can_pin)
        self.labelled = {
            self.add_button: tr("New"), self.start_all_button: tr("Start all"), self.pause_all_button: tr("Pause all"),
        }

        bar = QHBoxLayout()
        bar.setContentsMargins(16, 10, 16, 6)
        bar.setSpacing(6)
        for widget in (self.add_button, self.start_all_button, self.pause_all_button):
            bar.addWidget(widget)
        bar.addStretch(1)
        bar.addWidget(self.pin_button)
        return bar

    def _build_empty(self):
        widget = QWidget()
        self.empty_button = QPushButton(tr("Add stopwatch"))
        self.empty_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.empty_button.clicked.connect(self.add_watch)
        column = QVBoxLayout(widget)
        column.setSpacing(12)
        column.addStretch(1)
        column.addWidget(QLabel(tr("No stopwatches.")), 0, Qt.AlignmentFlag.AlignHCenter)
        column.addWidget(self.empty_button, 0, Qt.AlignmentFlag.AlignHCenter)
        column.addStretch(1)
        return widget

    def _add_shortcuts(self):
        def on_selected(action):
            return lambda: self.selected is not None and action(self.selected)

        keys = [
            ("N", self.add_watch),
            (Qt.Key.Key_Space, on_selected(Card.toggle)),
            ("L", on_selected(Card.lap)),
            ("R", on_selected(Card.reset)),
            (Qt.Key.Key_Delete, on_selected(self.remove_watch)),
            (Qt.Key.Key_Backspace, on_selected(self.remove_watch)),  # Mac keyboards have no separate Del key
        ]
        # A name field that is being edited takes these keys as text first, so typing never triggers them.
        for key, action in keys:
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(action)

    def _apply_icons(self):
        color = self.palette().color(QPalette.ColorRole.ButtonText).name()
        self.add_button.setIcon(make_icon("add", color, 16))
        self.start_all_button.setIcon(make_icon("play", color, 16))
        self.pause_all_button.setIcon(make_icon("pause", color, 16))
        self.pin_button.setIcon(make_icon("pin", color, 16))
        self.empty_button.setIcon(make_icon("add", color, 16))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and not self.theming and hasattr(self, "timer"):
            self.theming = True
            self.theme = Theme.current()
            self._apply_icons()
            for card in self.cards:
                card.apply_theme(self.theme)
            self.theming = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        compact = self.width() < COMPACT_BELOW
        for widget, label in self.labelled.items():
            widget.setText("" if compact else label)

    # ---------------------------------------------------------------- stopwatches

    def _mount(self, watch):
        card = Card(watch, self.theme)
        card.changed.connect(self.store.save)
        card.pressed.connect(lambda: self.select(card))
        card.remove_requested.connect(lambda: self.remove_watch(card))
        self.cards.append(card)
        return card

    def _cards_changed(self):
        self.grid.set_cards(self.cards)
        self.grid.setVisible(bool(self.cards))
        self.empty.setVisible(not self.cards)

    def select(self, card):
        self.selected = card
        for other in self.cards:
            other.set_selected(other is card)

    def add_watch(self):
        card = self._mount(self.store.new_watch())
        self.store.save()
        self._cards_changed()
        self.select(card)
        QTimer.singleShot(0, lambda: self.grid.ensureWidgetVisible(card))

    def remove_watch(self, card):
        watch = card.watch
        if watch.total() > 0 or watch.laps:
            question = tr('Remove "{name}"?').format(name=watch.name)
            if QMessageBox.question(self, APP_NAME, question) != QMessageBox.StandardButton.Yes:
                return
        index = self.cards.index(card)
        self.cards.remove(card)
        self.store.remove(watch)
        self.store.save()
        card.setParent(None)
        card.deleteLater()
        self._cards_changed()
        self.select(self.cards[min(index, len(self.cards) - 1)] if self.cards else None)

    def start_all(self):
        now = now_ms()  # the same instant for all, so they stay in sync
        for card in self.cards:
            card.watch.start(now)
        self._all_changed()

    def pause_all(self):
        now = now_ms()
        for card in self.cards:
            card.watch.pause(now)
        self._all_changed()

    def _all_changed(self):
        self.store.save()
        for card in self.cards:
            card.refresh()

    def set_pinned(self, pinned):
        self.store.pinned = pinned
        self.store.save()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, pinned)
        self.show()  # changing a window flag hides the window

    def _tick(self):
        for card in self.cards:
            if card.watch.running:
                card.refresh_time()


def main():
    if sys.platform.startswith("linux") and os.environ.get("WAYLAND_DISPLAY") and os.environ.get("DISPLAY"):
        # Keeping a window on top is not possible on Wayland, but it is through XWayland.
        os.environ.setdefault("QT_QPA_PLATFORM", "xcb;wayland")
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setDesktopFileName(APP_NAME)  # lets the desktop match the window to its menu entry and icon

    if QLocale().language() == QLocale.Language.German:
        translations.update(GERMAN)
    qt_translator = QTranslator(app)  # texts of Qt's own dialogs, such as Yes and No
    if qt_translator.load(QLocale(), "qtbase", "_", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        app.installTranslator(qt_translator)

    window = Window(Store())
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
