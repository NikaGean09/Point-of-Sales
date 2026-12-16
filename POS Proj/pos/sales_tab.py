"""Sales page: product list, cart, and checkout."""

import math
import tkinter as tk
from tkinter import messagebox, ttk

from .base import Page
from .errors import InsufficientStockError
from .models import Cart, Permission
from .receipt import Receipt, ReceiptWindow
from .widgets import Column, DataTable, money


class SalesTab(Page):
    title = "Sales"
    permission = Permission.MAKE_SALES

    def __init__(self, parent, db, user, events):
        super().__init__(parent, db, user, events)
        self.cart = Cart()
        self.search_var = tk.StringVar()
        self.qty_var = tk.StringVar(value="1")
        self.received_var = tk.StringVar()
        self._build()
        self.received_var.trace_add("write", lambda *_: self._update_change())
        self.events.subscribe("product_changed", self._on_product_changed)
        self.refresh()

    def _build(self):
        left, right = self.split(3, 2)

        # ---- left: products ----
        top = self.header(left, "Products")
        self.add_search(top, self.search_var, self._fill_products)

        controls = ttk.Frame(left, style="Card.TFrame", padding=12)
        controls.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Label(controls, text="Quantity", style="CardMuted.TLabel").pack(side="left")
        ttk.Button(controls, text="−", style="Stepper.TButton", width=3,
                   command=lambda: self._step(-1)).pack(side="left", padx=(10, 4))
        self.quantity_entry = ttk.Entry(controls, textvariable=self.qty_var, width=5,
                                        justify="center")
        self.quantity_entry.pack(side="left")
        ttk.Button(controls, text="+", style="Stepper.TButton", width=3,
                   command=lambda: self._step(1)).pack(side="left", padx=(4, 0))
        ttk.Button(controls, text="Add to sale", style="Primary.TButton",
                   command=self.add_to_cart).pack(side="right")

        self.product_table = DataTable(left, [
            Column("name", "Product", 220), Column("price", "Price", 90, "e"),
            Column("stock", "In stock", 100, "e")])
        self.product_table.on_double_click(self.add_to_cart)

        # ---- right: current sale ----
        head = self.header(right, "Current sale")
        self.count_label = ttk.Label(head, text="0 items", style="Muted.TLabel")
        self.count_label.pack(side="right")

        summary = ttk.Frame(right, style="Card.TFrame", padding=16)
        summary.pack(side="bottom", fill="x", pady=(10, 0))
        total_row = ttk.Frame(summary, style="Inner.TFrame")
        total_row.pack(fill="x")
        ttk.Label(total_row, text="Total", style="CardMuted.TLabel").pack(side="left")
        self.total_label = ttk.Label(total_row, text=money(0), style="Total.TLabel")
        self.total_label.pack(side="right")

        pay_row = ttk.Frame(summary, style="Inner.TFrame")
        pay_row.pack(fill="x", pady=(12, 0))
        ttk.Label(pay_row, text="Amount received", style="CardMuted.TLabel").pack(side="left")
        self.received_entry = ttk.Entry(pay_row, textvariable=self.received_var, width=12,
                                        justify="right")
        self.received_entry.pack(side="right")
        self.received_entry.bind("<Return>", lambda _e: self.checkout())
        change_row = ttk.Frame(summary, style="Inner.TFrame")
        change_row.pack(fill="x", pady=(10, 0))
        self.change_title = ttk.Label(change_row, text="Change", style="CardMuted.TLabel")
        self.change_title.pack(side="left")
        self.change_label = ttk.Label(change_row, text="-", style="CardHeading.TLabel")
        self.change_label.pack(side="right")

        self.checkout_btn = ttk.Button(summary, text="Checkout", style="Big.Primary.TButton",
                                       command=self.checkout)
        self.checkout_btn.pack(fill="x", pady=(14, 8))
        actions = ttk.Frame(summary, style="Inner.TFrame")
        actions.pack(fill="x")
        actions.columnconfigure(0, weight=1, uniform="act")
        actions.columnconfigure(1, weight=1, uniform="act")
        ttk.Button(actions, text="Remove item", command=self.remove_from_cart).grid(
            row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(actions, text="Clear sale", style="Danger.TButton",
                   command=self.clear_cart).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.cart_table = DataTable(right, [
            Column("name", "Product", 130), Column("qty", "Qty", 45, "center"),
            Column("price", "Price", 70, "e"), Column("subtotal", "Subtotal", 80, "e")])
        self.cart_table.on_double_click(self.remove_from_cart)

    # ---- display ----
    def refresh(self):
        self._fill_products()
        self.refresh_cart()

    def _fill_products(self):
        query = self.search_var.get().strip().lower()
        self.product_table.clear()
        for product in self.db.products.all():
            if query in product.name.lower():
                stock = "Out of stock" if product.stock == 0 else product.stock
                self.product_table.add((product.name, money(product.price), stock),
                                       iid=product.id, status=product.status)

    def refresh_cart(self):
        self.cart_table.clear()
        for item in self.cart:
            self.cart_table.add((item.name, item.quantity, money(item.price),
                                 money(item.subtotal)), iid=item.product_id)
        self.total_label.config(text=money(self.cart.total))
        self._update_change()
        count = self.cart.item_count
        self.count_label.config(text=f"{count} item{'' if count == 1 else 's'}")
        self.checkout_btn.state(["!disabled"] if self.cart else ["disabled"])

    def _parse_received(self):
        """Return the amount received as a float, or None if blank/invalid."""
        text = self.received_var.get().strip().replace(",", "")
        if not text:
            return None
        try:
            value = float(text)
        except ValueError:
            return None
        return value if math.isfinite(value) and value >= 0 else None

    def _update_change(self):
        received = self._parse_received()
        if received is None:
            self.change_title.config(text="Change")
            self.change_label.config(text="-")
            return
        diff = round(received - self.cart.total, 2)
        if diff < 0:
            self.change_title.config(text="Still owed")
            self.change_label.config(text=money(-diff))
        else:
            self.change_title.config(text="Change")
            self.change_label.config(text=money(diff))

    # ---- cart actions ----
    def _step(self, delta):
        try:
            current = int(self.qty_var.get())
        except ValueError:
            current = 1
        self.qty_var.set(str(max(1, current + delta)))

    def add_to_cart(self):
        product_id = self.product_table.selected_id()
        if product_id is None:
            messagebox.showinfo("Select a product", "Choose a product first.")
            return
        try:
            quantity = int(self.qty_var.get())
            if quantity < 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid quantity", "Enter a whole number greater than zero.")
            return
        product = self.db.products.get(product_id)
        if product is None:
            self.refresh()
            return
        if product.stock == 0:
            messagebox.showerror("Out of stock", f"{product.name} is out of stock.")
            return
        if self.cart.quantity_of(product_id) + quantity > product.stock:
            messagebox.showerror("Insufficient stock",
                                 f"Only {product.stock} unit(s) are available.")
            return
        self.cart.add(product, quantity)
        self.qty_var.set("1")
        self.refresh_cart()

    def remove_from_cart(self):
        product_id = self.cart_table.selected_id()
        if product_id is not None:
            self.cart.remove(product_id)
            self.refresh_cart()

    def clear_cart(self):
        self.cart.clear()
        self.received_var.set("")
        self.refresh_cart()

    def _on_product_changed(self, product_id):
        """A product was edited or deleted in Inventory: drop it from the cart."""
        if product_id is not None:
            self.cart.remove(product_id)
        self.refresh()

    # ---- checkout ----
    def checkout(self):
        if not self.cart:
            messagebox.showinfo("Empty sale", "Add at least one product before checkout.")
            return
        received = self._parse_received()
        if received is None:
            messagebox.showerror("Amount received",
                                 "Enter the amount the customer paid, for example 20 or 20.50.")
            self.received_entry.focus_set()
            return
        if round(received, 2) < round(self.cart.total, 2):
            messagebox.showerror("Not enough received",
                                 f"The customer still owes {money(self.cart.total - received)}.")
            self.received_entry.focus_set()
            return
        try:
            sale = self.db.sales.record(self.cart)
        except InsufficientStockError as error:
            messagebox.showerror("Checkout failed", str(error))
            self.refresh()
            self.events.publish("stock_changed")
            return

        receipt = Receipt.from_cart(sale, self.cart, received)
        try:
            filename = receipt.save()
        except OSError as error:
            messagebox.showwarning(
                "Receipt not saved",
                f"Sale completed, but the receipt file could not be saved: {error}")
            filename = ""
        self.cart.clear()
        self.received_var.set("")
        self.refresh()
        self.events.publish("stock_changed")
        self.events.publish("sale_completed")
        ReceiptWindow(self.winfo_toplevel(), receipt, filename)
