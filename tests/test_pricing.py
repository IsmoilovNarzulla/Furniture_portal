from decimal import Decimal

from apps.delivery.pricing import calc_delivery_fee


def test_thesis_example_264000():
    # diplom ishidagi misol: 12 km, 180 kg, 4-qavat, lift yo'q, 3 ta yig'ish
    assert calc_delivery_fee(12, Decimal("180"), 4, False, 3) == Decimal("264000")


def test_no_floor_surcharge_with_lift():
    assert calc_delivery_fee(5, Decimal("40"), 9, True, 0) == Decimal("42500")


def test_no_surcharge_on_first_floor_and_no_weight_surcharge_under_limit():
    assert calc_delivery_fee(0, Decimal("50"), 1, False, 0) == Decimal("30000")


def test_custom_tariff_is_used():
    t = {"base": Decimal("1000"), "per_km": Decimal("10"), "free_weight_kg": Decimal("0"), "per_extra_kg": Decimal("1"),
         "per_floor_no_lift": Decimal("0"), "assembly_per_item": Decimal("0")}
    assert calc_delivery_fee(10, Decimal("20"), 1, True, 0, t) == Decimal("1120")


def test_rounding_to_whole_som():
    assert calc_delivery_fee(Decimal("1.1"), Decimal("50"), 1, True, 0) == Decimal("32750")
