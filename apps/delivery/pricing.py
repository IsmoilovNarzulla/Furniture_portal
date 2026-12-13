"""Yetkazib berish narxi (diplom ishining 2.3-bo'limidagi formula).

D = B + k1*L + k2*max(0, W-W0) + k3*(F-1)*delta + k4*Na
"""
from decimal import ROUND_HALF_UP, Decimal

DEFAULT_TARIFF = {
    "base": Decimal("30000"),               # B
    "per_km": Decimal("2500"),              # k1
    "free_weight_kg": Decimal("50"),        # W0
    "per_extra_kg": Decimal("300"),         # k2
    "per_floor_no_lift": Decimal("15000"),  # k3
    "assembly_per_item": Decimal("40000"),  # k4
}


def calc_delivery_fee(distance_km, weight_kg, floor, has_lift, assembly_items, tariff=None):
    t = tariff or DEFAULT_TARIFF
    fee = t["base"] + t["per_km"] * Decimal(distance_km)
    fee += max(Decimal("0"), Decimal(weight_kg) - t["free_weight_kg"]) * t["per_extra_kg"]
    if floor > 1 and not has_lift:
        fee += t["per_floor_no_lift"] * (floor - 1)
    fee += t["assembly_per_item"] * assembly_items
    return fee.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
