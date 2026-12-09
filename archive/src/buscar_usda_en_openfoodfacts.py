
import pandas as pd
import requests
import time
from pathlib import Path

# Archivos del proyecto
archivo_usda = "data/raw/usda_300_productos.csv"
archivo_resultados = "data/processed/coincidencias_dirigidas.csv"
archivo_progreso = "data/processed/codigos_consultados.csv"

objetivo = 100

Path("data/processed").mkdir(parents=True, exist_ok=True)

# 1. Leer los productos de USDA
usda = pd.read_csv(archivo_usda, dtype={"codigo": str})
usda = usda.dropna(subset=["codigo"])
usda = usda.drop_duplicates(subset=["codigo"])

# 2. Recuperar coincidencias anteriores
if Path(archivo_resultados).exists():
    coincidencias = pd.read_csv(
        archivo_resultados, dtype={"codigo": str}
    )
    coincidencias = coincidencias.drop_duplicates(
        subset=["codigo"]
    )
else:
    coincidencias = pd.DataFrame(columns=["codigo"])

# 3. Recuperar códigos consultados
if Path(archivo_progreso).exists():
    progreso = pd.read_csv(
        archivo_progreso, dtype={"codigo": str}
    )
else:
    progreso = pd.DataFrame(columns=["codigo", "resultado"])

# Evitar consultar otra vez productos ya encontrados
consultados = set(progreso["codigo"].dropna())
consultados.update(coincidencias["codigo"].dropna())

# 4. Preparar la conexión
sesion = requests.Session()
sesion.headers.update({
    "User-Agent": "TFMDataEngineering/1.0 (academic research)"
})

print("Coincidencias únicas recuperadas:", len(coincidencias))
print("Códigos ya consultados:", len(consultados))
print("Buscando hasta", objetivo, "coincidencias...\n")

# 5. Buscar los productos pendientes
for _, fila in usda.iterrows():

    if len(coincidencias) >= objetivo:
        break

    codigo = str(fila["codigo"]).strip()

    if codigo in consultados:
        continue

    url = (
        "https://world.openfoodfacts.org"
        f"/api/v2/product/{codigo}.json"
    )

    try:
        respuesta = sesion.get(url, timeout=20)

    except requests.RequestException as error:
        print("Error de conexión:", error)
        print("Se ha guardado el progreso.")
        break

    # Si la API limita las consultas, detenernos
    # sin perder los productos anteriores
    if respuesta.status_code == 429:
        print("\nLímite de consultas alcanzado (429).")
        print("Ejecuta el script más tarde para continuar.")
        break

    if respuesta.status_code >= 500:
        print("Error temporal del servidor:", respuesta.status_code)
        break

    if respuesta.status_code == 404:
        encontrado = False

    elif respuesta.status_code == 200:
        datos = respuesta.json()
        encontrado = datos.get("status") == 1

    else:
        print("Error HTTP:", respuesta.status_code)
        break

    if encontrado:
        producto = datos.get("product", {})
        nutrientes = producto.get("nutriments", {})

        nuevo = {
            "codigo": codigo,
            "nombre_usda": fila.get("nombre", ""),
            "nombre_off": producto.get("product_name", ""),
            "marca_usda": fila.get("marca", ""),
            "marca_off": producto.get("brands", ""),
            "ingredientes_usda": fila.get("ingredientes", ""),
            "ingredientes_off": producto.get("ingredients_text", ""),
            "grasas_usda": fila.get("grasas"),
            "grasas_off": nutrientes.get("fat_100g"),
            "proteinas_usda": fila.get("proteinas"),
            "proteinas_off": nutrientes.get("proteins_100g"),
            "azucares_usda": fila.get("azucares"),
            "azucares_off": nutrientes.get("sugars_100g"),
            "energia_usda": fila.get("energia_kcal_100g"),
            "energia_off": nutrientes.get("energy-kcal_100g")
        }

        coincidencias = pd.concat(
            [coincidencias, pd.DataFrame([nuevo])],
            ignore_index=True
        )

        resultado = "encontrado"
        print(f"ENCONTRADO: {codigo} | Total: {len(coincidencias)}")

    else:
        resultado = "no_encontrado"
        print(f"NO ENCONTRADO: {codigo}")

    # Registrar este código como consultado
    progreso.loc[len(progreso)] = [codigo, resultado]
    consultados.add(codigo)

    # Guardar después de cada consulta
    coincidencias = coincidencias.drop_duplicates(
        subset=["codigo"]
    )

    coincidencias.to_csv(archivo_resultados, index=False)
    progreso.to_csv(archivo_progreso, index=False)

    # Consultar lentamente para respetar la API
    time.sleep(6)

# 6. Guardar resultados finales
coincidencias = coincidencias.drop_duplicates(
    subset=["codigo"]
)

coincidencias.to_csv(archivo_resultados, index=False)
progreso.to_csv(archivo_progreso, index=False)

print("\n--- RESULTADOS ---")
print("Códigos consultados:", len(consultados))
print("Coincidencias únicas:", len(coincidencias))
print("Objetivo:", objetivo)
print("Archivo:", archivo_resultados)
