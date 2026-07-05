import requests

# Configuración: endpoint base para comandos IoT (dispositivos escuchando en puerto 3001)
IOT_AGENT_BASE_URL = "http://localhost:3001/iot"

# Función auxiliar para enviar comando a un dispositivo
def enviar_comando(device_id: str, comando: str):
    """
    Envía un comando Ultralight 2.0 al dispositivo especificado.
    - device_id: ID del dispositivo (por ejemplo 'urn:ngsi-ld:Device:tractor001').
    - comando: nombre del comando a ejecutar (ej: 'start', 'stop', 'add', 'remove', 'raise', 'lower').
    """
    device_name = device_id.split(":")[-1]  
    url = f"{IOT_AGENT_BASE_URL}/{device_name}"
    payload = f"{device_id}@{comando}"
    try:
        resp = requests.post(url, data=payload)
    except Exception as e:
        print(f"[ERROR] Can't connect with {url}: {e}")
        return
    if resp.status_code == 200:
        respuesta = resp.text.strip()
        print(f"Command '{comando}' sent to {device_id} -> Request: {respuesta}")
    else:
        print(f"[ERROR] Command '{comando}' to {device_id} failed (HTTP {resp.status_code})")


farm_ids = ["001", "002", "003", "004"]


for fid in farm_ids:
    # Comando común: Start Tractor en todas las granjas
    tractor_device = f"urn:ngsi-ld:Device:tractor{fid}"
    enviar_comando(tractor_device, "start")
    
    # Comandos específicos dependiendo de la granja
    filling_device = f"urn:ngsi-ld:Device:filling{fid}"
    thermo_device = f"urn:ngsi-ld:TemperatureSensor{fid}"
    if fid != "004":
        # Granjas 1, 2, 3: Remove Hay, Raise Temperature
        enviar_comando(filling_device, "remove")
        enviar_comando(thermo_device, "raise")
    else:
        # Granja 4: Add Hay, Lower Temperature
        enviar_comando(filling_device, "add")
        enviar_comando(thermo_device, "lower")
