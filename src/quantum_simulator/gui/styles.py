"""Define the light and dark colors used by desktop widgets and custom drawing."""

from string import Template

from PySide6.QtGui import QColor, QPalette


_LIGHT = {
    "text": "#201b2d",
    "button_accent": "#574bad",
    "selection": "#ebe6fc",
    "border": "#dcd5ee",
    "surface": "#ffffff",
    "window": "#f2eff9",
    "tooltip": "#fffdf5",
    "heading": "#382967",
    "muted": "#60576f",
    "input_border": "#c8bedf",
    "hover": "#f3efff",
    "focus": "#8380d4",
    "button_hover": "#443888",
    "disabled": "#f5f2fa",
    "disabled_text": "#716782",
    "scrollbar": "#b8aad7",
    "scrollbar_hover": "#9384c4",
    "splitter_hover": "#dcd4f1",
    "alternate": "#f8f6fd",
    "gridline": "#e9e3f3",
    "accent": "#574bad",
    "success": "#2e7d32",
    "failure": "#c62828",
}

_DARK = {
    "text": "#f0ebfb",
    "button_accent": "#6655bb",
    "selection": "#40345d",
    "border": "#48405a",
    "surface": "#282433",
    "window": "#1d1927",
    "tooltip": "#352d47",
    "heading": "#d9c9ff",
    "muted": "#bfb4cf",
    "input_border": "#665a7b",
    "hover": "#362c4c",
    "focus": "#a69ae6",
    "button_hover": "#5846a7",
    "disabled": "#302a3d",
    "disabled_text": "#a396b5",
    "scrollbar": "#756590",
    "scrollbar_hover": "#9786b4",
    "splitter_hover": "#534568",
    "alternate": "#2d273b",
    "gridline": "#453b56",
    "accent": "#c1afff",
    "success": "#9cda9d",
    "failure": "#ff9b9b",
}

_WINDOW_STYLE = Template("""
QMainWindow, QDialog { background: $window; }
QToolTip { font-size: 10pt; color: $text; background: $tooltip; border: 1px solid $button_accent; padding: 5px; }
QMenuBar { background: $window; padding: 2px 6px; }
QMenuBar::item { background: transparent; padding: 4px 10px; border-radius: 4px; }
QMenuBar::item:selected, QMenuBar::item:pressed { background: $selection; color: $heading; }
QMenu { background: $surface; border: 1px solid $border; border-radius: 6px; padding: 4px; }
QMenu::item { padding: 5px 28px 5px 12px; border-radius: 4px; }
QMenu::item:selected { background: $selection; color: $heading; }
QFrame#panel { background: $surface; border: 1px solid $border; border-radius: 10px; }
QLabel#sectionTitle { color: $heading; font-size: 17px; font-weight: 700; }
QLabel#hint, QLabel[checkStatus="pending"] { color: $muted; }
QLabel[checkStatus] { font-weight: 700; }
QLabel[checkStatus="passed"] { color: $success; }
QLabel[checkStatus="failed"] { color: $failure; }
QLabel#resultSummary { color: $heading; font-size: 20px; font-weight: 700; }
QPushButton {
    background: $surface; border: 1px solid $input_border; border-radius: 5px;
    min-height: 28px; padding: 0 10px; font-weight: 600;
}
QPushButton:hover { background: $hover; border-color: $focus; }
QPushButton:checked { background: $selection; border-color: $focus; color: $heading; }
QPushButton#runButton, QPushButton#submitCircuitButton { background: $button_accent; border-color: $button_accent; color: #ffffff; }
QPushButton#runButton:hover, QPushButton#submitCircuitButton:hover { background: $button_hover; }
QPushButton:disabled, QPushButton#runButton:disabled, QPushButton#submitCircuitButton:disabled {
    background: $disabled; border-color: $border; color: $disabled_text;
}
QPushButton:focus { border-color: $focus; }
QLineEdit { selection-background-color: $selection; selection-color: $text; }
QLineEdit#seedField {
    background: $surface; color: $text; placeholder-text-color: $muted;
    border: 1px solid $input_border; border-radius: 5px; padding: 2px 6px;
}
QLineEdit#seedField:focus { border-color: $focus; }
QLineEdit#seedField:disabled { background: $disabled; border-color: $border; color: $disabled_text; }
QAbstractSpinBox, QComboBox {
    background: $surface; color: $text;
    border: 1px solid $input_border; border-radius: 5px; padding-left: 8px;
}
QComboBox { min-height: 28px; padding-right: 8px; }
#initialState QLineEdit { placeholder-text-color: $muted; }
QAbstractSpinBox:focus, QComboBox:focus { border-color: $focus; }
QAbstractSpinBox:disabled, QComboBox:disabled { background: $disabled; border-color: $border; color: $disabled_text; }
QAbstractSpinBox::up-button { subcontrol-position: top right; }
QAbstractSpinBox::down-button { subcontrol-position: bottom right; }
QGraphicsView, QTableWidget { border: 1px solid $border; border-radius: 5px; }
QGraphicsView#circuitGrid QScrollBar, QGraphicsView#circuitGrid::corner { background: $window; }
QGraphicsView#circuitGrid QScrollBar:horizontal { height: 14px; }
QGraphicsView#circuitGrid QScrollBar:vertical { width: 14px; }
QGraphicsView#circuitGrid QScrollBar::handle {
    background: $scrollbar; border: 2px solid $window; border-radius: 5px;
}
QGraphicsView#circuitGrid QScrollBar::handle:horizontal { min-width: 24px; }
QGraphicsView#circuitGrid QScrollBar::handle:vertical { min-height: 24px; }
QGraphicsView#circuitGrid QScrollBar::handle:hover { background: $scrollbar_hover; }
QGraphicsView#circuitGrid QScrollBar::add-line, QGraphicsView#circuitGrid QScrollBar::sub-line {
    width: 0; height: 0;
}
QGraphicsView#circuitGrid QScrollBar::add-page, QGraphicsView#circuitGrid QScrollBar::sub-page {
    background: transparent;
}
QSplitter::handle { background: $window; }
QSplitter::handle:hover { background: $splitter_hover; }
QTableWidget {
    background: $surface; alternate-background-color: $alternate; gridline-color: $gridline;
    selection-background-color: $selection; selection-color: $text;
}
QHeaderView::section {
    background: $selection; color: $heading; border: 0; border-right: 1px solid $border;
    border-bottom: 1px solid $border; padding: 6px; font-weight: 600;
}
""")


def window_style(dark: bool) -> str:
    """Style the simulator window and its dialogs."""
    return _WINDOW_STYLE.substitute(_DARK if dark else _LIGHT)


def theme_palette(dark: bool) -> QPalette:
    """Supply theme colors for controls painted by Qt."""
    colors = _DARK if dark else _LIGHT
    role = QPalette.ColorRole
    palette = QPalette()
    for color_role, name in (
        (role.Window, "window"),
        (role.WindowText, "text"),
        (role.Base, "surface"),
        (role.AlternateBase, "alternate"),
        (role.Text, "text"),
        (role.Button, "surface"),
        (role.ButtonText, "text"),
        (role.Highlight, "selection"),
        (role.HighlightedText, "text"),
        (role.PlaceholderText, "muted"),
        (role.Link, "accent"),
        (role.Accent, "accent"),
        (role.ToolTipBase, "tooltip"),
        (role.ToolTipText, "text"),
    ):
        palette.setColor(color_role, QColor(colors[name]))
    for color_role in (role.WindowText, role.Text, role.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, color_role, QColor(colors["disabled_text"]))
    return palette


def is_dark(palette: QPalette) -> bool:
    """Identify a dark widget background for custom drawing."""
    return palette.color(QPalette.ColorRole.Window).lightness() < 128
