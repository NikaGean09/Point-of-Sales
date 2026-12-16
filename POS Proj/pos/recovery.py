"""Recovery code and forgot-password dialogs."""

import tkinter as tk
from tkinter import ttk

from . import theme
from .base import Dialog

MIN_PASSWORD = 6


class CodeDialog(Dialog):
    """Base for dialogs that show a recovery code in a box with a Copy button."""

    def _show_code(self, code):
        box = ttk.Frame(self.body, style="Card.TFrame", padding=16)
        box.pack(fill="x", pady=(0, 10))
        ttk.Label(box, text=code, style="Card.TLabel", font=(theme.MONO, 18, "bold")).pack()
        copy_btn = ttk.Button(self.body, text="Copy code")
        copy_btn.config(command=lambda: self.copy_text(code, copy_btn))
        copy_btn.pack(anchor="w")


class RecoveryCodeDialog(CodeDialog):
    """Shows a recovery code once. Only its hash is stored, so it can't be shown again."""

    def __init__(self, parent, code, heading="Save your recovery code",
                 note="The old code no longer works. Keep this one somewhere safe."):
        super().__init__(parent, "Recovery code")
        ttk.Label(self.body, text=heading, style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.body, text=note, style="Muted.TLabel", wraplength=360,
                  justify="left").pack(anchor="w", pady=(4, 16))
        self._show_code(code)
        ttk.Button(self.body, text="I've saved it", style="Primary.TButton",
                   command=self.close).pack(anchor="e", pady=(16, 0))
        self.show_modal()


class ResetPasswordDialog(CodeDialog):
    def __init__(self, parent, db, on_done=None):
        super().__init__(parent, "Reset password")
        self.db = db
        self.on_done = on_done  # called with the username after a successful reset
        self.error = tk.StringVar()
        self.username_done = ""
        self._build_form()
        self.show_modal()
        self.username.focus_set()

    def _field(self, label, secret=False):
        ttk.Label(self.body, text=label).pack(anchor="w")
        entry = ttk.Entry(self.body, width=40, show="•" if secret else "")
        entry.pack(fill="x", pady=(4, 12))
        return entry

    def _build_form(self):
        ttk.Label(self.body, text="Reset your password", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.body, style="Muted.TLabel", wraplength=360, justify="left",
                  text="Enter the username and the recovery code the admin saved. "
                       "Use the same code for any account.").pack(anchor="w", pady=(4, 16))
        self.username = self._field("Username")
        self.code = self._field("Recovery code")
        self.new_password = self._field("New password", secret=True)
        self.confirm = self._field("Confirm new password", secret=True)
        ttk.Label(self.body, textvariable=self.error, style="Error.TLabel",
                  wraplength=360, justify="left").pack(anchor="w", pady=(0, 10))
        buttons = ttk.Frame(self.body)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Reset password", style="Primary.TButton",
                   command=self.submit).pack(side="right")
        ttk.Button(buttons, text="Cancel", command=self.close).pack(side="right", padx=(0, 8))
        for entry in (self.username, self.code, self.new_password, self.confirm):
            entry.bind("<Return>", lambda _e: self.submit())

    def submit(self):
        username = self.username.get().strip()
        code = self.code.get()
        password = self.new_password.get()
        if not (username and code.strip() and password):
            self.error.set("Fill in every field.")
        elif password != self.confirm.get():
            self.error.set("The two passwords don't match.")
        elif len(password) < MIN_PASSWORD:
            self.error.set(f"Use at least {MIN_PASSWORD} characters for the password.")
        else:
            new_code = self.db.recovery.reset_password(username, code, password)
            if new_code is None:
                self.error.set("That username and recovery code don't match.")
                self.code.delete(0, tk.END)
                return
            self.username_done = username
            self._show_done(new_code)

    def _show_done(self, new_code):
        for widget in self.body.winfo_children():
            widget.destroy()
        ttk.Label(self.body, text="Password updated", style="Heading.TLabel").pack(anchor="w")
        ttk.Label(self.body, style="Muted.TLabel", wraplength=360, justify="left",
                  text="Each recovery code works once. Here is your new one. "
                       "Save it, because the old code no longer works.").pack(
            anchor="w", pady=(4, 16))
        self._show_code(new_code)
        ttk.Button(self.body, text="Back to sign in", style="Primary.TButton",
                   command=self.close).pack(anchor="e", pady=(16, 0))

    def close(self):
        if self.username_done and self.on_done:
            self.on_done(self.username_done)
        super().close()
