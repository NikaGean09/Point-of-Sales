"""Small shared UI pieces."""

from dataclasses import dataclass
from tkinter import ttk

from . import theme


def money(value):
    return f"{theme.CURRENCY}{value:,.2f}"


@dataclass(frozen=True)
class Column:
    key: str
    heading: str
    width: int = 100
    anchor: str = "w"


class DataTable:
    """A striped table with a scrollbar, inside a bordered card packed into `parent`.

    Rows are added with `add`, which handles the striping and the low/out-of-stock
    colors, so screens never touch the underlying Treeview directly."""

    def __init__(self, parent, columns):
        self._rows = 0
        card = ttk.Frame(parent, style="Card.TFrame", padding=1)
        card.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(card, columns=[c.key for c in columns], show="headings",
                                 selectmode="browse")
        for i, col in enumerate(columns):
            self.tree.heading(col.key, text=col.heading, anchor=col.anchor)
            self.tree.column(col.key, width=col.width, minwidth=50, anchor=col.anchor,
                             stretch=(i == 0))
        scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.tag_configure("even", background=theme.CARD)
        self.tree.tag_configure("odd", background=theme.ZEBRA)
        self.tree.tag_configure("low", background=theme.LOW_BG, foreground=theme.LOW_FG)
        self.tree.tag_configure("out", background=theme.OUT_BG, foreground=theme.OUT_FG)

    def clear(self):
        self.tree.delete(*self.tree.get_children())
        self._rows = 0

    def add(self, values, iid=None, status=None):
        """Add a row. `status` is 'low' or 'out' to color it; otherwise it is striped."""
        tag = status or ("odd" if self._rows % 2 else "even")
        self.tree.insert("", "end", iid=None if iid is None else str(iid),
                         values=values, tags=(tag,))
        self._rows += 1

    def selected_id(self):
        """The id (as an int) of the selected row, or None."""
        selected = self.tree.selection()
        return int(selected[0]) if selected else None

    def clear_selection(self):
        selected = self.tree.selection()
        if selected:
            self.tree.selection_remove(selected)

    def on_select(self, callback):
        self.tree.bind("<<TreeviewSelect>>", lambda _e: callback())

    def on_double_click(self, callback):
        self.tree.bind("<Double-1>", lambda _e: callback())
