import time

import requests
import pandas as pd

# Correo de contacto del User-Agent. Cambialo por el tuyo antes de compartir el proyecto.
CORREO_CONTACTO = "tu-correo@example.com"

URL = "https://world.openfoodfacts.org/api/v2/search"
# La busqueda permite 10 peticiones por minuto. 8 segundos deja margen.
PAUSA_SEGUNDOS = 8
MAXIMO = 1000
RUTA_CSV = "data/raw/openfoodfacts_1000.csv"

headers = {
    "User-Agent": f"TFMDataEngineering/1.0 ({CORREO_CONTACTO})"
}

campos = (
    "code,product_name,brands,quantity,ingredients_text,"
    "allergens,countries,nutriments"
)

# Lista final y codigos ya vistos, para no repetir productos.
productos = []
codigos_vistos = []
errores = []


# 1. Prueba de 20 registros
parametros_prueba = {
    "countries_tags_en": "united-states",
    "page": 1,
    "page_size": 20,
    "sort_by": "created_t",
    "fields": campos,
}

print("Prueba: pidiendo 20 productos de Estados Unidos...")

respuesta_prueba = None

try:
    respuesta_prueba = requests.get(
        URL,
        headers=headers,
        params=parametros_prueba,
        timeout=60,
    )
except requests.RequestException as error_red:
    errores.append(f"Prueba de 20: error de red ({error_red})")

# Un 429 o 503 corta el ritmo. Se espera un minuto y se reintenta una sola vez.
if respuesta_prueba is not None and respuesta_prueba.status_code in (429, 503):
    print(
        f"Prueba de 20: HTTP {respuesta_prueba.status_code}. "
        "Espera de 60 segundos y un unico reintento."
    )
    time.sleep(60)
    try:
        respuesta_prueba = requests.get(
            URL,
            headers=headers,
            params=parametros_prueba,
            timeout=60,
        )
    except requests.RequestException as error_red:
        respuesta_prueba = None
        errores.append(f"Prueba de 20: error de red en el reintento ({error_red})")

if respuesta_prueba is not None:
    print("Estado HTTP de la prueba:", respuesta_prueba.status_code)

    if respuesta_prueba.status_code in (429, 503):
        errores.append(
            "Prueba de 20: la API respondio "
            f"{respuesta_prueba.status_code}. No se hacen mas peticiones."
        )
    elif respuesta_prueba.status_code != 200:
        errores.append(
            f"Prueba de 20: estado HTTP {respuesta_prueba.status_code}."
        )
    else:
        datos_prueba = respuesta_prueba.json()
        lote_prueba = datos_prueba.get("products", [])
        print("Productos en la prueba:", len(lote_prueba))
        print("Total disponible en la busqueda:", datos_prueba.get("count"))

        if len(lote_prueba) == 0:
            errores.append("Prueba de 20: la API no devolvio productos.")
        else:
            # Se guarda el primer producto solo para revisar la forma de la respuesta.
            primero = lote_prueba[0]
            nutrientes_primero = primero.get("nutriments", {})
            print("Primer codigo:", primero.get("code"))
            print("Primer nombre:", primero.get("product_name"))
            print("Primer pais:", primero.get("countries"))
            print(
                "Energia kcal/100g del primero:",
                nutrientes_primero.get("energy-kcal_100g"),
            )

            for producto in lote_prueba:
                codigo = producto.get("code")
                if codigo is None:
                    codigo_texto = None
                else:
                    codigo_texto = str(codigo)

                if codigo_texto is not None and codigo_texto in codigos_vistos:
                    continue

                if codigo_texto is not None:
                    codigos_vistos.append(codigo_texto)

                nutrientes = producto.get("nutriments", {})
                alergenos = producto.get("allergens")
                if isinstance(alergenos, list):
                    alergenos = ", ".join(str(item) for item in alergenos)

                productos.append({
                    "codigo": codigo_texto,
                    "nombre": producto.get("product_name"),
                    "marca": producto.get("brands"),
                    "cantidad_envase": producto.get("quantity"),
                    "ingredientes": producto.get("ingredients_text"),
                    "alergenos": alergenos,
                    "grasas": nutrientes.get("fat_100g"),
                    "proteinas": nutrientes.get("proteins_100g"),
                    "azucares": nutrientes.get("sugars_100g"),
                    "energia_kcal_100g": nutrientes.get("energy-kcal_100g"),
                    "pais": producto.get("countries"),
                })


# 2. Paginacion hasta 1000, solo si la prueba fue valida
puede_continuar = len(errores) == 0 and len(productos) > 0

if puede_continuar:
    print("Prueba correcta. Ampliando con paginas de 100...")
    time.sleep(PAUSA_SEGUNDOS)

pagina = 1

while puede_continuar and len(productos) < MAXIMO and pagina <= 15:
    parametros = {
        "countries_tags_en": "united-states",
        "page": pagina,
        "page_size": 100,
        "sort_by": "created_t",
        "fields": campos,
    }

    try:
        respuesta = requests.get(
            URL,
            headers=headers,
            params=parametros,
            timeout=60,
        )
    except requests.RequestException as error_red:
        errores.append(f"Pagina {pagina}: error de red ({error_red})")
        break

    if respuesta.status_code in (429, 503):
        print(
            f"Pagina {pagina}: HTTP {respuesta.status_code}. "
            "Espera de 60 segundos y un unico reintento."
        )
        time.sleep(60)
        try:
            respuesta = requests.get(
                URL,
                headers=headers,
                params=parametros,
                timeout=60,
            )
        except requests.RequestException as error_red:
            errores.append(f"Pagina {pagina}: error de red en el reintento ({error_red})")
            break

    print(f"Pagina {pagina}: estado HTTP {respuesta.status_code}")

    if respuesta.status_code in (429, 503):
        errores.append(
            f"Pagina {pagina}: la API volvio a responder {respuesta.status_code}. "
            "Se detiene la descarga para no insistir."
        )
        break

    if respuesta.status_code != 200:
        errores.append(f"Pagina {pagina}: estado HTTP {respuesta.status_code}.")
        break

    datos = respuesta.json()
    lote = datos.get("products", [])
    print(f"Pagina {pagina}: productos recibidos {len(lote)}")

    if len(lote) == 0:
        errores.append(f"Pagina {pagina}: no llegaron mas productos.")
        break

    nuevos = 0

    for producto in lote:
        if len(productos) >= MAXIMO:
            break

        codigo = producto.get("code")
        if codigo is None:
            codigo_texto = None
        else:
            codigo_texto = str(codigo)

        if codigo_texto is not None and codigo_texto in codigos_vistos:
            continue

        if codigo_texto is not None:
            codigos_vistos.append(codigo_texto)

        nutrientes = producto.get("nutriments", {})
        alergenos = producto.get("allergens")
        if isinstance(alergenos, list):
            alergenos = ", ".join(str(item) for item in alergenos)

        productos.append({
            "codigo": codigo_texto,
            "nombre": producto.get("product_name"),
            "marca": producto.get("brands"),
            "cantidad_envase": producto.get("quantity"),
            "ingredientes": producto.get("ingredients_text"),
            "alergenos": alergenos,
            "grasas": nutrientes.get("fat_100g"),
            "proteinas": nutrientes.get("proteins_100g"),
            "azucares": nutrientes.get("sugars_100g"),
            "energia_kcal_100g": nutrientes.get("energy-kcal_100g"),
            "pais": producto.get("countries"),
        })
        nuevos = nuevos + 1

    print(f"Pagina {pagina}: productos nuevos {nuevos}. Total {len(productos)}")

    if len(productos) >= MAXIMO:
        break

    pagina = pagina + 1
    time.sleep(PAUSA_SEGUNDOS)


# 3. Guardar solo los productos que devolvio la API
df = pd.DataFrame(productos)

if len(df) > 0:
    df["codigo"] = df["codigo"].astype("string")
    df.to_csv(RUTA_CSV, index=False)
    print("Registros guardados:", len(df))
    print(df.head())
    print("CSV:", RUTA_CSV)
else:
    print("No se guardo el CSV porque no hubo productos.")

print("Codigos repetidos dentro del archivo:", df["codigo"].duplicated().sum() if len(df) else 0)

if len(errores) == 0:
    print("Errores: ninguno")
else:
    print("Errores:")
    for mensaje in errores:
        print("-", mensaje)
