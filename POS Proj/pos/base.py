"""Base classes for the screens and dialogs, so each one only writes what is different."""

import tkinter as tk
from tkinter import ttk

from . import theme


class Page(ttk.Frame):
    """A main screen. Subclasses set `title` and `permission`, build their widgets,
    and override `refresh` (reload data) and `on_show` (runs each time it is opened)."""

    title = ""
    permission = None  # the Permission a user needs to see this page

    def __init__(self, parent, db, user, events):
        super().__init__(parent, padding=(16, 4, 16, 16))
        self.db = db
        self.user = user
        self.events = events

    def refresh(self):
        """Reload what the page shows from the database."""

    def on_show(self):
        """Called by the app every time this page is brought to the front."""

    # ---- shared layout helpers ----
    def split(self, left_weight, right_weight):
        """Two side-by-side columns that share the width. Returns (left, right)."""
        self.columnconfigure(0, weight=left_weight, uniform="cols")
        self.columnconfigure(1, weight=right_weight, uniform="cols")
        self.rowconfigure(0, weight=1)
        left = ttk.Frame(self)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right = ttk.Frame(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        return left, right

    def header(self, parent, title):
        """A heading row. Returns the row (its heading is `row.title_label`)."""
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(0, 8), ipady=2)
        row.title_label = ttk.Label(row, text=title, style="Heading.TLabel")
        row.title_label.pack(side="left")
        return row

    def add_search(self, row, variable, on_change):
        ttk.Entry(row, textvariable=variable, width=24).pack(side="right")
        ttk.Label(row, text="Search", style="Muted.TLabel").pack(side="right", padx=(0, 8))
        variable.trace_add("write", lambda *_: on_change())


class Dialog(tk.Toplevel):
    """A pop-up window with a padded `body` frame to put widgets in."""

    def __init__(self, parent, title, padding=24):
        super().__init__(parent, background=theme.BG)
        self.parent_window = parent
        self.title(title)
        self.body = ttk.Frame(self, padding=padding)
        self.body.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)

    def show_modal(self):
        """Center over the parent and block it until this dialog closes."""
        parent = self.parent_window
        self.transient(parent)
        self.resizable(False, False)
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.wait_visibility()
        self.grab_set()

    def close(self):
        self.destroy()

    def copy_text(self, text, button):
        """Copy text to the clipboard and flash 'Copied' on the button."""
        original = button.cget("text")
        self.clipboard_clear()
        self.clipboard_append(text)
        button.config(text="Copied")
        self.after(1500, lambda: button.winfo_exists() and button.config(text=original))
