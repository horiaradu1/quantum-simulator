"""A text field for the seed of a run. Left empty, each run draws a random seed."""

from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import QLineEdit

SEED_TOOLTIP = (
    "Leave empty for random runs. A number repeats the same noise and measurement outcomes.\n"
    "The seed used for a random run is shown after it runs."
)


class SeedField(QLineEdit):
    """Accept a seed from 0 to 2**31 - 1, or nothing for a random seed."""

    def __init__(self, seed: int | None = None):
        super().__init__("" if seed is None else str(seed))
        self.setObjectName("seedField")
        self.setPlaceholderText("Random")
        self.setValidator(QIntValidator(0, 2**31 - 1, self))
        self.setFixedWidth(90)
        self.setToolTip(SEED_TOOLTIP)

    def seed(self) -> int | None:
        """The entered seed, or None for a random one."""
        return int(self.text()) if self.text() else None
