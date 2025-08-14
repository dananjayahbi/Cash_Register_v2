import sys
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QStackedWidget,
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
)
from PyQt6.QtCore import Qt
try:
    from .db_manager import DBManager
    from .auth import ensure_default_admin
    from .login_dialog import LoginDialog
    from .pages.home_page import HomePage
    from .pages.reports_page import ReportsPage
    from .pages.settings_page import SettingsPage
    from .pages.settings_admin import SettingsAdmin
    from .pages.charts_page import ChartsPage
except ImportError:
    # Fallback when running as a script: python src/main.py
    from db_manager import DBManager
    from auth import ensure_default_admin
    from login_dialog import LoginDialog
    from pages.home_page import HomePage
    from pages.reports_page import ReportsPage
    from pages.settings_page import SettingsPage
    from pages.settings_admin import SettingsAdmin
    from pages.charts_page import ChartsPage


class AppWindow(QMainWindow):
    def __init__(self, user_role: str = "staff", db: DBManager | None = None):
        super().__init__()
        self.setWindowTitle("SmartPOS Pro")
        self.setMinimumSize(1000, 700)
        self.db = db

        # Central layout with header nav + stack
        central = QWidget()
        root = QVBoxLayout(central)
        self.setCentralWidget(central)

        # Header navigation
        nav = QHBoxLayout()
        self.btn_home = QPushButton("Home")
        self.btn_reports = QPushButton("Reports")
        self.btn_settings = QPushButton("Settings")
        self.btn_charts = QPushButton("Charts")
        nav.addWidget(self.btn_home)
        nav.addWidget(self.btn_reports)
        nav.addWidget(self.btn_settings)
        nav.addWidget(self.btn_charts)
        nav.addStretch(1)
        root.addLayout(nav)

        # Stacked widget for page navigation
        self.stack = QStackedWidget()
        root.addWidget(self.stack)

        # Pages
        self.home_page = HomePage(fetch_products=self._fetch_products)
        self.reports_page = ReportsPage()
        self.settings_page = SettingsPage(on_toggle_theme=self._toggle_theme)
        self.settings_admin = SettingsAdmin(self.db) if self.db else SettingsAdmin(DBManager())
        self.charts_page = ChartsPage()

        self.stack.addWidget(self.home_page)
        if user_role == "admin":
            self.stack.addWidget(self.reports_page)
            self.stack.addWidget(self.settings_page)
            self.stack.addWidget(self.settings_admin)
            self.stack.addWidget(self.charts_page)
            self.btn_reports.setVisible(True)
            self.btn_settings.setVisible(True)
            self.btn_charts.setVisible(True)
        else:
            self.btn_reports.setVisible(False)
            self.btn_settings.setVisible(False)
            self.btn_charts.setVisible(False)

        # Wire navigation
        self.btn_home.clicked.connect(lambda: self._goto_page(self.home_page))
        self.btn_reports.clicked.connect(lambda: self._goto_page(self.reports_page))
        self.btn_settings.clicked.connect(lambda: self._goto_page(self.settings_admin))
        self.btn_charts.clicked.connect(lambda: self._goto_page(self.charts_page))

        # Apply theme
        self._apply_theme_file()

    def _make_placeholder_page(self, title: str) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        label = QLabel(f"{title} Page")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        return w

    def _toggle_theme(self):
        # Simple dark/light toggle using QSS
        current = self.styleSheet()
        if current:
            self.setStyleSheet("")
        else:
            self.setStyleSheet(
                """
                QWidget { background: #1f1f1f; color: #e8e8e8; }
                QPushButton { background: #333; border: 1px solid #555; padding: 6px 10px; }
                QLineEdit { background: #2a2a2a; border: 1px solid #555; padding: 4px; }
                """
            )

    def _goto_page(self, widget: QWidget):
        idx = self.stack.indexOf(widget)
        if idx != -1:
            self.stack.setCurrentIndex(idx)

    def _apply_theme_file(self):
        try:
            with open("assets/theme.qss", "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())
        except Exception:
            pass

    def _fetch_products(self):
        # Retrieve a simple product list for Home grid
        if not self.db:
            return []
        rows = self.db.query_all("SELECT name, price FROM products ORDER BY id LIMIT 30;")
        return [(r[0], r[1]) for r in rows]


def run():
    app = QApplication(sys.argv)
    # Initialize database on app start
    db = DBManager()
    db.seed_demo_if_empty()
    # Ensure a default admin exists for first login
    ensure_default_admin(db)

    # Require login
    dlg = LoginDialog(db)
    if not dlg.exec():
        # User cancelled login
        db.close()
        return

    user_role = dlg.role or "staff"
    win = AppWindow(user_role=user_role, db=db)
    win.show()
    try:
        sys.exit(app.exec())
    finally:
        db.close()


if __name__ == "__main__":
    run()
