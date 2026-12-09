
import requests

# Tu clave API de USDA
api_key = "TU_API_KEY_AQUI"  # key retirada: ahora se lee desde .env

# 1. Buscar un producto en USDA
url_busqueda = "https://api.nal.usda.gov/fdc/v1/foods/search"

parametros = {
    "api_key": api_key,
    "query": "chocolate",
    "dataType": "Branded",
    "pageSize": 1
}

respuesta = requests.get(
    url_busqueda,
    params=parametros,
    timeout=30
)

print("BÚSQUEDA:", respuesta.status_code)

if respuesta.status_code == 200:

    productos = respuesta.json().get("foods", [])

    if productos:

        fdc_id = productos[0]["fdcId"]
        print("FDC ID encontrado:", fdc_id)

        # 2. Consultar la ficha completa
        url_detalle = (
            f"https://api.nal.usda.gov/fdc/v1/food/{fdc_id}"
        )

        detalle = requests.get(
            url_detalle,
            params={"api_key": api_key},
            timeout=30
        )

        print("FICHA COMPLETA:", detalle.status_code)

        if detalle.status_code == 200:

            datos = detalle.json()

            print("Producto:", datos.get("description"))
            print(
                "Nutrientes disponibles:",
                len(datos.get("foodNutrients", []))
            )

        else:
            print("Respuesta USDA:")
            print(detalle.text[:500])

    else:
        print("No se encontraron productos.")

else:
    print("Respuesta USDA:")
    print(respuesta.text[:500])
