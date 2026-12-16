"""Application-wide settings."""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE = os.path.join(BASE_DIR, "pos_data.db")
RECEIPT_DIR = os.path.join(BASE_DIR, "receipts")
ADMIN_USERNAME = os.environ.get("POS_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("POS_ADMIN_PASSWORD", "admin123")
CASHIER_USERNAME = os.environ.get("POS_CASHIER_USER", "cashier")
CASHIER_PASSWORD = os.environ.get("POS_CASHIER_PASSWORD", "cashier123")

DEFAULT_USERS = [
    (ADMIN_USERNAME, ADMIN_PASSWORD, "admin"),
    (CASHIER_USERNAME, CASHIER_PASSWORD, "cashier"),
]