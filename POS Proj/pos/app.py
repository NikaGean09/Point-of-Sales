"""The application window: sign-in, then the pages each user is allowed to see."""

from tkinter import messagebox, ttk

from . import theme
from .events import EventBus
from .history_tab import HistoryTab
from .inventory_tab import InventoryTab
from .login_view import LoginView
from .models import Permission
from .recovery import RecoveryCodeDialog
from .sales_tab import SalesTab


class POSApp:
    # Every page class declares its own title and the permission it needs, so
    # the app only loops over this list and never special-cases a page.
    PAGES = (SalesTab, InventoryTab, HistoryTab)

    def __init__(self, root, db):
        self.root = root
        self.db = db
        self.user = None
        self.pages = {}
        self.nav_buttons = {}
        self.root.minsize(900, 580)
        theme.apply_theme(root)
        self.show_login()

    def _clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def _size(self, width, height):
        x = (self.root.winfo_screenwidth() - width) // 2
        y = max((self.root.winfo_screenheight() - height) // 2 - 20, 0)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def show_login(self):
        self._clear()
        self.user = None
        self.pages = {}
        self.nav_buttons = {}
        self.root.title("Simple POS: Sign in")
        self._size(900, 600)
        LoginView(self.root, self.db, on_success=self.show_pos).pack(fill="both", expand=True)

    def show_pos(self, user):
        self._clear()
        self.user = user
        self.root.title("Simple POS")
        self._size(1100, 680)

        # Header: title, page buttons, who is signed in
        header = ttk.Frame(self.root, style="Header.TFrame", padding=(20, 12))
        header.pack(fill="x")
        ttk.Label(header, text="Simple POS", style="HeaderTitle.TLabel").pack(side="left")
        self.nav = ttk.Frame(header, style="Header.TFrame")
        self.nav.pack(side="left", padx=(32, 0))
        ttk.Button(header, text="Log out", style="HeaderBtn.TButton",
                   command=self.show_login).pack(side="right")
        if user.can(Permission.MANAGE_RECOVERY):
            ttk.Button(header, text="Recovery code", style="HeaderBtn.TButton",
                       command=self.new_recovery_code).pack(side="right", padx=(0, 8))
        ttk.Label(header, text=f"{user.username} ({user.role})",
                  style="HeaderMuted.TLabel").pack(side="right", padx=(0, 14))

        self.content = ttk.Frame(self.root)
        self.content.pack(fill="both", expand=True, pady=(14, 0))

        # The pages talk to each other only through this bus.
        events = EventBus()
        for page_class in self.PAGES:
            if user.can(page_class.permission):
                self._add_page(page_class(self.content, self.db, user, events))
        self.show_page(self.PAGES[0].title)

        if user.can(Permission.MANAGE_RECOVERY) and not self.db.recovery.exists():
            self.root.after(150, self._first_recovery_code)

    def _add_page(self, page):
        self.pages[page.title] = page
        button = ttk.Button(self.nav, text=page.title, style="Nav.TButton",
                            command=lambda name=page.title: self.show_page(name))
        button.pack(side="left", padx=(0, 6))
        self.nav_buttons[page.title] = button

    def show_page(self, name):
        for page_name, page in self.pages.items():
            if page_name == name:
                page.pack(fill="both", expand=True)
                page.on_show()
            else:
                page.pack_forget()
            self.nav_buttons[page_name].configure(
                style="NavActive.TButton" if page_name == name else "Nav.TButton")

    def _first_recovery_code(self):
        RecoveryCodeDialog(
            self.root, self.db.recovery.create(),
            note="This code is the only way to reset a forgotten password. "
                 "It is shown once, so write it down or keep it somewhere safe.")

    def new_recovery_code(self):
        if not messagebox.askyesno(
                "New recovery code",
                "Create a new recovery code?\n\nThe current code will stop working.",
                icon="warning", default="no"):
            return
        RecoveryCodeDialog(self.root, self.db.recovery.create(),
                           heading="Your new recovery code")
