"""Inventory page: add, edit, and delete products."""

import tkinter as tk
from tkinter import messagebox, ttk

from .base import Page
from .errors import DuplicateProductError
from .models import Permission, Product
from .widgets import Column, DataTable, money


class InventoryTab(Page):
    title = "Inventory"
    permission = Permission.MANAGE_PRODUCTS

    def __init__(self, parent, db, user, events):
        super().__init__(parent, db, user, events)
        self.search_var = tk.StringVar()
        self._build()
        self.events.subscribe("stock_changed", self.refresh)
        self.refresh()

    def _field(self, parent, label):
        ttk.Label(parent, text=label, style="Card.TLabel").pack(anchor="w")
        entry = ttk.Entry(parent)
        entry.pack(fill="x", pady=(4, 12))
        entry.bind("<Return>", self._save)
        return entry

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, minsize=320)
        self.rowconfigure(0, weight=1)

        # ---- left: product list ----
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        top = self.header(left, "Products")
        self.summary = ttk.Label(top, style="Muted.TLabel")
        self.summary.pack(side="left", padx=(10, 0))
        self.add_search(top, self.search_var, self.refresh)

        self.table = DataTable(left, [
            Column("name", "Product", 220), Column("price", "Price", 90, "e"),
            Column("stock", "In stock", 90, "e")])
        self.table.on_select(self.select_item)

        # ---- right: form ----
        form = ttk.Frame(self, style="Card.TFrame", padding=18)
        form.grid(row=0, column=1, sticky="new")
        self.form_title = ttk.Label(form, text="New product", style="CardHeading.TLabel")
        self.form_title.pack(anchor="w", pady=(0, 12))
        self.name_entry = self._field(form, "Name")
        self.price_entry = self._field(form, "Price")
        self.stock_entry = self._field(form, "Stock quantity")

        ttk.Button(form, text="Add product", style="Primary.TButton",
                   command=self.add_product).pack(fill="x", pady=(6, 6))
        ttk.Button(form, text="Update selected", command=self.update_product).pack(
            fill="x", pady=3)
        ttk.Button(form, text="Delete selected", style="Danger.TButton",
                   command=self.delete_product).pack(fill="x", pady=3)
        ttk.Button(form, text="Clear form", command=self.clear_form).pack(fill="x", pady=3)
        ttk.Label(form, style="CardMuted.TLabel", wraplength=270, justify="left",
                  text=f"Select a product in the list to edit it. Rows turn amber when "
                       f"{Product.LOW_STOCK} or fewer are left, and red when sold out.").pack(
            anchor="w", pady=(14, 0))

    def refresh(self):
        query = self.search_var.get().strip().lower()
        products = [p for p in self.db.products.all() if query in p.name.lower()]
        self.table.clear()
        for product in products:
            self.table.add((product.name, money(product.price), product.stock),
                           iid=product.id, status=product.status)
        low = sum(1 for p in products if p.status)
        text = f"{len(products)} product{'' if len(products) == 1 else 's'}"
        if low:
            text += f", {low} low on stock"
        self.summary.config(text=text)

    def _fill_form(self, name="", price="", stock=""):
        for entry, value in ((self.name_entry, name), (self.price_entry, price),
                             (self.stock_entry, stock)):
            entry.delete(0, tk.END)
            entry.insert(0, value)

    def select_item(self):
        product_id = self.table.selected_id()
        if product_id is None:
            return
        product = self.db.products.get(product_id)
        if product:
            self._fill_form(product.name, f"{product.price:.2f}", str(product.stock))
            self.form_title.config(text="Edit product")

    def _form_values(self):
        name = self.name_entry.get().strip()
        try:
            price = float(self.price_entry.get())
            stock = int(self.stock_entry.get())
            if not name or price < 0 or stock < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid product",
                                 "Enter a name, non-negative price, and whole-number stock.")
            return None
        return name, price, stock

    def _changed(self, product_id=None):
        self.refresh()
        self.events.publish("product_changed", product_id)
        self.clear_form()

    def _save(self, _event=None):
        """Enter key: update the selected product, or add a new one."""
        if self.table.selected_id() is not None:
            self.update_product()
        else:
            self.add_product()

    def add_product(self):
        values = self._form_values()
        if not values:
            return
        try:
            self.db.products.add(*values)
        except DuplicateProductError:
            messagebox.showerror("Duplicate product", "A product with that name already exists.")
            return
        self._changed()

    def update_product(self):
        product_id = self.table.selected_id()
        if product_id is None:
            messagebox.showinfo("Select a product", "Choose a product to update.")
            return
        values = self._form_values()
        if not values:
            return
        try:
            self.db.products.update(product_id, *values)
        except DuplicateProductError:
            messagebox.showerror("Duplicate product", "A product with that name already exists.")
            return
        self._changed(product_id)

    def delete_product(self):
        product_id = self.table.selected_id()
        if product_id is None:
            messagebox.showinfo("Select a product", "Choose a product to delete.")
            return
        if not messagebox.askyesno("Delete product", "Delete the selected product?"):
            return
        self.db.products.delete(product_id)
        self._changed(product_id)

    def clear_form(self):
        self.table.clear_selection()
        self._fill_form()
        self.form_title.config(text="New product")
        self.name_entry.focus_set()
