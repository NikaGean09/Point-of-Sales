"""Password hashing and recovery codes."""

import hashlib
import hmac
import os
import secrets


class PasswordHasher:
    """Salted PBKDF2 hashing. A stored hash looks like 'salt$hash' (both hex)."""

    ITERATIONS = 200_000

    def hash(self, password, salt=None):
        salt = salt or os.urandom(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self.ITERATIONS)
        return f"{salt.hex()}${digest.hex()}"

    def verify(self, password, stored):
        salt_hex, _ = stored.split("$", 1)
        candidate = self.hash(password, bytes.fromhex(salt_hex))
        return hmac.compare_digest(candidate, stored)


class RecoveryCode:
    ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I to avoid misreading
    LENGTH = 16
    GROUP = 4

    @classmethod
    def generate(cls):
        """A new code for people to read, like 'K7QM-2XPD-9TFA-HW4R'."""
        raw = "".join(secrets.choice(cls.ALPHABET) for _ in range(cls.LENGTH))
        return "-".join(raw[i:i + cls.GROUP] for i in range(0, cls.LENGTH, cls.GROUP))

    @staticmethod
    def normalize(code):
        """Ignore case, spaces and dashes when someone types a code."""
        return "".join(c for c in code.upper() if c.isalnum())
