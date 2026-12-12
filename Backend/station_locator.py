
import math

FIRE_STATIONS = [
    {
        "name": "Fire Station A",
        "latitude": 13.0500,
        "longitude": 80.2500
    },
    {
        "name": "Fire Station B",
        "latitude": 13.1500,
        "longitude": 80.3500
    },
    {
        "name": "Fire Station C",
        "latitude": 13.1000,
        "longitude": 80.2000
    }
]

def calculate_distance(lat1, lon1, lat2, lon2):

    radius = 6371

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return radius * c


def find_nearest_station(latitude, longitude):

    nearest = None
    shortest_distance = float("inf")

    for station in FIRE_STATIONS:

        distance = calculate_distance(
            latitude,
            longitude,
            station["latitude"],
            station["longitude"]
        )

        if distance < shortest_distance:
            shortest_distance = distance
            nearest = station

    return {
        "station": nearest["name"],
        "distance_km": round(shortest_distance, 2)
    }
