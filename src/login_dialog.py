from __future__ import annotations

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLineEdit, QLabel, QPushButton, QHBoxLayout
from PyQt6.QtCore import Qt

try:
    from .db_manager import DBManager
    from .auth import authenticate
except ImportError:
    from db_manager import DBManager
    from auth import authenticate


class LoginDialog(QDialog):
    def __init__(self, db: DBManager, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Login — SmartPOS Pro")
        self.setModal(True)
        self.resize(360, 180)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)

        self.status = QLabel("")
        self.status.setStyleSheet("color:#c33;")

        btn_login = QPushButton("Login")
        btn_cancel = QPushButton("Cancel")
        btn_login.clicked.connect(self._on_login)
        btn_cancel.clicked.connect(self.reject)

        form = QVBoxLayout(self)
        form.addWidget(QLabel("Please sign in"))
        form.addWidget(self.username)
        form.addWidget(self.password)
        form.addWidget(self.status)
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(btn_cancel)
        row.addWidget(btn_login)
        form.addLayout(row)

        self.user_id = None
        self.role = None

    def _on_login(self):
        u = self.username.text().strip()
        p = self.password.text()
        if not u or not p:
            self.status.setText("Enter username and password")
            return
        res = authenticate(self.db, u, p)
        if res:
            self.user_id, self.role = res
            self.accept()
        else:
            self.status.setText("Invalid credentials")
