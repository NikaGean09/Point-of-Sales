"""One class per kind of data. All SQL lives here."""

import sqlite3
from datetime import datetime, timedelta, timezone

from .errors import DuplicateProductError, DuplicateUserError, InsufficientStockError
from .models import Product, Role, Sale, SaleItem, User
from .security import RecoveryCode

# Philippine Standard Time: UTC+8, no daylight saving, so a fixed offset is exact.
PH_TZ = timezone(timedelta(hours=8), "PHT")


class Repository:
    """Base class: gives each repository access to the database's sessions."""

    def __init__(self, database):
        self._database = database

    def _session(self):
        return self._database.session()


class ProductRepository(Repository):
    SAMPLES = [("Coffee", 3.50, 25), ("Tea", 2.75, 20), ("Sandwich", 6.00, 12)]

    def all(self):
        with self._session() as db:
            rows = db.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [Product.from_row(row) for row in rows]

    def get(self, product_id):
        with self._session() as db:
            row = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        return Product.from_row(row) if row else None

    def add(self, name, price, stock):
        try:
            with self._session() as db:
                db.execute("INSERT INTO products(name, price, stock) VALUES (?, ?, ?)",
                           (name, price, stock))
        except sqlite3.IntegrityError:
            raise DuplicateProductError(name) from None

    def update(self, product_id, name, price, stock):
        try:
            with self._session() as db:
                db.execute("UPDATE products SET name=?, price=?, stock=? WHERE id=?",
                           (name, price, stock, product_id))
        except sqlite3.IntegrityError:
            raise DuplicateProductError(name) from None

    def delete(self, product_id):
        with self._session() as db:
            db.execute("DELETE FROM products WHERE id=?", (product_id,))

    def seed_samples(self):
        """Add the starter products, but only into an empty table."""
        with self._session() as db:
            if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
                db.executemany("INSERT INTO products(name, price, stock) VALUES (?, ?, ?)",
                               self.SAMPLES)


class SaleRepository(Repository):
    def record(self, cart):
        """Deduct stock and save the sale in one transaction. Returns the new Sale.

        Raises InsufficientStockError, and saves nothing, if any line is short.
        """
        created_at = datetime.now(PH_TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
        total = cart.total
        with self._session() as db:
            for item in cart:
                result = db.execute(
                    "UPDATE products SET stock=stock-? WHERE id=? AND stock>=?",
                    (item.quantity, item.product_id, item.quantity))
                if result.rowcount != 1:
                    raise InsufficientStockError(item.name)
            cursor = db.execute("INSERT INTO sales(created_at, total) VALUES (?, ?)",
                                (created_at, total))
            sale_id = cursor.lastrowid
            db.executemany(
                "INSERT INTO sale_items(sale_id, product_name, quantity, unit_price) "
                "VALUES (?, ?, ?, ?)",
                [(sale_id, i.name, i.quantity, i.price) for i in cart])
        return Sale(sale_id, created_at, total, cart.item_count)

    def all(self):
        """Every sale, newest first."""
        with self._session() as db:
            rows = db.execute(
                """
                SELECT s.id, s.created_at, s.total, COALESCE(SUM(i.quantity), 0) AS items
                FROM sales s LEFT JOIN sale_items i ON i.sale_id = s.id
                GROUP BY s.id ORDER BY s.id DESC
                """
            ).fetchall()
        return [Sale(r["id"], r["created_at"], r["total"], r["items"]) for r in rows]

    def items(self, sale_id):
        with self._session() as db:
            rows = db.execute(
                "SELECT product_name, quantity, unit_price FROM sale_items "
                "WHERE sale_id=? ORDER BY id", (sale_id,)).fetchall()
        return [SaleItem(r["product_name"], r["quantity"], r["unit_price"]) for r in rows]

    def delete(self, sale_id):
        """Remove one sale and its items. Stock is not given back."""
        with self._session() as db:
            db.execute("DELETE FROM sale_items WHERE sale_id=?", (sale_id,))
            db.execute("DELETE FROM sales WHERE id=?", (sale_id,))

    def delete_all(self):
        """Remove the whole sales history. Stock is not given back."""
        with self._session() as db:
            db.execute("DELETE FROM sale_items")
            db.execute("DELETE FROM sales")


class UserRepository(Repository):
    def __init__(self, database, hasher):
        super().__init__(database)
        self._hasher = hasher

    def exists(self, username):
        with self._session() as db:
            return db.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone() is not None

    def add(self, username, password, role_name="cashier"):
        Role.from_name(role_name)  # raises ValueError for an unknown role
        try:
            with self._session() as db:
                db.execute("INSERT INTO users(username, password_hash, role) VALUES (?, ?, ?)",
                           (username, self._hasher.hash(password), role_name))
        except sqlite3.IntegrityError:
            raise DuplicateUserError(username) from None

    def authenticate(self, username, password):
        """Return the User for valid credentials, else None."""
        with self._session() as db:
            row = db.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        if row and self._hasher.verify(password, row["password_hash"]):
            return User(row["id"], row["username"], Role.from_name(row["role"]))
        return None

    def set_password(self, username, new_password):
        with self._session() as db:
            db.execute("UPDATE users SET password_hash=? WHERE username=?",
                       (self._hasher.hash(new_password), username))

    def seed_defaults(self, defaults):
        """Create the starter accounts, never overwriting one that already exists."""
        for username, password, role_name in defaults:
            if not self.exists(username):
                self.add(username, password, role_name)


class RecoveryRepository(Repository):
    """The recovery code that lets someone reset a forgotten password."""

    KEY = "recovery_hash"

    def __init__(self, database, hasher, users):
        super().__init__(database)
        self._hasher = hasher
        self._users = users

    def _saved_hash(self):
        with self._session() as db:
            row = db.execute("SELECT value FROM settings WHERE key=?", (self.KEY,)).fetchone()
        return row["value"] if row else None

    def exists(self):
        return self._saved_hash() is not None

    def create(self):
        """Make a new code, replacing any old one. Only its hash is stored,
        so this is the one chance to read it."""
        code = RecoveryCode.generate()
        hashed = self._hasher.hash(RecoveryCode.normalize(code))
        with self._session() as db:
            db.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)",
                       (self.KEY, hashed))
        return code

    def reset_password(self, username, code, new_password):
        """Set a new password if the username exists and the code is right.

        The code works once: on success a fresh one is made and returned.
        Returns None when the username or code is wrong.
        """
        saved = self._saved_hash()
        code_ok = saved is not None and self._hasher.verify(RecoveryCode.normalize(code), saved)
        if not (code_ok and self._users.exists(username)):
            return None
        self._users.set_password(username, new_password)
        return self.create()
