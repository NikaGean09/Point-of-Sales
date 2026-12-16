"""Errors the rest of the app can catch without knowing about SQLite."""


class POSError(Exception):
    """Base class for every error this app raises on purpose."""


class DuplicateProductError(POSError):
    def __init__(self, name):
        super().__init__(f"A product named '{name}' already exists.")
        self.name = name


class DuplicateUserError(POSError):
    def __init__(self, username):
        super().__init__(f"The username '{username}' is already taken.")
        self.username = username


class InsufficientStockError(POSError):
    def __init__(self, product_name):
        super().__init__(f"Not enough stock for {product_name}. Refresh and try again.")
        self.product_name = product_name
