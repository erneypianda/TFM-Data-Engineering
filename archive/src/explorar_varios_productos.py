
import requests
import pandas as pd

# 1. Conectar con Open Food Facts
url = "https://world.openfoodfacts.org/api/v2/search"

headers = {
    "User-Agent": "TFMDataEngineering/1.0 (tu-correo@example.com)"
}

parametros = {
    "page_size": 20,
    "fields": "code,product_name,brands,ingredients_text,allergens_tags,nutriments"
}

respuesta = requests.get(
    url,
    headers=headers,
    params=parametros,
    timeout=30
)
print("Estado HTTP:", respuesta.status_code)

respuesta.raise_for_status()
datos = respuesta.json()

# 2. Crear una lista vacía
productos = []

# 3. Recorrer los productos
for producto in datos["products"]:

    nutrientes = producto.get("nutriments", {})

    producto_limpio = {
        "codigo": producto.get("code"),
        "nombre": producto.get("product_name"),
        "marca": producto.get("brands"),
        "ingredientes": producto.get("ingredients_text"),
        "alergenos": producto.get("allergens_tags"),
        "grasas": nutrientes.get("fat_100g"),
        "proteinas": nutrientes.get("proteins_100g"),
        "azucares": nutrientes.get("sugars_100g")
    }

    productos.append(producto_limpio)

# 4. Convertir la lista en DataFrame
df = pd.DataFrame(productos)

# 5. Guardar en CSV
df.to_csv("data/raw/muestra_20_productos.csv", index=False)

# 6. Comprobar el resultado
print(df.head())
print("Productos obtenidos:", len(df))
print("CSV guardado correctamente")
