
import requests
import pandas as pd

# 1. Conectar con la API
url = "https://world.openfoodfacts.org/api/v2/product/3017620429484.json"

headers = {
    "User-Agent": "TFMDataEngineering/1.0 (tu-correo@example.com)"
}

respuesta = requests.get(
    url,
    headers=headers,
    timeout=15
)
respuesta.raise_for_status()

# 2. Convertir JSON a diccionario de Python
datos = respuesta.json()

producto = datos["product"]

# 3. Extraer información del producto
nombre = producto.get("product_name")
marca = producto.get("brands")
codigo = datos.get("code")

ingredientes = producto.get("ingredients_text")
alergenos = producto.get("allergens_tags")

# 4. Extraer valores nutricionales
nutrientes = producto.get("nutriments", {})

grasas = nutrientes.get("fat_100g")
proteinas = nutrientes.get("proteins_100g")
azucares = nutrientes.get("sugars_100g")

# 5. Organizar los datos en un diccionario
producto_limpio = {
    "nombre": nombre,
    "marca": marca,
    "codigo": codigo,
    "ingredientes": ingredientes,
    "alergenos": alergenos,
    "grasas": grasas,
    "proteinas": proteinas,
    "azucares": azucares
}

# 6. Mostrar el resultado
print(producto_limpio)

df = pd.DataFrame([producto_limpio])


df.to_csv("data/raw/productos_openfoodfacts.csv", index=False)

print("guardado correctamente")