"""The database: opens connections, builds the tables, and hands out the repositories."""

import sqlite3
from contextlib import contextmanager

from .config import DATABASE, DEFAULT_USERS
from .repositories import (ProductRepository, RecoveryRepository, SaleRepository,
                           UserRepository)
from .security import PasswordHasher

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    price REAL NOT NULL CHECK(price >= 0),
    stock INTEGER NOT NULL CHECK(stock >= 0)
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin', 'cashier'))
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    total REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL REFERENCES sales(id),
    product_name TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
"""


class Database:
    """Use it through its repositories: db.products, db.sales, db.users, db.recovery."""

    def __init__(self, path=DATABASE, hasher=None):
        self.path = path
        hasher = hasher or PasswordHasher()
        self.products = ProductRepository(self)
        self.sales = SaleRepository(self)
        self.users = UserRepository(self, hasher)
        self.recovery = RecoveryRepository(self, hasher, self.users)

    @contextmanager
    def session(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            with db:  # commit on success, roll back on error
                yield db
        finally:
            db.close()

    def initialize(self):
        with self.session() as db:
            db.executescript(SCHEMA)
        self.products.seed_samples()
        self.users.seed_defaults(DEFAULT_USERS)
