# -----------------------------------------------------------------------------
#
#  XDEI – FIWARE IoT Smart Farm
#
#  Hugo Silvosa - Sergio Castiñeiras
#
#  Last modified: 01 / 06 / 2025
#
# -----------------------------------------------------------------------------

from flask import Flask, render_template
import pandas as pd
import psycopg
import requests
import json
import plotly
import plotly.express as px
import folium
from folium.plugins import TimestampedGeoJson, HeatMap
import io
import plotly.graph_objs as go
from datetime import datetime


COORDS = [52.483115, 13.374100] # Berlin 
app = Flask(__name__)



import psycopg

def get_crate_connection():
    try:
        # Intentar conexión con puerto 5432
        return psycopg.connect(
            host="localhost",
            port=5432,
            dbname="mtopeniot",
            user="crate",
            password="",
            sslmode="disable"
        )
    except psycopg.OperationalError as e:
        ### Por configuración tengo a PostgreSQL en el puerto 5432, así que
        ### fue más cómodo cambiar aquí el puerto que el de PostegreSQL.
        ### (A nivel de implementación no cambia nada, solo el puerto con CrateDB) 
        print("Conexion with port 5432 failed. Trying with 15432...")
        try:
            
            return psycopg.connect(
                host="localhost",
                port=15432,
                dbname="mtopeniot",
                user="crate",
                password="",
                sslmode="disable"
            )
        except psycopg.OperationalError as e2:
            print("Failed connection in both ports: 5432 and 15432.")
            raise e2 

# Uso:
CRATE_CONN = get_crate_connection()





def query_cratedb(sql):
    """
    Función para las querys con CrateDB
    """
    try:
        return pd.read_sql_query(sql, CRATE_CONN)
    except Exception as e:
        print(f"SQL ERROR:\n{sql}\n→ {e}")
        return pd.DataFrame()

#####################
### Aplicación:
#####################
@app.route("/")
def index():

    # Graficos y mapas
    graphs, insights = [], []
    iframe_map1, iframe_map2, iframe_map3 = "", "", ""

    # Grafico 1: Niveles de filling
    def figura1():
        df = query_cratedb('SELECT "time_index", "entity_id", "filling" FROM etfillinglevelsensor ORDER BY "time_index"')
        if df.empty:
            return None
        
        df["farm"] = df["entity_id"].str.extract(r"(\d+)$")
        fig = go.Figure()
        
        for farm in df['farm'].unique():
            df_farm = df[df['farm'] == farm]
            fig.add_trace(go.Scatter(
                x=df_farm['time_index'].tolist(),
                y=df_farm['filling'].tolist(),
                name=f"Farm {farm}",
                mode='lines'
            ))
        
        fig.update_layout(title="Nivel de Silo (Filling Sensors)")
        return fig

    # Gráfico 2: Humedad + Temperatura
    def figura2():
        hum = query_cratedb('SELECT "time_index", "entity_id", "humidity" FROM etsoilsensor ORDER BY "time_index"')
        temp = query_cratedb('SELECT "time_index", "entity_id", "temperature" FROM ettemperaturesensor ORDER BY "time_index"')
        
        if hum.empty and temp.empty:
            return None
        
        fig = go.Figure()
        
        if not hum.empty:
            hum["farm"] = hum["entity_id"].str.extract(r"(\d+)$")
            for farm in hum['farm'].unique():
                df_farm = hum[hum['farm'] == farm]
                fig.add_trace(go.Scatter(
                    x=df_farm['time_index'].tolist(),
                    y=df_farm['humidity'].tolist(),
                    name=f"Humedad Farm {farm}",
                    mode='lines'
                ))
        
        if not temp.empty:
            temp["farm"] = temp["entity_id"].str.extract(r"(\d+)$")
            for farm in temp['farm'].unique():
                df_farm = temp[temp['farm'] == farm]
                fig.add_trace(go.Scatter(
                    x=df_farm['time_index'].tolist(),
                    y=df_farm['temperature'].tolist(),
                    name=f"Temp Farm {farm}",
                    mode='lines',
                    line=dict(dash='dot')
                ))
        
        fig.update_layout(
                title="Humedad y Temperatura",
                annotations=[
                    dict(
                        text="La temperatura necesita activarse manualmente en http://localhost:3000/device/monitor",
                        xref="paper",
                        yref="paper",
                        x=0,
                        y=1.15,
                        showarrow=False,
                        font=dict(size=12, color="gray"),
                        align="left"
                    )
                ]
            )
        return fig



    # Grafico 3: HeartRate animales 1
    def figura3():
        HEADERS = {"fiware-service": "openiot"}
        entidades = {
            "cow001": "Vaca 1",
            "pig001": "Cerdo 1"
        }

        fig = go.Figure()

        for entity_id, label in entidades.items():
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{entity_id}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                timestamps = res.get("index", [])
                atributos = res.get("attributes", [])
                heart_data = next(attr for attr in atributos if attr["attrName"] == "heartRate")
                values = heart_data["values"]
                
                fig.add_trace(go.Scatter(
                    x=timestamps,
                    y=values,
                    mode='lines+markers',
                    name=label
                ))
            except Exception as e:
                print(f"Error con {entity_id}: {e}")

        fig.update_layout(
            title="Evolución del HeartRate de la vaca y cerdo",
            xaxis_title="Tiempo",
            yaxis_title="Heart Rate (BPM)",
            legend_title="Animal",
            margin=dict(l=40, r=40, t=40, b=40)
        )
        
        return fig



    # Gráfico 4: Estado aniamles 1
    def figura4():
        df = query_cratedb("""
            SELECT "time_index", "entity_id", "status" 
            FROM etdevice 
            WHERE "entity_id" IN ('urn:ngsi-ld:Device:cow001', 'urn:ngsi-ld:Device:pig001')
            ORDER BY "time_index"
        """)
        if df.empty:
            return None
        

        df["status_val"] = df["status"].astype("category")
        df["animal"] = df["entity_id"].apply(lambda x: "Vaca" if "cow" in x else "Cerdo")

        estado_labels = {
        0: "At Rest",
        5: "Drinking",
        3: "Foraging",
        6: "Grazing"
    }


        fig = go.Figure()
        
        for animal in df['animal'].unique():
            df_animal = df[df['animal'] == animal]
            fig.add_trace(go.Scatter(
                x=df_animal['time_index'].tolist(),
                y=df_animal['status_val'].tolist(),
                name=animal,
                mode='lines+markers'
            ))

        fig.update_layout(
            title="Estado Vaca vs Cerdo",
            yaxis=dict(
                title="Estado",
                tickmode="array",
                tickvals=[0, 3, 5, 6],
                ticktext=[estado_labels[i] for i in [0, 3, 5, 6]]
            )
        )
        return fig
    
    # Grafico 5: Mapa con última localización de vacas y cerdos
    def last_animals():
        mapa = folium.Map(location=[COORDS[0], COORDS[1]], zoom_start=12)

        # IDs por granja
        vacas = [f"cow00{i}" for i in range(1, 5)]
        cerdos = [f"pig00{i}" for i in range(1, 5)]

        HEADERS = {"fiware-service": "openiot"}

        # Poner las vacas (negro)
        for vaca in vacas:
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{vaca}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                loc_attr = next(attr for attr in res['attributes'] if attr['attrName'] == 'location')
                ultimo = loc_attr['values'][-1]
                latlon = [ultimo['coordinates'][1], ultimo['coordinates'][0]]
                folium.Marker(
                    location=latlon,
                    popup=f"Vaca {vaca}",
                    icon=folium.Icon(color="black", icon="info-sign")
                ).add_to(mapa)
            except Exception as e:
                print(f"Error con {vaca}: {e}")

        # Poner los cerdos (rojo)
        for cerdo in cerdos:
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{cerdo}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                loc_attr = next(attr for attr in res['attributes'] if attr['attrName'] == 'location')
                ultimo = loc_attr['values'][-1]
                latlon = [ultimo['coordinates'][1], ultimo['coordinates'][0]]
                folium.Marker(
                    location=latlon,
                    popup=f"Cerdo {cerdo}",
                    icon=folium.Icon(color="red", icon="info-sign")
                ).add_to(mapa)
            except Exception as e:
                print(f"Error con {cerdo}: {e}")

        return mapa._repr_html_()


    # Grafico 6: Mapa movimiento animales
    def animals_travel():
        HEADERS = {"fiware-service": "openiot"}

        # Cada animal con su color propio
        ids = {
            "cow001": "black",
            "cow002": "dimgray",
            "cow003": "gray",
            "cow004": "darkgray",
            "pig001": "red",
            "pig002": "darkred",
            "pig003": "firebrick",
            "pig004": "orangered"
        }

        features = []
        m = folium.Map(location=[COORDS[0], COORDS[1]], zoom_start=12)

        for entity_id, color in ids.items():
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{entity_id}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                index = res.get("index", [])
                location_attr = next(attr for attr in res["attributes"] if attr["attrName"] == "location")
                coords = location_attr["values"]

                # Convertir coordenadas para la línea
                path = [[point["coordinates"][1], point["coordinates"][0]] for point in coords]
                if path:
                    folium.PolyLine(path, color=color, weight=3, opacity=0.5).add_to(m)

                # Agregar puntos temporales
                for i in range(min(len(index), len(coords))):
                    point = coords[i]
                    timestamp = index[i]

                    features.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": point["coordinates"]
                        },
                        "properties": {
                            "time": timestamp,
                            "popup": entity_id,
                            "icon": "circle",
                            "iconstyle": {
                                "fillColor": color,
                                "fillOpacity": 0.8,
                                "stroke": "true",
                                "radius": 3,
                                "color": color
                            }
                        }
                    })

            except Exception as e:
                print(f"Error con {entity_id}: {e}")

        TimestampedGeoJson(
            {
                "type": "FeatureCollection",
                "features": features,
            },
            period="PT15S",
            add_last_point=True,
            transition_time=200,
            auto_play=True,
            loop=True,
            loop_button=True,
            time_slider_drag_update=True,
            date_options="YYYY-MM-DD HH:mm:ss"
        ).add_to(m)

        return m._repr_html_()



####################################
### INSIGHT ### GRAFICAS PROPIAS
####################################
# # Grafico 7: Mapa con la trazada del tractor  
    def tractor_travel():
        """
        Devuelve el HTML de un mapa con líneas fijas por tractor
        y puntos animados con TimestampedGeoJson.
        """
        BASE_URL = "http://localhost:8668/v2/entities/"
        HEADERS = {"fiware-service": "openiot"}
        tractores = {
            "tractor001": "red",
            "tractor002": "blue",
            "tractor003": "green",
            "tractor004": "purple"
        }

        centro_granja = [COORDS[0], COORDS[1]]
        m = folium.Map(location=centro_granja, zoom_start=12)
        features = []

        for tractor_id, color in tractores.items():
            entity_id = f"urn:ngsi-ld:Device:{tractor_id}"
            url = BASE_URL + entity_id
            try:
                response = requests.get(url, headers=HEADERS)
                response.raise_for_status()
                data = response.json()

                # Extraer trayectoria
                location_attr = next(attr for attr in data['attributes'] if attr['attrName'] == 'location')
                coordinates = location_attr['values']
                index = data.get("index", [])

                path = [[coord['coordinates'][1], coord['coordinates'][0]] for coord in coordinates]
                if path:
                    # Línea fija del recorrido completo
                    folium.PolyLine(path, color=color, weight=4, opacity=0.5).add_to(m)

                # Puntos animados
                for i in range(min(len(coordinates), len(index))):
                    coord = coordinates[i]['coordinates']
                    timestamp = index[i]

                    features.append({
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": coord
                        },
                        "properties": {
                            "time": timestamp,
                            "popup": tractor_id,
                            "icon": "circle",
                            "iconstyle": {
                                "fillColor": color,
                                "fillOpacity": 0.9,
                                "stroke": "true",
                                "radius": 3,
                                "color": color
                            }
                        }
                    })

            except Exception as e:
                print(f"Error con {tractor_id}: {e}")

        TimestampedGeoJson(
            {
                "type": "FeatureCollection",
                "features": features,
            },
            period="PT30S",
            add_last_point=True,
            transition_time=200,
            auto_play=True,
            loop=True,
            loop_button=True,
            time_slider_drag_update=True,
            date_options="YYYY-MM-DD HH:mm:ss"
        ).add_to(m)

        return m._repr_html_()


    


    # Grafico 8: Estado de los tractores
    def figura_estado_tractores():


        HEADERS = {"fiware-service": "openiot"}
        TRACTORES = [f"tractor00{i}" for i in range(1, 5)]
        ESTADOS = {0: "idle", 7: "moving", 8: "sowing"}

        registros = []

        for tractor in TRACTORES:
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{tractor}"
            res = requests.get(url, headers=HEADERS).json()

            timestamps = res.get("index", [])
            try:
                status_attr = next(attr for attr in res["attributes"] if attr["attrName"] == "status")
            except StopIteration:
                continue

            estados = status_attr["values"]

            for i in range(1, len(timestamps)):
                t0 = datetime.fromisoformat(timestamps[i - 1].replace("Z", "+00:00"))
                t1 = datetime.fromisoformat(timestamps[i].replace("Z", "+00:00"))
                duracion = (t1 - t0).total_seconds()
                estado = estados[i - 1]
                registros.append({
                    "tractor": tractor,
                    "estado": ESTADOS.get(estado, str(estado)),
                    "duracion": duracion
                })

        df = pd.DataFrame(registros)

        if df.empty:
            print("No hay datos para mostrar en el gráfico de tractores.")
            return None

        df_grouped = df.groupby(["tractor", "estado"])["duracion"].mean().reset_index()

        fig = go.Figure()
        
        for estado in df_grouped['estado'].unique():
            df_estado = df_grouped[df_grouped['estado'] == estado]
            fig.add_trace(go.Bar(
                x=df_estado['tractor'],
                y=df_estado['duracion'].tolist(),  # Convertir explícitamente a lista
                name=estado
            
            ))
        
        fig.update_layout(
            barmode='group',
            xaxis_title='Tractor',
            yaxis_title='Duración promedio (s)',
            title='Media de tiempo por Estados de tractores'
        )
        return fig
            
    




    # Grafico 9: Estados de los animales
    def figura_estado_animales():
        

        HEADERS = {"fiware-service": "openiot"}
        
        # Animales esperados
        ANIMALES = [f"cow00{i}" for i in range(1, 5)] + [f"pig00{i}" for i in range(1, 5)]

        status_labels = {
            0: "at_rest",
            3: "foraging",
            5: "drinking",
            6: "grazing"
        }

        registros = []

        for entity_id in ANIMALES:
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{entity_id}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                atributos = res.get("attributes", [])
                status_data = next(attr for attr in atributos if attr["attrName"] == "status")

                estados = status_data["values"]
                timestamps = res.get("index", [])


                for i in range(1, len(timestamps)):
                    t0 = datetime.fromisoformat(timestamps[i - 1].replace("Z", "+00:00"))
                    t1 = datetime.fromisoformat(timestamps[i].replace("Z", "+00:00"))
                    duracion = (t1 - t0).total_seconds()
                    estado = estados[i - 1]

                    # Lógica condicional por tipo de animal
                    if entity_id.startswith("cow") and estado == 6:
                        estado_nombre = "grazing"
                    elif entity_id.startswith("pig") and estado == 3:
                        estado_nombre = "foraging"
                    else:
                        estado_nombre = status_labels.get(estado, f"Estado {estado}")

                    registros.append({
                        "animal": entity_id,
                        "estado": estado_nombre,
                        "duracion": duracion
                    })

            except Exception as e:
                print(f"Error con {entity_id}: {e}")

        df = pd.DataFrame(registros)

        if df.empty:
            print("No hay datos para mostrar en el gráfico de animales.")
            return None

        
        df_grouped = df.groupby(["animal", "estado"])["duracion"].mean().reset_index()

        
        df_grouped["duracion"] = pd.to_numeric(df_grouped["duracion"], errors="coerce")

        fig = go.Figure()
        
        for estado in df_grouped['estado'].unique():
            df_estado = df_grouped[df_grouped['estado'] == estado]
            fig.add_trace(go.Bar(
                x=df_estado['animal'].tolist(),
                y=df_estado['duracion'].tolist(),
                name=estado,
                text=df_estado['duracion'].round(2).tolist(),
                textposition='auto'
            ))
        
        fig.update_layout(
            barmode='group',
            xaxis_title='Animal',
            yaxis_title='Duración promedio (s)',
            title='Media de tiempo Estados de animales'
        )
        
        return fig

    # Grafico 9: Estadistiaas heartbeat animales
    def figura_media_hr_animales(): 
        HEADERS = {"fiware-service": "openiot"}
        ids = {
            "cow001": "Vaca 1",
            "cow002": "Vaca 2",
            "cow003": "Vaca 3",
            "cow004": "Vaca 4",
            "pig001": "Cerdo 1",
            "pig002": "Cerdo 2", 
            "pig003": "Cerdo 3",
            "pig004": "Cerdo 4"
        }   

        data = []

        for entity_id, label in ids.items():
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{entity_id}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                atributos = res.get("attributes", [])
                hr_data = next(attr for attr in atributos if attr["attrName"] == "heartRate")
                values = hr_data["values"]
                for v in values:
                    data.append({"animal": label, "heartRate": v})
            except Exception as e:
                print(f"Error con {entity_id}: {e}")

        df = pd.DataFrame(data)

        fig = go.Figure()

        for animal in df['animal'].unique():
            hr_vals = df[df['animal'] == animal]['heartRate'].tolist()
            fig.add_trace(go.Box(
                y=hr_vals,
                name=animal,
                boxpoints='outliers',
                jitter=0.4,
                pointpos=0
            ))

        fig.update_layout(
            title="Distribución del Heart Rate por animal",
            yaxis_title="Heart Rate (latidos/min)",
            xaxis_title="Animal",
            boxmode='group'
        )

        return fig





    # Grafico 10: Estadisticas filling
    def figura_filling():
        HEADERS = {"fiware-service": "openiot"}
        sensores = ["filling001", "filling002", "filling003", "filling004"]
        data = []

        for sensor in sensores:
            url = f"http://localhost:8668/v2/entities/urn:ngsi-ld:Device:{sensor}"
            try:
                res = requests.get(url, headers=HEADERS).json()
                atributos = res.get("attributes", [])
                fill_data = next(attr for attr in atributos if attr["attrName"] == "filling")
                for v in fill_data["values"]:
                    data.append({"sensor": sensor, "value": v})
            except Exception as e:
                print(f"Error con {sensor}: {e}")

        df = pd.DataFrame(data)

        fig = go.Figure()
        
        for sensor in df['sensor'].unique():
            df_sensor = df[df['sensor'] == sensor]
            fig.add_trace(go.Box(
                y=df_sensor['value'].tolist(),
                name=sensor,
                boxpoints='all',
                jitter=0.3,
                pointpos=-1.8
            ))
        
        fig.update_layout(
            xaxis_title='Sensor',
            yaxis_title='Nivel de filling',
            title='Distribución de niveles de filling'
        )

        return fig



    ### Gráficos principales ###

    # Gráfico 1: Filling Sensors
    try:
        fig1 = figura1()
        if fig1:
            graphs.append(json.dumps(fig1, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico 1 (Filling Sensors):", e)

    # Gráfico 2: Humedad + Temperatura
    try:
        fig2 = figura2()
        if fig2:
            graphs.append(json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico 2 (Humedad + Temperatura):", e)

    # Gráfico 3: 
    fig3 = figura3()
    graphs.append(json.dumps(fig3, cls=plotly.utils.PlotlyJSONEncoder))

    # Gráfico 4: Estado
    try:
        fig4 = figura4()
        if fig4:
            graphs.append(json.dumps(fig4, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico 4 (Estado):", e)

    ### Mapas y otros gráficos (Insights) ###

    # Iframes con mapas
    iframe_map1 = last_animals()
    iframe_map2 = animals_travel()
    iframe_map3 = tractor_travel()

    # Insights 
    try:
        fig_tractores_estados = figura_estado_tractores()
        insights.append(json.dumps(fig_tractores_estados, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico de estados de tractores:", e)

    try:
        fig_estado_animales = figura_estado_animales()
        insights.append(json.dumps(fig_estado_animales, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico de estado de animales:", e)

    try:
        fig_media_hr = figura_media_hr_animales()
        insights.append(json.dumps(fig_media_hr, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico de media HR de animales:", e)

    try:
        fig_filling = figura_filling()
        insights.append(json.dumps(fig_filling, cls=plotly.utils.PlotlyJSONEncoder))
    except Exception as e:
        print("Error al generar el gráfico de filling:", e)


    return render_template("index.html",
                           graphs=graphs,
                           insights=insights,
                           iframe_map1=iframe_map1,
                           iframe_map2=iframe_map2, 
                           iframe_map3=iframe_map3)
