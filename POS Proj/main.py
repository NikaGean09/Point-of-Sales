"""Entry point: run with `python main.py`."""

import tkinter as tk

from pos.app import POSApp
from pos.database import Database


def main():
    db = Database()
    db.initialize()
    root = tk.Tk()
    POSApp(root, db)
    root.mainloop()


if __name__ == "__main__":
    main()
