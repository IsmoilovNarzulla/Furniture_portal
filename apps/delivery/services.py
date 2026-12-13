from decimal import Decimal

from apps.inventory.models import Warehouse

from .models import Tariff
from .pricing import calc_delivery_fee


def quote_for(lines, address, with_assembly):
    """lines: [(product, qty)] -> narx tafsiloti (soʻm)."""
    weight = sum((Decimal(p.weight_kg) * q for p, q in lines), Decimal("0"))
    assembly_items = sum((q for p, q in lines if with_assembly and p.assembly_required), 0)
    distance = address.distance_km_from(Warehouse.default())
    fee = calc_delivery_fee(distance, weight, address.floor, address.has_lift, assembly_items, Tariff.current())
    return {
        "distance_km": distance, "weight_kg": weight, "floor": address.floor, "has_lift": address.has_lift,
        "assembly_items": assembly_items, "fee": fee,
    }
