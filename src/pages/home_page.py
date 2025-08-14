from __future__ import annotations

from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QListWidget, QPushButton, QLineEdit, QScrollArea, QGridLayout, QFrame
from PyQt6.QtCore import Qt


class HomePage(QWidget):
    def __init__(self, fetch_products=None):
        super().__init__()
        self.fetch_products = fetch_products or (lambda: [(f"Product {i}", 1.99 + i/10) for i in range(1, 13)])

        root = QVBoxLayout(self)
        # Header
        hdr = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search products or scan barcode…")
        hdr.addWidget(QLabel("Home POS"))
        hdr.addStretch(1)
        hdr.addWidget(self.search)
        root.addLayout(hdr)

        body = QHBoxLayout()
        root.addLayout(body, 1)

        # Product grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        grid_host = QWidget()
        self.grid = QGridLayout(grid_host)
        self.grid.setSpacing(10)
        scroll.setWidget(grid_host)
        body.addWidget(scroll, 3)

        # Cart panel
        right = QVBoxLayout()
        right.addWidget(QLabel("Cart"))
        self.cart = QListWidget()
        right.addWidget(self.cart, 1)
        btn_remove = QPushButton("Remove Selected")
        btn_checkout = QPushButton("Checkout")
        right.addWidget(btn_remove)
        right.addStretch(1)
        right.addWidget(btn_checkout)
        body.addLayout(right, 2)

        btn_remove.clicked.connect(self._remove_from_cart)
        self._reload_products()

    def _add_to_cart(self, name: str):
        self.cart.addItem(name)

    def _remove_from_cart(self):
        it = self.cart.currentItem()
        if it:
            row = self.cart.row(it)
            self.cart.takeItem(row)

    def _reload_products(self):
        # Clear grid
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        # Populate
        items = self.fetch_products()
        cols = 3
        for idx, (name, price) in enumerate(items):
            card = self._make_card(name, price)
            r, c = divmod(idx, cols)
            self.grid.addWidget(card, r, c)

    def _make_card(self, name: str, price: float) -> QWidget:
        w = QFrame()
        w.setFrameShape(QFrame.Shape.StyledPanel)
        lay = QVBoxLayout(w)
        title = QLabel(name)
        subtitle = QLabel(f"${price:.2f}")
        subtitle.setStyleSheet("color:#8ad;")
        btn = QPushButton("Add to Cart")
        btn.clicked.connect(lambda: self._add_to_cart(name))
        lay.addWidget(title)
        lay.addWidget(subtitle)
        lay.addStretch(1)
        lay.addWidget(btn)
        return w
