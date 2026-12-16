"""Colors, fonts, and ttk styling shared by every screen."""

import sys
import tkinter.font as tkfont
from tkinter import ttk

CURRENCY = "₱"  # change to "₱" for pesos; used by the screens and receipts

# ---- palette ----
BG = "#f2f4f3"
CARD = "#ffffff"
BORDER = "#dde2df"
FIELD_BORDER = "#c5ccc8"
TEXT = "#18221f"
MUTED = "#66726d"
PRIMARY = "#0f766e"
PRIMARY_DARK = "#115e59"
PRIMARY_SOFT = "#d9efeb"
HEADER_BG = "#12302e"
HEADER_HOVER = "#1d4a46"
DANGER = "#b42318"
DANGER_SOFT = "#fef3f2"
ZEBRA = "#f8faf9"
LOW_BG, LOW_FG = "#fff4d6", "#8a5a00"
OUT_BG, OUT_FG = "#fde7e4", "#a12116"
DISABLED_BG, DISABLED_FG = "#e4e8e6", "#9aa5a0"

# ---- fonts ----
FONT = "Segoe UI" if sys.platform.startswith("win") else "Helvetica"
MONO = "Consolas" if sys.platform.startswith("win") else "Courier"
F_BASE = (FONT, 10)
F_BOLD = (FONT, 10, "bold")
F_SMALL_BOLD = (FONT, 9, "bold")
F_HEAD = (FONT, 13, "bold")
F_TITLE = (FONT, 22, "bold")
F_TOTAL = (FONT, 26, "bold")


def apply_theme(root):
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        tkfont.nametofont(name).configure(family=FONT, size=10)

    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(background=BG)

    s.configure(".", background=BG, foreground=TEXT, font=F_BASE, bordercolor=BORDER,
                lightcolor=BORDER, darkcolor=BORDER, troughcolor=BG, focuscolor=BG)

    # ---- frames ----
    s.configure("TFrame", background=BG)
    s.configure("Card.TFrame", background=CARD, relief="solid", borderwidth=1)
    s.configure("Inner.TFrame", background=CARD, borderwidth=0)
    s.configure("Header.TFrame", background=HEADER_BG)
    s.configure("Brand.TFrame", background=PRIMARY)

    # ---- labels ----
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Muted.TLabel", foreground=MUTED)
    s.configure("Heading.TLabel", font=F_HEAD)
    s.configure("Title.TLabel", font=F_TITLE)
    s.configure("Error.TLabel", foreground=DANGER)
    s.configure("Card.TLabel", background=CARD)
    s.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
    s.configure("CardHeading.TLabel", background=CARD, font=F_HEAD)
    s.configure("Total.TLabel", background=CARD, foreground=PRIMARY, font=F_TOTAL)
    s.configure("HeaderTitle.TLabel", background=HEADER_BG, foreground="white", font=F_HEAD)
    s.configure("HeaderMuted.TLabel", background=HEADER_BG, foreground="#a9c4c0")
    s.configure("BrandTitle.TLabel", background=PRIMARY, foreground="white", font=(FONT, 34, "bold"))
    s.configure("BrandSub.TLabel", background=PRIMARY, foreground="#bfe6e0", font=(FONT, 14))

    # ---- buttons ----
    def button(name, bg, fg, hover, border=None, **extra):
        border = border or bg
        options = {"padding": (16, 9), "font": F_BOLD}
        options.update(extra)
        s.configure(name, background=bg, foreground=fg, bordercolor=border, lightcolor=bg,
                    darkcolor=bg, focuscolor=bg, relief="flat", anchor="center", **options)
        states = [("disabled", DISABLED_BG), ("pressed", hover), ("active", hover)]
        s.map(name, background=states, lightcolor=states, darkcolor=states,
              foreground=[("disabled", DISABLED_FG)])

    button("TButton", "#eef1ef", TEXT, "#e1e6e3", border=FIELD_BORDER, font=F_BASE)
    button("Primary.TButton", PRIMARY, "white", PRIMARY_DARK)
    s.configure("Big.Primary.TButton", font=(FONT, 12, "bold"), padding=(16, 14))
    button("Danger.TButton", DANGER_SOFT, DANGER, "#fde1de", border="#f1b5af", font=F_BASE)
    button("Stepper.TButton", "#eef1ef", TEXT, "#e1e6e3", border=FIELD_BORDER,
           padding=(8, 5), font=F_HEAD)
    button("Nav.TButton", HEADER_BG, "#c9ddd9", HEADER_HOVER, padding=(18, 9))
    s.map("Nav.TButton", foreground=[("active", "white")])
    button("NavActive.TButton", PRIMARY, "white", PRIMARY, padding=(18, 9))
    button("HeaderBtn.TButton", HEADER_HOVER, "white", "#276059", padding=(14, 7), font=F_BASE)
    button("Link.TButton", BG, PRIMARY, BG, padding=(4, 2), font=F_BASE)
    s.map("Link.TButton", foreground=[("active", PRIMARY_DARK)])

    # ---- entries ----
    s.configure("TEntry", fieldbackground=CARD, foreground=TEXT, padding=7,
                bordercolor=FIELD_BORDER, lightcolor=FIELD_BORDER, darkcolor=FIELD_BORDER,
                insertcolor=TEXT)
    focus = [("focus", PRIMARY)]
    s.map("TEntry", bordercolor=focus, lightcolor=focus, darkcolor=focus)

    # ---- tables ----
    s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                rowheight=36, borderwidth=0, font=F_BASE)
    s.map("Treeview", background=[("selected", PRIMARY_SOFT)],
          foreground=[("selected", PRIMARY_DARK)])
    s.configure("Treeview.Heading", background=ZEBRA, foreground=MUTED, font=F_SMALL_BOLD,
                padding=(10, 9), relief="flat", borderwidth=0, lightcolor=ZEBRA, darkcolor=ZEBRA)
    s.map("Treeview.Heading", background=[("active", ZEBRA)])

    s.configure("Vertical.TScrollbar", background="#c9d1cd", troughcolor=ZEBRA,
                bordercolor=ZEBRA, lightcolor="#c9d1cd", darkcolor="#c9d1cd",
                arrowcolor=MUTED, relief="flat")
    s.map("Vertical.TScrollbar", background=[("active", "#a8b3ae")])
