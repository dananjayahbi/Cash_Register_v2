from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLineEdit, QLabel,
    QTableWidget, QTableWidgetItem, QMessageBox, QFileDialog, QTabWidget
)

try:
    from ..db_manager import DBManager
except ImportError:
    from db_manager import DBManager


class SettingsAdmin(QWidget):
    def __init__(self, db: DBManager):
        super().__init__()
        self.db = db
        tabs = QTabWidget(self)
        root = QVBoxLayout(self)
        root.addWidget(tabs)

        # Categories tab
        self.tbl_categories = QTableWidget(0, 2)
        self.tbl_categories.setHorizontalHeaderLabels(["id", "name"])
        btn_row = QHBoxLayout()
        btn_add = QPushButton("Add Category")
        btn_del = QPushButton("Delete Selected")
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_del)
        w_cat = QWidget()
        l_cat = QVBoxLayout(w_cat)
        l_cat.addWidget(self.tbl_categories)
        l_cat.addLayout(btn_row)
        tabs.addTab(w_cat, "Categories")
        btn_add.clicked.connect(self._add_category)
        btn_del.clicked.connect(self._del_category)

        # Products tab (name + price only for demo)
        self.tbl_products = QTableWidget(0, 3)
        self.tbl_products.setHorizontalHeaderLabels(["id", "name", "price"])
        btn_row2 = QHBoxLayout()
        btn_add_p = QPushButton("Add Product")
        btn_del_p = QPushButton("Delete Selected")
        btn_row2.addWidget(btn_add_p)
        btn_row2.addWidget(btn_del_p)
        w_prod = QWidget()
        l_prod = QVBoxLayout(w_prod)
        l_prod.addWidget(self.tbl_products)
        l_prod.addLayout(btn_row2)
        tabs.addTab(w_prod, "Products")
        btn_add_p.clicked.connect(self._add_product)
        btn_del_p.clicked.connect(self._del_product)

        # Backup/Restore tab
        w_br = QWidget()
        l_br = QVBoxLayout(w_br)
        btn_backup = QPushButton("Backup DB…")
        btn_restore = QPushButton("Restore DB…")
        l_br.addWidget(QLabel("Backup & Restore"))
        l_br.addWidget(btn_backup)
        l_br.addWidget(btn_restore)
        l_br.addStretch(1)
        tabs.addTab(w_br, "Backup")
        btn_backup.clicked.connect(self._backup)
        btn_restore.clicked.connect(self._restore)

        self.reload()

    def reload(self):
        # categories
        rows = self.db.query_all("SELECT id, name FROM categories ORDER BY id;")
        self.tbl_categories.setRowCount(len(rows))
        for r, (cid, name) in enumerate(rows):
            self.tbl_categories.setItem(r, 0, QTableWidgetItem(str(cid)))
            self.tbl_categories.setItem(r, 1, QTableWidgetItem(name or ""))
        # products
        rows = self.db.query_all("SELECT id, name, price FROM products ORDER BY id;")
        self.tbl_products.setRowCount(len(rows))
        for r, (pid, name, price) in enumerate(rows):
            self.tbl_products.setItem(r, 0, QTableWidgetItem(str(pid)))
            self.tbl_products.setItem(r, 1, QTableWidgetItem(name or ""))
            self.tbl_products.setItem(r, 2, QTableWidgetItem(f"{price:.2f}"))

    def _add_category(self):
        name, _ = QFileDialog.getSaveFileName(self, "Enter category name in file name field then Cancel", "new-category")
        if name:
            base = name.split("/")[-1].split("\\")[-1]
            if base:
                self.db.execute("INSERT INTO categories(name, description) VALUES(?,?)", (base, ""))
                self.reload()

    def _del_category(self):
        row = self.tbl_categories.currentRow()
        if row < 0:
            return
        cid = int(self.tbl_categories.item(row, 0).text())
        self.db.execute("DELETE FROM categories WHERE id=?", (cid,))
        self.reload()

    def _add_product(self):
        self.db.execute("INSERT INTO products(name, price, stock, barcode) VALUES(?,?,?,?)", ("New Product", 9.99, 10, "999999"))
        self.reload()

    def _del_product(self):
        row = self.tbl_products.currentRow()
        if row < 0:
            return
        pid = int(self.tbl_products.item(row, 0).text())
        self.db.execute("DELETE FROM products WHERE id=?", (pid,))
        self.reload()

    def _backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Backup", "backup-smartpos.db")
        if path:
            self.db.backup_to(path)
            QMessageBox.information(self, "Backup", f"Backup saved to: {path}")

    def _restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Restore Backup", "", "DB Files (*.db);;All Files (*)")
        if path:
            self.db.restore_from(path)
            self.reload()
            QMessageBox.information(self, "Restore", "Database restored.")
