"""History page: every recorded sale, with its items and a receipt view."""

from tkinter import messagebox, ttk

from .base import Page
from .models import Permission
from .receipt import Receipt, ReceiptWindow
from .widgets import Column, DataTable, money


class HistoryTab(Page):
    title = "History"
    permission = Permission.VIEW_HISTORY

    def __init__(self, parent, db, user, events):
        super().__init__(parent, db, user, events)
        self.can_delete = user.can(Permission.DELETE_HISTORY)  # only admins get delete
        self.sales = {}  # sale id -> Sale, for the sales currently listed
        self.selected_id = None
        self._build()
        self.events.subscribe("sale_completed", self.refresh)
        self.refresh()

    def on_show(self):
        self.refresh()

    def _build(self):
        left, right = self.split(3, 2)

        # ---- left: all sales ----
        top = self.header(left, "Recorded sales")
        self.summary = ttk.Label(top, style="Muted.TLabel")
        self.summary.pack(side="left", padx=(10, 0))
        ttk.Button(top, text="Refresh", command=self.refresh).pack(side="right")
        if self.can_delete:
            ttk.Button(top, text="Delete all history", style="Danger.TButton",
                       command=self.delete_all).pack(side="right", padx=(0, 8))

        self.table = DataTable(left, [
            Column("when", "Date and time", 190), Column("id", "Sale #", 70),
            Column("items", "Items", 60, "center"), Column("total", "Total", 100, "e")])
        self.table.on_select(self.select_sale)

        # ---- right: sale details ----
        self.detail_title = self.header(right, "Select a sale").title_label

        footer = ttk.Frame(right, style="Card.TFrame", padding=16)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        total_row = ttk.Frame(footer, style="Inner.TFrame")
        total_row.pack(fill="x")
        ttk.Label(total_row, text="Total", style="CardMuted.TLabel").pack(side="left")
        self.total_label = ttk.Label(total_row, text="-", style="Total.TLabel")
        self.total_label.pack(side="right")
        self.receipt_btn = ttk.Button(footer, text="View receipt", style="Primary.TButton",
                                      command=self.view_receipt)
        self.receipt_btn.pack(fill="x", pady=(12, 0))
        self.receipt_btn.state(["disabled"])
        if self.can_delete:
            self.delete_btn = ttk.Button(footer, text="Delete this sale", style="Danger.TButton",
                                         command=self.delete_sale)
            self.delete_btn.pack(fill="x", pady=(8, 0))
            self.delete_btn.state(["disabled"])

        self.items_table = DataTable(right, [
            Column("name", "Product", 130), Column("qty", "Qty", 45, "center"),
            Column("price", "Price", 70, "e"), Column("subtotal", "Subtotal", 80, "e")])

    def refresh(self):
        self.sales = {sale.id: sale for sale in self.db.sales.all()}
        self.table.clear()
        for sale in self.sales.values():
            self.table.add((sale.created_at, f"#{sale.id}", sale.item_count, money(sale.total)),
                           iid=sale.id)
        count = len(self.sales)
        revenue = sum(sale.total for sale in self.sales.values())
        self.summary.config(text=(f"{count} sale{'' if count == 1 else 's'}, {money(revenue)} total"
                                  if count else "No sales yet"))
        self._show_details(None)

    def select_sale(self):
        self._show_details(self.table.selected_id())

    def _show_details(self, sale_id):
        self.selected_id = sale_id
        self.items_table.clear()
        sale = self.sales.get(sale_id)
        if sale is None:
            self.detail_title.config(text="Select a sale")
            self.total_label.config(text="-")
            self.receipt_btn.state(["disabled"])
            if self.can_delete:
                self.delete_btn.state(["disabled"])
            return
        self.detail_title.config(text=f"Sale #{sale.id}")
        self.total_label.config(text=money(sale.total))
        self.receipt_btn.state(["!disabled"])
        if self.can_delete:
            self.delete_btn.state(["!disabled"])
        for item in self.db.sales.items(sale.id):
            self.items_table.add((item.product_name, item.quantity, money(item.unit_price),
                                  money(item.subtotal)))

    def view_receipt(self):
        sale = self.sales.get(self.selected_id)
        if sale is None:
            return
        receipt = Receipt(sale, self.db.sales.items(sale.id))
        ReceiptWindow(self.winfo_toplevel(), receipt)

    # ---- admin only ----
    def delete_sale(self):
        if not self.can_delete or self.selected_id not in self.sales:
            return
        sale_id = self.selected_id
        if not messagebox.askyesno(
                "Delete sale", f"Delete sale #{sale_id} from the history?\n\n"
                "This can't be undone, and the stock is not put back.",
                icon="warning", default="no"):
            return
        self.db.sales.delete(sale_id)
        self.refresh()

    def delete_all(self):
        if not self.can_delete:
            return
        if not self.sales:
            messagebox.showinfo("Nothing to delete", "There are no recorded sales.")
            return
        count = len(self.sales)
        if not messagebox.askyesno(
                "Delete all history",
                f"Delete all {count} recorded sale{'' if count == 1 else 's'}?\n\n"
                "This can't be undone, and the stock is not put back.",
                icon="warning", default="no"):
            return
        self.db.sales.delete_all()
        self.refresh()
