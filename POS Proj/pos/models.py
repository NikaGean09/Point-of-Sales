"""Plain objects and business rules. Nothing here touches the database or the screen."""

from dataclasses import dataclass


# ---------- roles and permissions ----------

class Permission:
    MAKE_SALES = "make_sales"
    VIEW_HISTORY = "view_history"
    MANAGE_PRODUCTS = "manage_products"
    DELETE_HISTORY = "delete_history"
    MANAGE_RECOVERY = "manage_recovery"


class Role:
    """Base class for roles. Each subclass lists what it is allowed to do."""

    name = ""
    permissions = frozenset()

    def can(self, permission):
        return permission in self.permissions

    @staticmethod
    def from_name(name):
        for role_class in (AdminRole, CashierRole):
            if role_class.name == name:
                return role_class()
        raise ValueError(f"Unknown role: {name}")

    def __str__(self):
        return self.name


class CashierRole(Role):
    name = "cashier"
    permissions = frozenset({Permission.MAKE_SALES, Permission.VIEW_HISTORY})


class AdminRole(CashierRole):
    """An admin can do everything a cashier can, plus manage products and history."""

    name = "admin"
    permissions = CashierRole.permissions | {
        Permission.MANAGE_PRODUCTS,
        Permission.DELETE_HISTORY,
        Permission.MANAGE_RECOVERY,
    }


@dataclass(frozen=True)
class User:
    id: int
    username: str
    role: Role

    def can(self, permission):
        return self.role.can(permission)


# ---------- stock and sales ----------

@dataclass(frozen=True)
class Product:
    LOW_STOCK = 5  # at this many units or fewer a product counts as low

    id: int
    name: str
    price: float
    stock: int

    @classmethod
    def from_row(cls, row):
        return cls(row["id"], row["name"], row["price"], row["stock"])

    @property
    def status(self):
        """'out', 'low', or None when stock is fine."""
        if self.stock <= 0:
            return "out"
        if self.stock <= self.LOW_STOCK:
            return "low"
        return None


@dataclass(frozen=True)
class SaleItem:
    product_name: str
    quantity: int
    unit_price: float

    @property
    def subtotal(self):
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Sale:
    id: int
    created_at: str
    total: float
    item_count: int = 0


@dataclass
class CartItem:
    product_id: int
    name: str
    price: float
    quantity: int

    @property
    def subtotal(self):
        return self.price * self.quantity


class Cart:
    """The sale being rung up. Owns its items and knows how to total itself."""

    def __init__(self):
        self._items = {}

    def __iter__(self):
        return iter(list(self._items.values()))

    def __len__(self):
        return len(self._items)

    def add(self, product, quantity):
        item = self._items.get(product.id)
        if item:
            item.quantity += quantity
        else:
            self._items[product.id] = CartItem(product.id, product.name, product.price, quantity)

    def quantity_of(self, product_id):
        item = self._items.get(product_id)
        return item.quantity if item else 0

    def remove(self, product_id):
        self._items.pop(product_id, None)

    def clear(self):
        self._items.clear()

    @property
    def total(self):
        return sum(item.subtotal for item in self)

    @property
    def item_count(self):
        return sum(item.quantity for item in self)

    def sale_items(self):
        return [SaleItem(item.name, item.quantity, item.price) for item in self]
