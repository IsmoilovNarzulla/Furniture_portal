from decimal import Decimal

from apps.catalog.models import Product


class Cart:
    """Sessiya asosidagi savat: {product_id: miqdor}."""
    SESSION_KEY = "cart"
    MAX_QTY = 999

    def __init__(self, request_or_session):
        session = getattr(request_or_session, "session", request_or_session)
        self.session = session
        self.items = session.setdefault(self.SESSION_KEY, {})

    def add(self, product_id, qty=1):
        key = str(product_id)
        self.items[key] = min(self.items.get(key, 0) + qty, self.MAX_QTY)
        self.session.modified = True

    def set_quantity(self, product_id, qty):
        key = str(product_id)
        if qty <= 0:
            self.items.pop(key, None)
        else:
            self.items[key] = min(qty, self.MAX_QTY)
        self.session.modified = True

    def remove(self, product_id):
        self.items.pop(str(product_id), None)
        self.session.modified = True

    def clear(self):
        self.session[self.SESSION_KEY] = {}
        self.items = self.session[self.SESSION_KEY]
        self.session.modified = True

    def __len__(self):
        return sum(self.items.values())

    def lines(self):
        """[(product, qty, line_total)] — joriy narx bazadan olinadi."""
        products = Product.objects.filter(id__in=[int(i) for i in self.items], is_active=True).prefetch_related("stock")
        result = []
        for product in products:
            qty = self.items[str(product.id)]
            result.append((product, qty, product.price * qty))
        return result

    def total(self):
        return sum((t for _, _, t in self.lines()), Decimal("0"))

    def total_weight(self):
        return sum((p.weight_kg * q for p, q, _ in self.lines()), Decimal("0"))
