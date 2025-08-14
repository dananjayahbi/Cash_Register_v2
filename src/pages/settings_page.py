from __future__ import annotations

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt


class SettingsPage(QWidget):
    def __init__(self, on_toggle_theme=None):
        super().__init__()
        self.on_toggle_theme = on_toggle_theme
        layout = QVBoxLayout(self)
        label = QLabel("Settings Page — Toggle theme demo")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        btn = QPushButton("Toggle Theme")
        btn.clicked.connect(self._toggle)
        layout.addWidget(btn)
        layout.addStretch(1)

    def _toggle(self):
        if self.on_toggle_theme:
            self.on_toggle_theme()
