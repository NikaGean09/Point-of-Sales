"""Receipts: the text itself, saving it to a file, and the window that shows it."""

import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from . import theme
from .base import Dialog
from .config import RECEIPT_DIR


class Receipt:
    """A receipt for one sale. Knows how to lay itself out and save itself."""

    WIDTH = 32

    def __init__(self, sale, items, received=None):
        self.sale = sale
        self.items = list(items)
        self.received = received  # None for old sales, where it was not saved

    @classmethod
    def from_cart(cls, sale, cart, received=None):
        return cls(sale, cart.sale_items(), received)

    @property
    def change(self):
        if self.received is None:
            return None
        return max(self.received - self.sale.total, 0)

    @staticmethod
    def _amount(value):
        return f"{theme.CURRENCY}{value:.2f}"

    def _row(self, left, right):
        """Left text with a right-aligned amount, exactly WIDTH characters wide."""
        room = self.WIDTH - len(right) - 1
        return f"{left[:room]:<{room}} {right}"

    def text(self):
        width = self.WIDTH
        lines = ["SIMPLE POS".center(width), "=" * width, f"Sale #{self.sale.id}",
                 self.sale.created_at, "-" * width]
        for item in self.items:
            lines.append(self._row(f"{item.product_name} x{item.quantity}",
                                   self._amount(item.subtotal)))
        lines.extend(["-" * width, self._row("TOTAL", self._amount(self.sale.total))])
        if self.received is not None:
            lines.extend([self._row("RECEIVED", self._amount(self.received)),
                          self._row("CHANGE", self._amount(self.change))])
        lines.extend(["", "Thank you!".center(width)])
        return "\n".join(lines)

    def save(self, directory=RECEIPT_DIR):
        """Write the receipt to disk and return its path. Raises OSError on failure."""
        os.makedirs(directory, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(directory, f"receipt_{self.sale.id}_{stamp}.txt")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(self.text() + "\n")
        return filename

    def __str__(self):
        return self.text()


class ReceiptWindow(Dialog):
    def __init__(self, parent, receipt, filename=""):
        super().__init__(parent, "Receipt", padding=16)
        self.receipt = receipt
        self.geometry("400x560")
        self.minsize(360, 420)
        self.transient(parent)

        ttk.Label(self.body, text="Sale complete", style="Heading.TLabel").pack(
            anchor="w", pady=(0, 10))

        buttons = ttk.Frame(self.body)
        buttons.pack(side="bottom", fill="x", pady=(12, 0))
        ttk.Button(buttons, text="Close", style="Primary.TButton", command=self.close).pack(
            side="right")
        self.copy_btn = ttk.Button(buttons, text="Copy", command=self._copy)
        self.copy_btn.pack(side="right", padx=(0, 8))

        if filename:
            ttk.Label(self.body, text=f"Saved to {filename}", style="Muted.TLabel",
                      wraplength=360, justify="left").pack(side="bottom", anchor="w")

        paper = tk.Text(self.body, wrap="word", font=(theme.MONO, 11), padx=20, pady=20,
                        relief="flat", background="#fffef9", foreground=theme.TEXT,
                        highlightthickness=1, highlightbackground=theme.BORDER, height=1)
        paper.pack(fill="both", expand=True)
        paper.insert("1.0", receipt.text())
        paper.config(state="disabled")

        self.bind("<Escape>", lambda _e: self.close())
        self.focus_set()

    def _copy(self):
        self.copy_text(self.receipt.text(), self.copy_btn)
