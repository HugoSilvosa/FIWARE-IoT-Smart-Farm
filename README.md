# FIWARE IoT Smart Farm - Practical Assignment 4 (XDEI)

## Overview
This repository contains the code for the fourth practical assignment (Práctica 4) of the course "Data Management in Smart Environments" (Xestión de Datos en Entornos Intelixentes - XDEI), part of the Degree in Data Science and Engineering (GCED) at the Universidade da Coruña.

The application is an interactive web interface built using Flask, Plotly, and Folium that serves as a monitoring and control dashboard for a Smart Farm. The system relies on the FIWARE platform using the **NGSI-LD** specification. It monitors a variety of entities, including agricultural machinery (tractors), livestock (cows and pigs), silage feed containers, and environmental sensors (soil and ambient temperature/humidity).

---

## Authors
- **Hugo Silvosa**
- **Sergio Castiñeiras**


---

## Solution Architecture
The project follows the standard FIWARE IoT architecture, migrated to NGSI-LD:

1. **Dashboard Interface (Flask + Plotly + Folium)**: A web dashboard that visualizes farm states. It displays environmental parameters, silage levels, livestock health/behavior metrics, and interactive maps detailing geographical positions and moving paths.
2. **Context Broker (Orion-LD)**: The core component managing the real-time context database using the NGSI-LD standard.
3. **IoT Agent (Ultralight 2.0)**: Acts as the translation bridge between the context broker and IoT sensors/actuators.
4. **QuantumLeap**: Receives context change notifications from Orion-LD and logs them as historical time-series data.
5. **CrateDB**: A distributed SQL database optimized for time-series, which serves as the storage backend for QuantumLeap.

Unlike the previous assignment, which relied on Grafana, this implementation directly queries CrateDB (via SQL using `psycopg` and `pandas`) and QuantumLeap's REST API over HTTP to construct custom Plotly and Folium visualizations on the Flask frontend.

---

## Repository Structure
The repository contains the following files and directories:

*   **`app.py`**: The main Flask server. It exposes the root route `/` and generates Plotly figures and Folium maps by querying both CrateDB and QuantumLeap.
*   **`create_subscriptions.py`**: A script that defines and creates the required NGSI-LD subscriptions in Orion-LD, allowing QuantumLeap to subscribe to and log context changes.
*   **`read_subscriptions.py`**: A helper CLI tool to query Orion-LD and output a table showing all registered subscriptions.
*   **`start_comands.py`**: A script that sends Ultralight 2.0 control signals to the IoT Agent, triggering initial commands on the farm machinery, storage containers, and sensors.
*   **`requirements.txt`**: Specifies all required Python libraries (Flask, pandas, psycopg, folium, plotly, requests, etc.).
*   **`templates/index.html`**: Jinja2 HTML template representing the structure of the Smart Farm dashboard.
*   **`static/site.css`**: Stylesheet definitions for the layout and container scaling.
*   **`static/images/`**: Contains static graphical assets:
    *   `diagrama_entidades.jpg`: UML entity relationship and data model diagram.
    *   `logo_fiware.jpg`: The FIWARE project logo.
*   **`Smart Farm Dashboard.htm`**: Pre-rendered HTML file demonstrating a snapshot of the dashboard.

---

## Data Model (Context Entities)
The context data model describes the state of several entities on the farm, identified by URNs:

### Machinery
*   **Tractor** (`urn:ngsi-ld:Device:tractor<id>`): Tracks tractor operational states (`0: idle`, `7: moving`, `8: sowing`) and geographic coordinates.

### Livestock
*   **Device (Animal)** (`urn:ngsi-ld:Device:cow<id>` and `urn:ngsi-ld:Device:pig<id>`): Tracks animal states (`0: at_rest`, `3: foraging`, `5: drinking`, `6: grazing`), geographic coordinates, and health vitals (`heartRate` in BPM).

### Farm Infrastructure
*   **Silo** (`urn:ngsi-ld:Device:filling<id>` or `FillingLevelSensor`): Tracks filling percentages of feed silos.
*   **TemperatureSensor** (`urn:ngsi-ld:TemperatureSensor<id>`): Measures ambient environmental temperature.
*   **SoilSensor** (`urn:ngsi-ld:SoilSensor<id>`): Measures soil moisture and parameters.

---

## Dashboard Visualizations
The dashboard renders several interactive components:

1. **Silo Level (Filling Sensors)**: Time-series line chart tracking silage inventory level across the farms.
2. **Humidity & Temperature**: Environmental trend lines plotting soil humidity and temperature.
3. **Animal Heart Rate Timeline**: Real-time vitals line chart comparing `cow001` and `pig001`.
4. **Animal Behavior Timeline**: Plots status changes (resting, grazing, drinking, foraging) for cows and pigs.
5. **Map - Latest Animal Locations**: Interactive Folium map showing current locations of all cows (marked in black) and pigs (marked in red).
6. **Map - Animal Movement Tracks**: Dynamic map displaying entire travel lines of cows and pigs, with animated points indicating time-stamped positions via `TimestampedGeoJson`.
7. **Map - Tractor Movement Tracks**: Dynamic map displaying entire travel lines of the tractors, with animated points indicating their fieldwork paths.
8. **Tractor States duration**: Bar chart displaying the average duration of tractor operational states (`idle`, `moving`, `sowing`).
9. **Animal States duration**: Bar chart displaying average times animals spend on specific activities (`at_rest`, `foraging`, `drinking`, `grazing`).
10. **Heart Rate Distribution**: Boxplot highlighting ranges, medians, and outliers of heart rate metrics across different animals.
11. **Filling Level Distribution**: Boxplot highlighting storage volume distribution across silos.

---

## Getting Started

### 1. Run the FIWARE Services
Start your Docker services (Orion-LD Context Broker, IoT Agent Ultralight, QuantumLeap, CrateDB) from the NGSI-LD branch of the FIWARE TimeSeries tutorial:
```bash
# Example command in services folder
docker-compose up -d
```

### 2. Install Dependencies
Ensure you have Python installed, then install the packages:
```bash
pip install -r requirements.txt
```

### 3. Initialize Orion-LD Subscriptions
To start persisting context changes into QuantumLeap and CrateDB, delete old subscriptions and register the new ones:
```bash
python create_subscriptions.py
```
To verify that the subscriptions are active, execute:
```bash
python read_subscriptions.py
```

### 4. Send Commands to Simulated IoT Devices
Simulate farm activity and trigger device data streams by running:
```bash
python start_comands.py
```

### 5. Run the Flask Web Application
Launch the Flask development server:
```bash
python app.py
```
Open your browser and navigate to `http://localhost:5000` to view the interactive Smart Farm Dashboard.
