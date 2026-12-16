"""Login screen."""

import tkinter as tk
from tkinter import ttk

from .recovery import ResetPasswordDialog

class LoginView(ttk.Frame):
    def __init__(self, parent, db, on_success):
        super().__init__(parent)
        self.db = db
        self.on_success = on_success  # called with the signed-in User
        self.error = tk.StringVar()

        self.columnconfigure(0, weight=2, uniform="login")
        self.columnconfigure(1, weight=3, uniform="login")
        self.rowconfigure(0, weight=1)

        # Brand panel
        brand = ttk.Frame(self, style="Brand.TFrame")
        brand.grid(row=0, column=0, sticky="nsew")
        brand_text = ttk.Frame(brand, style="Brand.TFrame")
        brand_text.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(brand_text, text="Simple POS", style="BrandTitle.TLabel").pack(anchor="w")
        ttk.Label(brand_text, text="Sales and inventory,\nmade simple.",
                  style="BrandSub.TLabel").pack(anchor="w", pady=(8, 0))

        # Form
        side = ttk.Frame(self)
        side.grid(row=0, column=1, sticky="nsew")
        panel = ttk.Frame(side)
        panel.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(panel, text="Welcome back", style="Title.TLabel").pack(anchor="w")
        ttk.Label(panel, text="Sign in to start selling.", style="Muted.TLabel").pack(
            anchor="w", pady=(2, 24))

        ttk.Label(panel, text="Username").pack(anchor="w")
        self.username = ttk.Entry(panel, width=34)
        self.username.pack(fill="x", pady=(4, 14))
        ttk.Label(panel, text="Password").pack(anchor="w")
        self.password = ttk.Entry(panel, width=34, show="•")
        self.password.pack(fill="x", pady=(4, 6))

        ttk.Label(panel, textvariable=self.error, style="Error.TLabel").pack(
            anchor="w", pady=(0, 10))
        ttk.Button(panel, text="Sign in", style="Primary.TButton", command=self.login).pack(fill="x")
        ttk.Button(panel, text="Forgot password?", style="Link.TButton",
                   command=self.forgot_password).pack(pady=(10, 0))
        ttk.Label(panel, text="Demo accounts: admin / admin123, cashier / cashier123",
                  style="Muted.TLabel").pack(pady=(12, 0))

        self.username.bind("<Return>", lambda _e: self.password.focus_set())
        self.password.bind("<Return>", lambda _e: self.login())
        self.username.focus_set()

    def login(self):
        user = self.db.users.authenticate(self.username.get().strip(), self.password.get())
        if user:
            self.on_success(user)
            return
        self.error.set("Wrong username or password. Check both and try again.")
        self.password.delete(0, tk.END)
        self.password.focus_set()

    def forgot_password(self):
        ResetPasswordDialog(self.winfo_toplevel(), self.db, on_done=self._after_reset)

    def _after_reset(self, username):
        self.error.set("")
        self.username.delete(0, tk.END)
        self.username.insert(0, username)
        self.password.delete(0, tk.END)
        self.password.focus_set()
