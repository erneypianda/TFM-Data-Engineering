
import requests

# Tu clave API de USDA
api_key = "TU_API_KEY_AQUI"  # key retirada: ahora se lee desde .env

url = "https://api.nal.usda.gov/fdc/v1/foods/search"

parametros = {
    "api_key": api_key,
    "query": "chocolate",
    "pageSize": 1
}

try:
    respuesta = requests.get(
        url,
        params=parametros,
        timeout=20
    )

    print("\n--- PRUEBA DE CONEXIÓN ---")
    print("Código HTTP:", respuesta.status_code)

    if respuesta.status_code == 200:
        print("La API de USDA funciona correctamente.")
        datos = respuesta.json()
        print("Productos encontrados:", datos.get("totalHits", 0))

    else:
        print("Respuesta del servidor:")
        print(respuesta.text[:500])

except requests.RequestException as error:
    print("Error de conexión:", error)
