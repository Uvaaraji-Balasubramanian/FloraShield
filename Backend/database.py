
import sqlite3
import json

DB_NAME = "florashield.db"


def initialize_database():

    connection = sqlite3.connect(DB_NAME)

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensor_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            zone TEXT,
            temperature REAL,
            humidity REAL,
            smoke REAL,
            risk_score INTEGER,
            status TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            zone TEXT,
            sensor_id TEXT,
            temperature REAL,
            humidity REAL,
            smoke REAL,
            risk_score INTEGER,
            station TEXT,
            distance_km REAL,
            message TEXT
        )
    """)

    connection.commit()
    connection.close()


def save_reading(reading):

    connection = sqlite3.connect(DB_NAME)

    connection.execute("""
        INSERT INTO sensor_readings
        (timestamp, zone, temperature, humidity,
         smoke, risk_score, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        reading["timestamp"],
        reading["zone"],
        reading["temperature"],
        reading["humidity"],
        reading["smoke"],
        reading["risk_score"],
        reading["status"]
    ))

    connection.commit()
    connection.close()


def save_alert(alert):

    connection = sqlite3.connect(DB_NAME)

    connection.execute("""
        INSERT INTO alerts
        (timestamp, zone, sensor_id, temperature,
         humidity, smoke, risk_score, station,
         distance_km, message)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        alert["time"],
        alert["zone"],
        alert["sensor_id"],
        alert["temperature"],
        alert["humidity"],
        alert["smoke"],
        alert["risk_score"],
        alert["station"],
        alert["distance_km"],
        alert["message"]
    ))

    connection.commit()
    connection.close()


def get_alert_history():

    connection = sqlite3.connect(DB_NAME)

    import pandas as pd

    data = pd.read_sql_query(
        "SELECT * FROM alerts ORDER BY id DESC",
        connection
    )

    connection.close()

    return data


def get_sensor_history():

    connection = sqlite3.connect(DB_NAME)

    import pandas as pd

    data = pd.read_sql_query(
        "SELECT * FROM sensor_readings ORDER BY id DESC",
        connection
    )

    connection.close()

    return data
