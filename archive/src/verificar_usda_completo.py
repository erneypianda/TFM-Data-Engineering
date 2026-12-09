
import pandas as pd
import requests
import time
from pathlib import Path

# 1. Configuración
api_key = "TU_API_KEY_AQUI"  # key retirada: ahora se lee desde .env

archivo_usda = "data/raw/usda_300_productos.csv"
archivo_coincidencias = "data/processed/coincidencias_dirigidas.csv"
archivo_salida = "data/processed/usda_verificado.csv"

Path("data/processed").mkdir(parents=True, exist_ok=True)

# 2. Leer nuestros archivos
usda = pd.read_csv(archivo_usda, dtype={"codigo": str})

coincidencias = pd.read_csv(
    archivo_coincidencias,
    dtype={"codigo": str}
)

coincidencias = coincidencias.dropna(subset=["codigo"])
coincidencias = coincidencias.drop_duplicates(subset=["codigo"])

# Unir los códigos coincidentes con sus identificadores USDA
productos = coincidencias[["codigo"]].merge(
    usda[["codigo", "fdc_id"]],
    on="codigo",
    how="left"
)

# 3. Recuperar verificaciones anteriores
columnas = [
    "codigo",
    "fdc_id",
    "grasas_usda_completo",
    "proteinas_usda_completo",
    "azucares_usda_completo",
    "energia_usda_completo"
]

if Path(archivo_salida).exists():
    resultados = pd.read_csv(
        archivo_salida, dtype={"codigo": str}
    )

    # Asegurar que existan todas las columnas
    for columna in columnas:
        if columna not in resultados.columns:
            resultados[columna] = None

else:
    resultados = pd.DataFrame(columns=columnas)

consultados = set(resultados["codigo"].dropna())

print("Productos pendientes:", len(productos) - len(consultados))

# 4. Consultar fichas completas
for _, fila in productos.iterrows():

    codigo = fila["codigo"]
    fdc_id = fila["fdc_id"]

    if codigo in consultados:
        continue

    if pd.isna(fdc_id):
        print("SIN FDC ID:", codigo)
        continue

    fdc_id = int(fdc_id)

    url = f"https://api.nal.usda.gov/fdc/v1/food/{fdc_id}"

    try:
        respuesta = requests.get(
            url,
            params={"api_key": api_key},
            timeout=30
        )

    except requests.RequestException as error:
        print("Error de conexión:", error)
        break

    if respuesta.status_code != 200:
        print("ERROR HTTP:", respuesta.status_code)
        print(respuesta.text[:300])
        break

    datos = respuesta.json()

    if datos.get("fdcId") != fdc_id:
        print("FDC ID diferente:", codigo)
        continue

    # Comprobar el código de barras
    codigo_ficha = str(datos.get("gtinUpc", "")).strip()

    if codigo_ficha.lstrip("0") != codigo.lstrip("0"):
        print("CÓDIGO DIFERENTE:", codigo)
        continue

    # 5. Extraer nutrientes completos
    grasas = None
    proteinas = None
    azucares = None
    energia = None

    nutrientes = datos.get("foodNutrients", [])

    for nutriente in nutrientes:

        informacion = nutriente.get("nutrient", {})
        identificador = informacion.get("id")
        cantidad = nutriente.get("amount")

        if identificador == 1003:
            proteinas = cantidad

        if identificador == 1004:
            grasas = cantidad

        if identificador == 2000:
            azucares = cantidad

        if identificador == 1008:
            energia = cantidad

    # 6. Guardar producto
    nuevo = pd.DataFrame([{
        "codigo": codigo,
        "fdc_id": fdc_id,
        "grasas_usda_completo": grasas,
        "proteinas_usda_completo": proteinas,
        "azucares_usda_completo": azucares,
        "energia_usda_completo": energia
    }])

    resultados = pd.concat(
        [resultados, nuevo],
        ignore_index=True
    )

    consultados.add(codigo)

    resultados.to_csv(archivo_salida, index=False)

    print("VERIFICADO:", codigo, "| Total:", len(resultados))

    time.sleep(1)

# 7. Resumen final
print("\n--- RESUMEN FINAL ---")
print("Productos verificados:", len(resultados))
print("Productos con FDC ID en la muestra:", productos["fdc_id"].notna().sum())

for nutriente in ["grasas", "proteinas", "azucares", "energia"]:

    columna = nutriente + "_usda_completo"

    disponibles = resultados[columna].notna().sum()

    print(nutriente, "- datos disponibles:", disponibles)

print("\nArchivo guardado:", archivo_salida)
