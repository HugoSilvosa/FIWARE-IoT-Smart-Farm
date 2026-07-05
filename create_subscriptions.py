# -----------------------------------------------------------------------------
#
#  XDEI – FIWARE IoT Smart Farm
#
#  Hugo Silvosa - Sergio Castiñeiras
#
#  Last modified: 01 / 06 / 2025
#
# -----------------------------------------------------------------------------


import requests
import json


ORION_LD_URL = "http://localhost:1026/ngsi-ld/v1"
HEADERS = {
    "Content-Type": "application/ld+json",
    "NGSILD-Tenant": "openiot"
}
CONTEXT_URL = "http://context/user-context.jsonld"

# Suscripción 1: cambios en FillingLevelSensor (atributo filling)
subs_filling = {
    "description": "Notif. changes on level of filling (feedstock)",
    "type": "Subscription",
    "entities": [{"type": "FillingLevelSensor"}],
    "watchedAttributes": ["filling"],
    "notification": {
        "attributes": ["filling", "location"],  # notificar nivel y ubicación del sensor
        "format": "normalized",
        "endpoint": {
            "uri": "http://quantumleap:8668/v2/notify",
            "accept": "application/json",
            "receiverInfo": [
                {"key": "fiware-service", "value": "openiot"}
            ]
        }
    },
    "@context": CONTEXT_URL
}

# Suscripción 2: muestras de GPS (ubicación) y estado de dispositivos (Device)
subs_device = {
    "description": "Notif. location and status of devices (periodic)",
    "type": "Subscription",
    "entities": [{"type": "Device"}],
    "watchedAttributes": ["location", "status", "heartRate"],
    "notification": {
        "attributes": ["location", "status", "heartRate"],
        "format": "normalized",
        "endpoint": {
            "uri": "http://quantumleap:8668/v2/notify",
            "accept": "application/json",
            "receiverInfo": [
                {"key": "fiware-service", "value": "openiot"}
            ]
        }
    },
    "throttling": 10,  # intervalos de muestreo (segundos)
    "@context": CONTEXT_URL
}

# Suscripción 3: temperatura y humedad de sensores ambientales (TemperatureSensor y SoilSensor)
subs_env_sensors = {
    "description": "Notif. temperature and humidity on sensors",
    "type": "Subscription",
    "entities": [
        {"type": "TemperatureSensor"},
        {"type": "SoilSensor"}
    ],
    "watchedAttributes": ["temperature", "humidity"],
    "notification": {
        "attributes": ["temperature", "humidity"],  
        "format": "normalized",
        "endpoint": {
            "uri": "http://quantumleap:8668/v2/notify",
            "accept": "application/json",
            "receiverInfo": [
                {"key": "fiware-service", "value": "openiot"}
            ]
        }
    },
    "@context": CONTEXT_URL
}

# Suscripción 4: estado y ubicación del Tractor
subs_tractor = {
    "description": "Notif. status and location of tractor",
    "type": "Subscription",
    "entities": [{"type": "Tractor"}],
    "watchedAttributes": ["status", "location"],
    "notification": {
        "attributes": ["status", "location"],
        "format": "normalized",
        "endpoint": {
            "uri": "http://quantumleap:8668/v2/notify",
            "accept": "application/json",
            "receiverInfo": [
                {"key": "fiware-service", "value": "openiot"}
            ]
        }
    },
    "@context": CONTEXT_URL
}

# Lista de suscripciones a crear
suscripciones = [subs_filling, subs_device, subs_env_sensors, subs_tractor]

def crear_suscripciones():
    """Crea las suscripciones NGSI-LD necesarias en Orion-LD."""
    for subs in suscripciones:
        resp = requests.post(f"{ORION_LD_URL}/subscriptions/", headers=HEADERS,
                             data=json.dumps(subs))
        if resp.status_code in (201, 204):
            # Orion-LD devuelve 201 Created (o 204 No Content) si la suscripción se creó correctamente
            print(f"Created subscriptions: {subs['description']}")
        else:
            print(f"Error when creating subscription '{subs.get('description')}' - Code: {resp.status_code}")
            print(resp.text)

def borrar_suscripciones():
    """Elimina todas las suscripciones existentes en Orion-LD (dentro del tenant openiot)."""
    resp = requests.get(f"{ORION_LD_URL}/subscriptions/", headers=HEADERS)
    if resp.status_code != 200:
        print(f"Couldn't list subscriptions (code {resp.status_code})")
        return
    subs_list = resp.json()
    for subs in subs_list:
        sub_id = subs.get("id")
        if sub_id:
            del_resp = requests.delete(f"{ORION_LD_URL}/subscriptions/{sub_id}", headers=HEADERS)
            if del_resp.status_code in (204, 404):
                # 204 No Content indica borrado exitoso; 404 si ya no existe
                print(f"Subscription deleted: {sub_id}")
            else:
                print(f"Error when reading subscription {sub_id} - Code: {del_resp.status_code}")


if __name__ == "__main__":
    # Primero, borrar suscripciones existentes para evitar duplicados
    borrar_suscripciones()
    # Luego, crear las suscripciones necesarias
    crear_suscripciones()
