
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

from datetime import datetime

from sensors import FOREST_ZONES, generate_all_readings
from fire_detection import detect_fire
from alert_system import generate_alert
from database import (
    initialize_database,
    save_reading,
    save_alert,
    get_alert_history,
    get_sensor_history
)
from station_locator import FIRE_STATIONS
from streamlit_autorefresh import st_autorefresh


# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="FloraShield | Forest Command Center",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================================
# PREMIUM DARK DASHBOARD THEME
# ==========================================================

st.markdown("""
<style>

.stApp {
    background: #081610;
    color: #E8F5EC;
}

[data-testid="stHeader"] {
    background: rgba(8, 22, 16, 0.95);
}

[data-testid="stSidebar"] {
    background: #0D2118;
    border-right: 1px solid #244B35;
}

h1 {
    color: #A6F2BB !important;
    font-size: 2.35rem !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #91E8AA !important;
    font-weight: 700 !important;
}

p, label {
    color: #C6DCCF;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #183D2B, #10291D);
    border: 1px solid #326A48;
    border-radius: 17px;
    padding: 20px;
    min-height: 125px;
    box-shadow: 0 5px 20px rgba(0,0,0,0.2);
}

[data-testid="stMetricLabel"] {
    color: #B8DCC3 !important;
}

[data-testid="stMetricValue"] {
    color: #91F0AC !important;
    font-weight: 800 !important;
}

.stButton > button {
    background: linear-gradient(135deg, #16834A, #25A45E);
    color: white;
    border: 1px solid #49C77D;
    border-radius: 10px;
    font-weight: 700;
    min-height: 42px;
}

.stButton > button:hover {
    background: #28A965;
    border-color: #8FF0AC;
}

[data-testid="stDataFrame"] {
    background: #10271C;
    border: 1px solid #28543A;
    border-radius: 13px;
}

[data-testid="stPlotlyChart"] {
    background: #10271C;
    border: 1px solid #28543A;
    border-radius: 15px;
    padding: 8px;
}

[data-testid="stAlert"] {
    border-radius: 12px;
}

hr {
    border-color: #28543A;
}

.small-muted {
    color: #9ABAA5;
    font-size: 0.85rem;
}

.section-card {
    background: #10271C;
    border: 1px solid #28543A;
    border-radius: 15px;
    padding: 18px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

initialize_database()


# ==========================================================
# SESSION STATE
# ==========================================================

defaults = {
    "readings": [],
    "fire_zone": None,
    "consecutive_counts": {},
    "dispatched_zones": set(),
    "last_readings": [],
    "last_update": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ==========================================================
# SIDEBAR
# ==========================================================

st.sidebar.markdown("# 🌲 FloraShield")
st.sidebar.caption("FOREST COMMAND CENTER")
st.sidebar.divider()

st.sidebar.subheader("🔥 Fire Simulation")

selected_zone = st.sidebar.selectbox(
    "Select forest zone",
    list(FOREST_ZONES.keys())
)

if st.sidebar.button(
    "🔥 SIMULATE FIRE",
    use_container_width=True
):
    st.session_state.fire_zone = selected_zone
    st.session_state.consecutive_counts = {}
    st.session_state.dispatched_zones.discard(selected_zone)
    st.sidebar.success(f"Fire scenario activated: {selected_zone}")

if st.sidebar.button(
    "🟢 RESET FIRE SIMULATION",
    use_container_width=True
):
    st.session_state.fire_zone = None
    st.session_state.consecutive_counts = {}
    st.session_state.dispatched_zones.clear()
    st.sidebar.success("Fire simulation reset")

st.sidebar.divider()

st.sidebar.subheader("📡 Monitoring")

auto_refresh = st.sidebar.toggle(
    "Automatic monitoring",
    value=False
)

if auto_refresh:
    st_autorefresh(
        interval=5000,
        key="florashield_refresh"
    )

collect_button = st.sidebar.button(
    "📥 COLLECT SENSOR READINGS",
    use_container_width=True
)

st.sidebar.divider()

st.sidebar.caption("FloraShield | Educational IoT Simulation")
st.sidebar.caption("No real emergency calls are made.")


# ==========================================================
# SENSOR DATA COLLECTION
# ==========================================================

if collect_button or auto_refresh:

    new_readings = generate_all_readings(
        st.session_state.fire_zone
    )

    processed_readings = []

    for reading in new_readings:

        reading = detect_fire(reading)
        zone = reading["zone"]

        save_reading(reading)

        if reading["status"] == "HIGH RISK":

            st.session_state.consecutive_counts[zone] = (
                st.session_state.consecutive_counts.get(zone, 0) + 1
            )

        else:

            st.session_state.consecutive_counts[zone] = 0

            if reading["status"] == "NORMAL":
                st.session_state.dispatched_zones.discard(zone)

        if (
            st.session_state.consecutive_counts[zone] >= 2
            and zone not in st.session_state.dispatched_zones
        ):

            alert = generate_alert(reading)
            save_alert(alert)
            st.session_state.dispatched_zones.add(zone)

        processed_readings.append(reading)

    st.session_state.readings = processed_readings
    st.session_state.last_readings = processed_readings
    st.session_state.last_update = datetime.now().strftime(
        "%d %b %Y, %I:%M:%S %p"
    )


# ==========================================================
# INITIAL SENSOR DATA
# ==========================================================

if not st.session_state.readings:

    initial_readings = generate_all_readings()

    st.session_state.readings = [
        detect_fire(reading)
        for reading in initial_readings
    ]

readings = st.session_state.readings
df = pd.DataFrame(readings)


# ==========================================================
# HEADER
# ==========================================================

header_left, header_right = st.columns([3, 1])

with header_left:
    st.title("🌲 FloraShield")
    st.markdown(
        "### Intelligent Forest Fire Detection & Monitoring"
    )
    st.caption(
        "Real-time environmental simulation • Sensor intelligence • "
        "Emergency monitoring"
    )

with header_right:
    st.markdown(" ")
    st.markdown(" ")
    st.success("● SYSTEM ONLINE")
    st.caption(
        st.session_state.last_update or "Waiting for first collection"
    )

st.divider()


# ==========================================================
# DASHBOARD SUMMARY
# ==========================================================

total_sensors = len(readings)

normal_count = sum(
    r["status"] == "NORMAL" for r in readings
)

warning_count = sum(
    r["status"] == "WARNING" for r in readings
)

high_risk_count = sum(
    r["status"] == "HIGH RISK" for r in readings
)

average_temperature = (
    sum(r["temperature"] for r in readings) / total_sensors
    if total_sensors else 0
)

average_humidity = (
    sum(r["humidity"] for r in readings) / total_sensors
    if total_sensors else 0
)

average_smoke = (
    sum(r["smoke"] for r in readings) / total_sensors
    if total_sensors else 0
)

average_risk = (
    sum(r.get("risk_score", 0) for r in readings) / total_sensors
    if total_sensors else 0
)

risk_percent = max(0, min(100, average_risk))

st.subheader("📊 Forest Overview")

m1, m2, m3, m4 = st.columns(4)

m1.metric("📡 Active Sensors", total_sensors)
m2.metric("🟢 Normal Zones", normal_count)
m3.metric("🟠 Warning Zones", warning_count)
m4.metric("🔴 High Risk Zones", high_risk_count)

st.divider()


# ==========================================================
# FOREST DANGER INDEX
# ==========================================================

st.subheader("🌡️ Forest Danger Index")

fdi_col1, fdi_col2 = st.columns([1.3, 1])

with fdi_col1:

    gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=risk_percent,
            number={
                "suffix": "%",
                "font": {"color": "#E8FFF0", "size": 34}
            },
            title={
                "text": "AVERAGE FOREST RISK",
                "font": {"color": "#A6F2BB", "size": 17}
            },
            gauge={
                "axis": {
                    "range": [0, 100],
                    "tickcolor": "#B9DCC4"
                },
                "bar": {"color": "#51DC83"},
                "bgcolor": "#10271C",
                "bordercolor": "#326A48",
                "steps": [
                    {"range": [0, 35], "color": "#174D30"},
                    {"range": [35, 70], "color": "#805B20"},
                    {"range": [70, 100], "color": "#762B2B"}
                ],
                "threshold": {
                    "line": {"color": "#FFFFFF", "width": 4},
                    "thickness": 0.8,
                    "value": risk_percent
                }
            }
        )
    )

    gauge.update_layout(
        height=280,
        paper_bgcolor="#10271C",
        font={"color": "#E8FFF0"},
        margin=dict(l=25, r=25, t=65, b=15)
    )

    st.plotly_chart(
        gauge,
        use_container_width=True,
        key="fdi_gauge"
    )

with fdi_col2:

    st.markdown("#### Environmental Conditions")

    st.metric("Average Temperature", f"{average_temperature:.1f} °C")
    st.metric("Average Humidity", f"{average_humidity:.1f} %")
    st.metric("Average Smoke Level", f"{average_smoke:.1f}")

    if high_risk_count:
        st.error("High-risk conditions detected. Investigate affected zones.")
    elif warning_count:
        st.warning("Warning conditions detected. Continue monitoring.")
    else:
        st.success("All monitored zones currently show normal conditions.")

st.divider()


# ==========================================================
# SENSOR MONITORING
# ==========================================================

st.subheader("📡 Live Sensor Monitoring")

sensor_display = df[
    [
        "sensor_id",
        "zone",
        "temperature",
        "humidity",
        "smoke",
        "risk_score",
        "status"
    ]
].copy()

sensor_display.columns = [
    "Sensor ID",
    "Forest Zone",
    "Temperature °C",
    "Humidity %",
    "Smoke Level",
    "Risk Score",
    "Status"
]

st.dataframe(
    sensor_display,
    use_container_width=True,
    hide_index=True
)

st.divider()


# ==========================================================
# ENVIRONMENTAL ANALYSIS
# ==========================================================

st.subheader("📈 Environmental Analysis")

chart1, chart2 = st.columns(2)

with chart1:

    temperature_fig = px.bar(
        df,
        x="zone",
        y="temperature",
        color="status",
        title="Temperature by Forest Zone",
        color_discrete_map={
            "NORMAL": "#36D879",
            "WARNING": "#FFB13B",
            "HIGH RISK": "#FF4A4A"
        }
    )

    temperature_fig.update_layout(
        paper_bgcolor="#10271C",
        plot_bgcolor="#10271C",
        font_color="#E8FFF0",
        height=350,
        xaxis_title="Forest Zone",
        yaxis_title="Temperature (°C)"
    )

    st.plotly_chart(
        temperature_fig,
        use_container_width=True,
        key="temperature_chart"
    )

with chart2:

    smoke_fig = px.bar(
        df,
        x="zone",
        y="smoke",
        color="status",
        title="Smoke Concentration by Forest Zone",
        color_discrete_map={
            "NORMAL": "#36D879",
            "WARNING": "#FFB13B",
            "HIGH RISK": "#FF4A4A"
        }
    )

    smoke_fig.update_layout(
        paper_bgcolor="#10271C",
        plot_bgcolor="#10271C",
        font_color="#E8FFF0",
        height=350,
        xaxis_title="Forest Zone",
        yaxis_title="Smoke Level"
    )

    st.plotly_chart(
        smoke_fig,
        use_container_width=True,
        key="smoke_chart"
    )

humidity_fig = px.bar(
    df,
    x="zone",
    y="humidity",
    color="status",
    title="Humidity Monitoring",
    color_discrete_map={
        "NORMAL": "#36D879",
        "WARNING": "#FFB13B",
        "HIGH RISK": "#FF4A4A"
    }
)

humidity_fig.update_layout(
    paper_bgcolor="#10271C",
    plot_bgcolor="#10271C",
    font_color="#E8FFF0",
    height=330,
    xaxis_title="Forest Zone",
    yaxis_title="Humidity (%)"
)

st.plotly_chart(
    humidity_fig,
    use_container_width=True,
    key="humidity_chart"
)

st.divider()


# ==========================================================
# 3D FOREST GEOMETRY HELPERS
# ==========================================================

def add_sphere(fig, cx, cy, cz, radius, color, name=None):

    u = np.linspace(0, 2 * np.pi, 12)
    v = np.linspace(0, np.pi, 9)

    xs = []
    ys = []
    zs = []

    for angle in u:
        for elevation in v:

            xs.append(cx + radius * np.cos(angle) * np.sin(elevation))
            ys.append(cy + radius * np.sin(angle) * np.sin(elevation))
            zs.append(cz + radius * np.cos(elevation))

    faces_i = []
    faces_j = []
    faces_k = []

    v_count = len(v)

    for i in range(len(u) - 1):
        for j in range(v_count - 1):

            a = i * v_count + j
            b = a + v_count
            c = b + 1
            d = a + 1

            faces_i.extend([a, a])
            faces_j.extend([b, d])
            faces_k.extend([d, c])

    fig.add_trace(go.Mesh3d(
        x=xs,
        y=ys,
        z=zs,
        i=faces_i,
        j=faces_j,
        k=faces_k,
        color=color,
        opacity=1,
        name=name or "Tree Canopy",
        showlegend=False,
        hoverinfo="skip"
    ))


def add_tree(fig, x, y, height=1.0, style=0):

    ground = 0.22
    trunk_height = height * 0.48

    # Brown tree trunk
    fig.add_trace(go.Scatter3d(
        x=[x, x],
        y=[y, y],
        z=[ground, ground + trunk_height],
        mode="lines",
        line=dict(color="#85502B", width=9),
        showlegend=False,
        hoverinfo="skip"
    ))

    if style == 0:

        # Rounded leafy canopy
        add_sphere(
            fig,
            x,
            y,
            ground + trunk_height + height * 0.22,
            height * 0.34,
            "#258B3E"
        )

        add_sphere(
            fig,
            x - height * 0.16,
            y,
            ground + trunk_height + height * 0.34,
            height * 0.22,
            "#36A64D"
        )

        add_sphere(
            fig,
            x + height * 0.16,
            y,
            ground + trunk_height + height * 0.34,
            height * 0.22,
            "#1C7834"
        )

    else:

        # Cone-shaped evergreen canopy
        levels = 8
        angles = 16

        xs = []
        ys = []
        zs = []

        for level in range(levels):

            fraction = level / (levels - 1)
            radius = height * 0.35 * (1 - fraction)

            for angle in np.linspace(0, 2 * np.pi, angles, endpoint=False):

                xs.append(x + radius * np.cos(angle))
                ys.append(y + radius * np.sin(angle))
                zs.append(
                    ground + trunk_height + fraction * height * 0.65
                )

        faces_i = []
        faces_j = []
        faces_k = []

        for level in range(levels - 1):
            for angle in range(angles):

                a = level * angles + angle
                b = level * angles + (angle + 1) % angles
                c = (level + 1) * angles + (angle + 1) % angles
                d = (level + 1) * angles + angle

                faces_i.extend([a, a])
                faces_j.extend([b, d])
                faces_k.extend([d, c])

        fig.add_trace(go.Mesh3d(
            x=xs,
            y=ys,
            z=zs,
            i=faces_i,
            j=faces_j,
            k=faces_k,
            color="#23853A",
            opacity=1,
            showlegend=False,
            hoverinfo="skip"
        ))


def add_flame(fig, x, y, height=1.1):

    # Layered, tapered flame geometry
    flame_colors = [
        "#FF2B00",
        "#FF7900",
        "#FFD22B"
    ]

    offsets = [-0.16, 0.0, 0.13]
    heights = [height * 0.8, height, height * 0.58]
    radii = [0.19, 0.16, 0.11]

    for offset, flame_height, radius, color in zip(
        offsets, heights, radii, flame_colors
    ):

        cx = x + offset
        base_z = 0.28
        tip_z = base_z + flame_height

        angles = np.linspace(0, 2 * np.pi, 10, endpoint=False)

        xs = [cx + radius * np.cos(a) for a in angles]
        ys = [y + radius * np.sin(a) for a in angles]
        zs = [base_z] * len(angles)

        xs.append(cx)
        ys.append(y)
        zs.append(tip_z)

        center_index = len(angles)

        fi = []
        fj = []
        fk = []

        for index in range(len(angles)):
            next_index = (index + 1) % len(angles)
            fi.append(index)
            fj.append(next_index)
            fk.append(center_index)

        fig.add_trace(go.Mesh3d(
            x=xs,
            y=ys,
            z=zs,
            i=fi,
            j=fj,
            k=fk,
            color=color,
            opacity=0.95,
            flatshading=True,
            showlegend=False,
            hoverinfo="skip"
        ))


# ==========================================================
# 3D FOREST COMMAND CENTER
# ==========================================================

st.subheader("🌲 Interactive 3D Forest Environment")

st.caption(
    "Rotate, zoom and explore the simulated forest monitoring network."
)

forest_fig = go.Figure()

# Flat forest ground
gx = list(range(11))
gy = list(range(11))

gz = [
    [0.12 for _ in gx]
    for _ in gy
]

forest_fig.add_trace(go.Surface(
    x=gx,
    y=gy,
    z=gz,
    colorscale=[
        [0, "#194B29"],
        [1, "#347A3C"]
    ],
    showscale=False,
    opacity=1,
    name="Forest Ground",
    hoverinfo="skip"
))

# Forest boundary
forest_fig.add_trace(go.Scatter3d(
    x=[1, 9, 9, 1, 1],
    y=[1, 1, 9, 9, 1],
    z=[0.28] * 5,
    mode="lines",
    line=dict(color="#C8F7A8", width=8),
    name="Forest Boundary",
    hoverinfo="skip"
))

# Forest trees
tree_positions = [
    (1.7, 2.0, 1.2, 0),
    (2.1, 7.9, 1.3, 1),
    (3.7, 2.0, 1.1, 1),
    (4.2, 8.0, 1.4, 0),
    (5.5, 2.0, 1.4, 0),
    (6.6, 8.0, 1.2, 1),
    (7.7, 2.0, 1.3, 1),
    (8.3, 7.8, 1.4, 0),
    (1.8, 5.5, 0.9, 0),
    (8.2, 5.5, 1.0, 1),
    (2.4, 3.0, 0.9, 0),
    (7.6, 6.8, 0.9, 0)
]

for tx, ty, height, style in tree_positions:
    add_tree(forest_fig, tx, ty, height, style)

# Sensor locations in a 3 x 2 layout
sensor_x = [3, 5, 7, 3, 5, 7]
sensor_y = [4, 4, 4, 6.5, 6.5, 6.5]

status_colors = {
    "NORMAL": "#35E875",
    "WARNING": "#FFAA22",
    "HIGH RISK": "#FF3030"
}

for index, reading in enumerate(readings):

    sx = sensor_x[index]
    sy = sensor_y[index]
    status = reading["status"]

    sensor_color = status_colors.get(status, "#35E875")

    # Sensor pole
    forest_fig.add_trace(go.Scatter3d(
        x=[sx, sx],
        y=[sy, sy],
        z=[0.25, 1.35],
        mode="lines",
        line=dict(color="#B7C8B9", width=7),
        showlegend=False,
        hoverinfo="skip"
    ))

    # Sensor light
    forest_fig.add_trace(go.Scatter3d(
        x=[sx],
        y=[sy],
        z=[1.45],
        mode="markers+text",
        marker=dict(
            size=10,
            color=sensor_color,
            line=dict(color="white", width=2)
        ),
        text=[reading["sensor_id"]],
        textposition="top center",
        name=reading["zone"],
        customdata=[[
            reading["temperature"],
            reading["humidity"],
            reading["smoke"],
            status
        ]],
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Temperature: %{customdata[0]} °C<br>"
            "Humidity: %{customdata[1]} %<br>"
            "Smoke: %{customdata[2]}<br>"
            "Status: %{customdata[3]}"
            "<extra></extra>"
        )
    ))

    # Visible fire at affected high-risk sensor
    if status == "HIGH RISK":

        add_flame(
            forest_fig,
            sx,
            sy,
            height=1.15
        )

# Forest office outside forest boundary
forest_fig.add_trace(go.Scatter3d(
    x=[0.0],
    y=[5],
    z=[0.75],
    mode="markers+text",
    marker=dict(
        size=15,
        color="#39C9FF",
        symbol="square"
    ),
    text=["FOREST OFFICE"],
    textposition="top center",
    name="Forest Office"
))

# Fire stations outside forest
station_positions = [
    (10, 2),
    (10, 5),
    (10, 8)
]

for station, position in zip(FIRE_STATIONS, station_positions):

    forest_fig.add_trace(go.Scatter3d(
        x=[position[0]],
        y=[position[1]],
        z=[0.75],
        mode="markers+text",
        marker=dict(
            size=12,
            color="#FF983E",
            symbol="diamond"
        ),
        text=[station["name"]],
        textposition="top center",
        name=station["name"]
    ))

forest_fig.update_layout(
    height=760,
    margin=dict(l=0, r=0, t=15, b=0),
    paper_bgcolor="#10271C",
    font=dict(color="#E8FFF0"),
    scene=dict(
        bgcolor="#10271C",
        xaxis=dict(
            visible=False,
            range=[-1, 11]
        ),
        yaxis=dict(
            visible=False,
            range=[0, 10]
        ),
        zaxis=dict(
            visible=False,
            range=[0, 3]
        ),
        aspectmode="manual",
        aspectratio=dict(x=1.25, y=1, z=0.55),
        camera=dict(
            eye=dict(x=1.6, y=1.6, z=1.25)
        )
    ),
    legend=dict(
        bgcolor="rgba(8,22,16,0.75)",
        font=dict(color="#E8FFF0")
    )
)

st.plotly_chart(
    forest_fig,
    use_container_width=True,
    key="forest_3d_map"
)

st.caption(
    "Green = Normal | Orange = Warning | Red = High Risk | "
    "Fire shapes indicate simulated high-risk conditions."
)

st.divider()


# ==========================================================
# INCIDENT TIMELINE AND ALERT CENTER
# ==========================================================

st.subheader("🚨 Incident Timeline & Emergency Center")

alert_history = get_alert_history()

if not alert_history.empty:

    st.error(
        f"Total simulated emergency alerts: {len(alert_history)}"
    )

    st.dataframe(
        alert_history,
        use_container_width=True,
        hide_index=True
    )

    latest = alert_history.iloc[0]

    st.warning(
        f"""
**LATEST SIMULATED DISPATCH**

- Forest Zone: {latest['zone']}
- Sensor: {latest['sensor_id']}
- Temperature: {latest['temperature']} °C
- Nearest Station: {latest['station']}
- Approximate Distance: {latest['distance_km']} km
- Message: {latest['message']}
"""
    )

else:

    st.success("No emergency alerts have been recorded yet.")

st.divider()


# ==========================================================
# SENSOR HISTORY
# ==========================================================

st.subheader("📁 Historical Sensor Records")

history = get_sensor_history()

if not history.empty:

    st.dataframe(
        history.head(100),
        use_container_width=True,
        hide_index=True
    )

    # Historical trend charts when the required columns exist
    if "timestamp" in history.columns:

        history = history.copy()
        history["timestamp"] = pd.to_datetime(
            history["timestamp"],
            errors="coerce"
        )

        history = history.dropna(subset=["timestamp"])

        trend_columns = [
            column for column in [
                "temperature",
                "humidity",
                "smoke"
            ]
            if column in history.columns
        ]

        if trend_columns:

            st.subheader("📈 Historical Environmental Trends")

            trend_fig = px.line(
                history.sort_values("timestamp"),
                x="timestamp",
                y=trend_columns,
                color_discrete_sequence=[
                    "#FFB13B",
                    "#39D987",
                    "#FF5757"
                ],
                title="Historical Sensor Readings"
            )

            trend_fig.update_layout(
                paper_bgcolor="#10271C",
                plot_bgcolor="#10271C",
                font_color="#E8FFF0",
                height=380
            )

            st.plotly_chart(
                trend_fig,
                use_container_width=True,
                key="historical_trends"
            )

else:

    st.info(
        "Sensor history will appear after collecting readings."
    )


# ==========================================================
# FOOTER
# ==========================================================

st.divider()

footer1, footer2 = st.columns(2)

with footer1:
    st.caption("🌲 FloraShield | Forest Command Center")

with footer2:
    st.caption(
        "Educational IoT Simulation Only • No real emergency dispatch"
    )
