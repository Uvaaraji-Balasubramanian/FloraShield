
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from datetime import datetime
import sys

# Make the backend folder available for Python imports
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent

sys.path.insert(0, str(BASE_DIR))

from sensors import generate_all_readings
from fire_detection import detect_fire

app = FastAPI(title="FloraShield API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve the frontend
FRONTEND_DIR = PROJECT_DIR / "Frontend"



fire_zone = None
latest_readings = []
consecutive_counts = {}
dispatched_zones = set()


@app.get("/api/status")
def get_status():
    return {
        "project": "FloraShield",
        "status": "online",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/readings")
def get_readings():
    global latest_readings

    raw_readings = generate_all_readings(fire_zone)
    processed_readings = []

    for reading in raw_readings:
        result = detect_fire(reading)
        processed_readings.append(result)

        zone = result["zone"]

        if result["status"] == "HIGH RISK":
            consecutive_counts[zone] = (
                consecutive_counts.get(zone, 0) + 1
            )
        else:
            consecutive_counts[zone] = 0
            dispatched_zones.discard(zone)

        if consecutive_counts[zone] >= 2:
            dispatched_zones.add(zone)

    latest_readings = processed_readings

    return {
        "readings": latest_readings,
        "dispatched_zones": list(dispatched_zones),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/simulate-fire/{zone}")
def simulate_fire(zone: str):
    global fire_zone

    valid_zones = [f"Zone {i}" for i in range(1, 7)]

    if zone not in valid_zones:
        return {"error": "Invalid forest zone"}

    fire_zone = zone
    consecutive_counts.clear()
    dispatched_zones.clear()

    return {
        "message": f"Fire simulation activated in {zone}",
        "fire_zone": fire_zone
    }


@app.post("/api/reset")
def reset_simulation():
    global fire_zone, latest_readings

    fire_zone = None
    latest_readings = []
    consecutive_counts.clear()
    dispatched_zones.clear()

    return {"message": "Simulation reset successfully"}
@app.post("/api/reset")
def reset_simulation():
    global fire_zone, latest_readings

    fire_zone = None
    latest_readings = []
    consecutive_counts.clear()
    dispatched_zones.clear()

    return {"message": "Simulation reset successfully"}


# Keep this as the LAST route registration in server.py
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")