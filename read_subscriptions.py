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

ORION_LD_BASE = "http://localhost:1026/ngsi-ld/v1"
HEADERS_LD = {
    "Accept": "application/ld+json",
    "NGSILD-Tenant": "openiot"
}

try:
    resp = requests.get(f"{ORION_LD_BASE}/subscriptions/", headers=HEADERS_LD, timeout=5)
except Exception as e:
    print(f"Error al conectar con Orion-LD: {e}")
    exit(1)

if resp.status_code == 200:
    subscriptions = resp.json()
    if not subscriptions:
        print("No active subscriptions.")
    else:
        print(f"{'ID':<40} {'Description':<60} {'Status':<15}")
        print("-" * 115)
        for sub in subscriptions:
            sub_id = sub.get("id", "")
            desc = sub.get("description", "")
            status = sub.get("status", "UNKNOWN")
            print(f"{sub_id:<40} {desc:<60} {status:<15}")
else:
    print(f"Error when reading subscriptions (code {resp.status_code}): {resp.text}")



