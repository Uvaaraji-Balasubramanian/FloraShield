
from datetime import datetime
from station_locator import find_nearest_station


def generate_alert(reading):

    station = find_nearest_station(
        reading["latitude"],
        reading["longitude"]
    )

    alert = {
        "time": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "zone": reading["zone"],
        "sensor_id": reading["sensor_id"],
        "temperature": reading["temperature"],
        "humidity": reading["humidity"],
        "smoke": reading["smoke"],
        "risk_score": reading["risk_score"],
        "station": station["station"],
        "distance_km": station["distance_km"],
        "message": "SIMULATED DISPATCH ALERT"
    }

    return alert
