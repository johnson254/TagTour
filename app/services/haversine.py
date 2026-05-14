"""Haversine formula for calculating GPS distance between two coordinates."""

import math

# Earth radius in meters
EARTH_RADIUS_M = 6_371_000


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """
    Calculate the great-circle distance between two GPS points using the Haversine formula.

    Args:
        lat1: Latitude of point 1 (degrees).
        lng1: Longitude of point 1 (degrees).
        lat2: Latitude of point 2 (degrees).
        lng2: Longitude of point 2 (degrees).

    Returns:
        Distance in meters.
    """
    lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_M * c
