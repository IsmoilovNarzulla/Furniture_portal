from decimal import Decimal
from math import asin, cos, radians, sin, sqrt


def haversine_km(lat1, lon1, lat2, lon2):
    """Yer yuzidagi ikki nuqta orasidagi to'g'ri chiziq masofasi (km)."""
    lat1, lon1, lat2, lon2 = map(lambda v: radians(float(v)), (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return Decimal(str(round(2 * 6371.0088 * asin(sqrt(a)), 2)))
