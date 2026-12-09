"""
Script 1: extracción de productos de USDA FoodData Central.

- Usa la API oficial (https://api.nal.usda.gov/fdc/v1/foods/search).
- Solo descarga alimentos de tipo "Branded" (productos de marca).
- Busca por varias categorías alimentarias y pagina los resultados.
- Evita duplicados por fdcId y por código de barras (gtinUpc).
- No inventa datos: si la API no devuelve un valor, se guarda vacío.
- Resultado: data/raw/usda_1000.csv

La API key se lee de la variable de entorno USDA_API_KEY o del archivo .env
(que NO se sube a GitHub, ver .gitignore).
"""

import os
import sys
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

# --- Configuración ---------------------------------------------------------

# Carpeta raíz del proyecto (la carpeta que contiene src/)
RAIZ = Path(__file__).resolve().parent.parent
RUTA_SALIDA = RAIZ / "data" / "raw" / "usda_1000.csv"
RUTA_ENV = RAIZ / ".env"

URL_BUSQUEDA = "https://api.nal.usda.gov/fdc/v1/foods/search"

OBJETIVO = 1000                 # mínimo de productos únicos que queremos
MAXIMO_POR_TERMINO = 60         # tope por categoría para repartir la muestra
TAMANO_PAGINA = 50              # productos por página que pedimos a la API
MAXIMO_PAGINAS_POR_TERMINO = 4  # para no recorrer páginas sin fin
PAUSA_SEGUNDOS = 1              # pausa entre peticiones (límite: 1.000 por hora)
REINTENTOS = 3                  # intentos por petición si hay errores

# Términos de búsqueda: una categoría alimentaria por término
TERMINOS = [
    "yogurt", "cheese", "milk", "bread", "breakfast cereal", "cookies",
    "chocolate", "potato chips", "pasta", "rice", "soup", "tomato sauce",
    "fruit juice", "soda", "coffee", "tea", "frozen pizza", "ice cream",
    "peanut butter", "jam", "canned beans", "canned tuna", "chicken",
    "sausage", "granola bar", "crackers", "salad dressing", "olive oil",
]

# Número oficial de cada nutriente en FoodData Central
NUTRIENTES = {
    "203": "proteinas",
    "204": "grasas",
    "269": "azucares",
    "208": "energia_kcal",
    "268": "energia_kj",
}


# --- Funciones -------------------------------------------------------------

def leer_api_key():
    """Devuelve la API key desde la variable de entorno o desde el archivo .env."""
    clave = os.environ.get("USDA_API_KEY", "").strip()
    if clave:
        return clave

    if RUTA_ENV.exists():
        for linea in RUTA_ENV.read_text(encoding="utf-8").splitlines():
            linea = linea.strip()
            if linea.startswith("USDA_API_KEY="):
                return linea.split("=", 1)[1].strip().strip('"').strip("'")

    return ""


def pedir_pagina(api_key, termino, pagina):
    """Pide una página de resultados a la API. Devuelve un dict o None si falla."""
    parametros = {
        "api_key": api_key,
        "query": termino,
        "dataType": "Branded",
        "pageSize": TAMANO_PAGINA,
        "pageNumber": pagina,
    }

    for intento in range(1, REINTENTOS + 1):
        try:
            respuesta = requests.get(URL_BUSQUEDA, params=parametros, timeout=60)
        except requests.RequestException as error:
            print(f"  Error de conexión (intento {intento}): {type(error).__name__}")
            time.sleep(5 * intento)
            continue

        # 429 = demasiadas peticiones. Esperamos y reintentamos.
        if respuesta.status_code == 429:
            print(f"  Límite de la API alcanzado (429). Esperando 60 s...")
            time.sleep(60)
            continue

        # 401/403 = API key incorrecta o sin permisos: no tiene sentido reintentar.
        if respuesta.status_code in (401, 403):
            print("  La API rechaza la key (HTTP", respuesta.status_code, "). Revisa .env")
            sys.exit(1)

        # Errores temporales del servidor
        if respuesta.status_code >= 500:
            print(f"  Error del servidor HTTP {respuesta.status_code} (intento {intento})")
            time.sleep(10 * intento)
            continue

        if respuesta.status_code != 200:
            print(f"  Respuesta inesperada HTTP {respuesta.status_code}")
            return None

        try:
            return respuesta.json()
        except ValueError:
            print("  La respuesta no es un JSON válido")
            return None

    return None


def texto_o_vacio(valor):
    """Devuelve el valor como texto limpio, o None si está vacío."""
    if valor is None:
        return None
    texto = str(valor).strip()
    if texto == "":
        return None
    return texto


def extraer_nutrientes(lista_nutrientes):
    """Toma la lista foodNutrients y devuelve valor y unidad de cada nutriente que nos interesa."""
    resultado = {}
    for nombre in NUTRIENTES.values():
        resultado[nombre] = None
        resultado[nombre + "_unidad"] = None

    for nutriente in lista_nutrientes or []:
        numero = str(nutriente.get("nutrientNumber", ""))
        if numero in NUTRIENTES:
            nombre = NUTRIENTES[numero]
            # Si un nutriente apareciera dos veces, nos quedamos con el primero.
            if resultado[nombre] is None:
                resultado[nombre] = nutriente.get("value")
                resultado[nombre + "_unidad"] = texto_o_vacio(nutriente.get("unitName"))

    return resultado


def convertir_producto(alimento, termino):
    """Convierte un alimento de la API en una fila con nuestras columnas."""
    fila = {
        "fuente": "USDA",
        "id_fuente": alimento.get("fdcId"),
        "codigo_barras": texto_o_vacio(alimento.get("gtinUpc")),
        "nombre": texto_o_vacio(alimento.get("description")),
        "marca": texto_o_vacio(alimento.get("brandName")),
        "propietario_marca": texto_o_vacio(alimento.get("brandOwner")),
        "ingredientes": texto_o_vacio(alimento.get("ingredients")),
        "categoria": texto_o_vacio(alimento.get("foodCategory")),
        "termino_busqueda": termino,
    }

    fila.update(extraer_nutrientes(alimento.get("foodNutrients")))

    # En los productos Branded, USDA expresa los nutrientes por 100 g o 100 ml.
    # Guardamos la unidad de la ración tal como llega para poder comprobarlo después.
    fila["racion_tamano"] = alimento.get("servingSize")
    fila["racion_unidad"] = texto_o_vacio(alimento.get("servingSizeUnit"))
    fila["fecha_actualizacion"] = texto_o_vacio(alimento.get("modifiedDate"))
    fila["fecha_publicacion"] = texto_o_vacio(alimento.get("publishedDate"))
    fila["fecha_descarga"] = date.today().isoformat()
    return fila


def descargar_termino(api_key, termino, ids_vistos, codigos_vistos):
    """Descarga productos de un término, página a página, sin duplicados."""
    nuevos = []
    duplicados = 0

    for pagina in range(1, MAXIMO_PAGINAS_POR_TERMINO + 1):
        datos = pedir_pagina(api_key, termino, pagina)
        time.sleep(PAUSA_SEGUNDOS)

        if datos is None:
            print(f"  '{termino}' página {pagina}: sin respuesta válida")
            break

        alimentos = datos.get("foods", [])
        if len(alimentos) == 0:
            print(f"  '{termino}' página {pagina}: respuesta vacía")
            break

        for alimento in alimentos:
            # Solo aceptamos productos Branded
            if alimento.get("dataType") != "Branded":
                continue

            fdc_id = alimento.get("fdcId")
            codigo = texto_o_vacio(alimento.get("gtinUpc"))

            # Evitamos duplicados por fdcId y por código de barras
            ya_visto = fdc_id in ids_vistos
            codigo_repetido = codigo is not None and codigo in codigos_vistos
            if ya_visto or codigo_repetido:
                duplicados = duplicados + 1
                continue

            ids_vistos.add(fdc_id)
            if codigo is not None:
                codigos_vistos.add(codigo)

            fila = convertir_producto(alimento, termino)
            nuevos.append(fila)

            if len(nuevos) >= MAXIMO_POR_TERMINO:
                break

        if len(nuevos) >= MAXIMO_POR_TERMINO:
            break

        # Si ya no hay más páginas, paramos
        total_paginas = datos.get("totalPages", 0)
        if pagina >= total_paginas:
            break

    print(f"  '{termino}': {len(nuevos)} nuevos, {duplicados} duplicados descartados")
    return nuevos


def main():
    api_key = leer_api_key()
    if not api_key:
        print("No se encontró la API key. Crea el archivo .env con la línea:")
        print("USDA_API_KEY=tu_clave   (consíguela gratis en https://fdc.nal.usda.gov/api-key-signup)")
        sys.exit(1)

    productos = []
    ids_vistos = set()
    codigos_vistos = set()

    print(f"Descargando productos Branded de USDA ({len(TERMINOS)} categorías)...")
    for termino in TERMINOS:
        productos.extend(descargar_termino(api_key, termino, ids_vistos, codigos_vistos))
        print(f"Total acumulado: {len(productos)}")

    if len(productos) == 0:
        print("No se descargó ningún producto. No se crea el CSV.")
        sys.exit(1)

    df = pd.DataFrame(productos)
    RUTA_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")

    print()
    print(f"Guardado: {RUTA_SALIDA.relative_to(RAIZ)}")
    print(f"Productos únicos: {len(df)}")
    print(f"Categorías USDA distintas: {df['categoria'].nunique()}")
    if len(df) < OBJETIVO:
        print(f"AVISO: no se alcanzó el objetivo de {OBJETIVO} productos. "
              "Se guardan solo los descargados realmente (sin rellenar).")


if __name__ == "__main__":
    main()
