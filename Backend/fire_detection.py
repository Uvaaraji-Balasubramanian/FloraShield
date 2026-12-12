
# Demonstration thresholds.
# These are not validated real-world fire thresholds.

def detect_fire(reading):

    temperature = reading["temperature"]
    humidity = reading["humidity"]
    smoke = reading["smoke"]

    score = 0

    # Temperature analysis
    if temperature >= 60:
        score += 3
    elif temperature >= 45:
        score += 2

    # Humidity analysis
    if humidity <= 25:
        score += 1

    # Smoke analysis
    if smoke >= 60:
        score += 3
    elif smoke >= 35:
        score += 2

    if score >= 5:
        status = "HIGH RISK"
    elif score >= 3:
        status = "WARNING"
    else:
        status = "NORMAL"

    reading["risk_score"] = score
    reading["status"] = status

    return reading
