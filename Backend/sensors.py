
import random
from datetime import datetime

# Sample forest zones
FOREST_ZONES = {
    "Zone 1": {"lat": 13.0827, "lon": 80.2707},
    "Zone 2": {"lat": 13.0927, "lon": 80.2807},
    "Zone 3": {"lat": 13.1027, "lon": 80.2907},
    "Zone 4": {"lat": 13.1127, "lon": 80.3007},
    "Zone 5": {"lat": 13.1227, "lon": 80.3107},
    "Zone 6": {"lat": 13.1327, "lon": 80.3207},
}

def generate_sensor_readings(zone, fire_mode=False):

    temperature = round(random.uniform(25, 38), 2)
    humidity = round(random.uniform(40, 80), 2)
    smoke = round(random.uniform(0, 15), 2)

    # Simulate abnormal fire conditions
    if fire_mode:
        temperature = round(random.uniform(65, 90), 2)
        humidity = round(random.uniform(10, 25), 2)
        smoke = round(random.uniform(65, 100), 2)

    return {
        "zone": zone,
        "sensor_id": f"FS-{list(FOREST_ZONES).index(zone) + 1:03}",
        "temperature": temperature,
        "humidity": humidity,
        "smoke": smoke,
        "latitude": FOREST_ZONES[zone]["lat"],
        "longitude": FOREST_ZONES[zone]["lon"],
        "timestamp": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    }

def generate_all_readings(fire_zone=None):

    readings = []

    for zone in FOREST_ZONES:

        fire_mode = zone == fire_zone

        readings.append(
            generate_sensor_readings(zone, fire_mode)
        )

    return readings
