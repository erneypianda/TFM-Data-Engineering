"""
Script 2: extracción de productos de Open Food Facts.

- Usa la API pública oficial (https://world.openfoodfacts.org/api/v2/search).
- Descarga productos vendidos en Estados Unidos (para comparar con USDA)
  de varias categorías alimentarias.
- Respeta el límite de la búsqueda (10 peticiones por minuto) y se identifica
  con un User-Agent, como pide Open Food Facts.
- Evita códigos de barras duplicados.
- No inventa datos: si la API no devuelve un valor, se guarda vacío.
- Resultado: data/raw/openfoodfacts_1000.csv
"""

import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd
import requests

# --- Configuración ---------------------------------------------------------

RAIZ = Path(__file__).resolve().parent.parent
RUTA_SALIDA = RAIZ / "data" / "raw" / "openfoodfacts_1000.csv"

URL_BUSQUEDA = "https://world.openfoodfacts.org/api/v2/search"

# Open Food Facts pide identificar la aplicación: nombre/versión (contacto)
USER_AGENT = "TFMDataEngineering/1.0 (erneypianda@gmail.com)"

OBJETIVO = 1000
MAXIMO_POR_CATEGORIA = 60
TAMANO_PAGINA = 100
MAXIMO_PAGINAS_POR_CATEGORIA = 3
PAIS = "united-states"
PAUSA_SEGUNDOS = 7       # 10 peticiones/minuto como máximo -> 1 cada 6 s + margen
REINTENTOS = 3          # reintentos limitados: después se pasa a la siguiente categoría

# Categorías de Open Food Facts (etiquetas en inglés)
CATEGORIAS = [
    "yogurts", "cheeses", "milks", "breads", "breakfast-cereals", "biscuits",
    "chocolates", "crisps", "pastas", "rices", "soups", "tomato-sauces",
    "fruit-juices", "sodas", "coffees", "teas", "pizzas", "ice-creams",
    "peanut-butters", "jams", "beans", "canned-fishes", "chicken-meats",
    "sausages", "cereal-bars", "crackers", "salad-dressings", "olive-oils",
]

# Campos que pedimos a la API (así la respuesta es más ligera)
CAMPOS = ",".join([
    "code", "product_name", "brands", "ingredients_text", "categories",
    "compared_to_category", "brand_owner", "nutriments", "nutrition_data_per", "serving_size",
    "serving_quantity", "quantity", "last_modified_t", "created_t",
])

# Nutrientes: nombre en Open Food Facts -> nombre en nuestro CSV
NUTRIENTES = {
    "proteins": "proteinas",
    "fat": "grasas",
    "sugars": "azucares",
    "energy-kcal": "energia_kcal",
    "energy-kj": "energia_kj",
}


# --- Funciones -------------------------------------------------------------

def pedir_pagina(categoria, pagina):
    """Pide una página de resultados. Devuelve un dict o None si falla."""
    parametros = {
        "categories_tags_en": categoria,
        "countries_tags_en": PAIS,
        "page": pagina,
        "page_size": TAMANO_PAGINA,
        "fields": CAMPOS,
        "sort_by": "unique_scans_n",   # primero los productos más escaneados
    }
    cabeceras = {"User-Agent": USER_AGENT}

    for intento in range(1, REINTENTOS + 1):
        try:
            respuesta = requests.get(URL_BUSQUEDA, params=parametros,
                                     headers=cabeceras, timeout=60)
        except requests.RequestException as error:
            print(f"  Error de conexión (intento {intento}): {type(error).__name__}")
            time.sleep(15 * intento)
            continue

        # 429 = límite superado; 503 = servidor saturado o acceso anónimo limitado
        if respuesta.status_code in (429, 503):
            espera = 30 * intento
            print(f"  HTTP {respuesta.status_code} (intento {intento}). Esperando {espera} s...")
            time.sleep(espera)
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


def fecha_desde_timestamp(segundos):
    """Convierte un timestamp Unix (segundos) en fecha AAAA-MM-DD."""
    if segundos is None or segundos == "":
        return None
    try:
        return datetime.fromtimestamp(int(segundos), tz=timezone.utc).date().isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def extraer_nutrientes(nutriments):
    """Devuelve el valor por 100 g/ml y la unidad declarada de cada nutriente."""
    nutriments = nutriments or {}
    resultado = {}
    for clave_off, nombre in NUTRIENTES.items():
        # <nutriente>_100g: valor por 100 g (o 100 ml) calculado por Open Food Facts
        resultado[nombre] = nutriments.get(clave_off + "_100g")
        # <nutriente>_unit: unidad con la que se introdujo el dato
        resultado[nombre + "_unidad"] = texto_o_vacio(nutriments.get(clave_off + "_unit"))
    return resultado


def convertir_producto(producto, categoria):
    """Convierte un producto de la API en una fila con nuestras columnas."""
    fila = {
        "fuente": "OpenFoodFacts",
        "id_fuente": texto_o_vacio(producto.get("code")),
        "codigo_barras": texto_o_vacio(producto.get("code")),
        "nombre": texto_o_vacio(producto.get("product_name")),
        "marca": texto_o_vacio(producto.get("brands")),
        "propietario_marca": texto_o_vacio(producto.get("brand_owner")),
        "ingredientes": texto_o_vacio(producto.get("ingredients_text")),
        # Categoría más específica asignada por Open Food Facts (p. ej. "en:grated-cheese")
        "categoria": texto_o_vacio(producto.get("compared_to_category")),
        "categorias_todas": texto_o_vacio(producto.get("categories")),
        "termino_busqueda": categoria,
    }

    fila.update(extraer_nutrientes(producto.get("nutriments")))

    fila["base_declarada"] = texto_o_vacio(producto.get("nutrition_data_per"))
    fila["racion_texto"] = texto_o_vacio(producto.get("serving_size"))
    fila["cantidad_envase"] = texto_o_vacio(producto.get("quantity"))
    fila["fecha_actualizacion"] = fecha_desde_timestamp(producto.get("last_modified_t"))
    fila["fecha_creacion"] = fecha_desde_timestamp(producto.get("created_t"))
    fila["fecha_descarga"] = date.today().isoformat()
    return fila


def descargar_categoria(categoria, codigos_vistos):
    """Descarga productos de una categoría, página a página, sin duplicados."""
    nuevos = []
    duplicados = 0

    for pagina in range(1, MAXIMO_PAGINAS_POR_CATEGORIA + 1):
        datos = pedir_pagina(categoria, pagina)
        time.sleep(PAUSA_SEGUNDOS)

        if datos is None:
            print(f"  '{categoria}' página {pagina}: sin respuesta válida, se pasa a la siguiente")
            break

        lista = datos.get("products", [])
        if len(lista) == 0:
            print(f"  '{categoria}' página {pagina}: respuesta vacía")
            break

        for producto in lista:
            codigo = texto_o_vacio(producto.get("code"))

            # Sin código no podemos identificar el producto
            if codigo is None:
                continue

            if codigo in codigos_vistos:
                duplicados = duplicados + 1
                continue

            codigos_vistos.add(codigo)
            fila = convertir_producto(producto, categoria)
            nuevos.append(fila)

            if len(nuevos) >= MAXIMO_POR_CATEGORIA:
                break

        if len(nuevos) >= MAXIMO_POR_CATEGORIA:
            break

        # Si esta página trajo menos productos que el tamaño pedido, no hay más
        if len(lista) < TAMANO_PAGINA:
            break

    print(f"  '{categoria}': {len(nuevos)} productos nuevos, {duplicados} duplicados descartados")
    return nuevos


def guardar_csv(productos):
    """Guarda los productos descargados hasta el momento."""
    df = pd.DataFrame(productos)
    RUTA_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")
    return df


def main():
    productos = []
    codigos_vistos = set()
    pendientes = []   # categorías que fallaron (p. ej. por errores 503)

    print(f"Descargando productos de Open Food Facts ({len(CATEGORIAS)} categorías)...")
    print(f"Pausa de {PAUSA_SEGUNDOS} s entre peticiones: tardará unos minutos.")
    for categoria in CATEGORIAS:
        nuevos = descargar_categoria(categoria, codigos_vistos)
        if len(nuevos) == 0:
            pendientes.append(categoria)
        productos.extend(nuevos)
        print(f"Total acumulado: {len(productos)}")
        # Guardamos tras cada categoría para no perder lo descargado si algo se corta
        if len(productos) > 0:
            guardar_csv(productos)
        # Paramos al llegar al objetivo para no hacer peticiones innecesarias
        if len(productos) >= OBJETIVO:
            break

    # Segundo intento para las categorías que fallaron, solo si hace falta
    if len(productos) < OBJETIVO and len(pendientes) > 0:
        print(f"\nReintentando {len(pendientes)} categorías que fallaron, tras 60 s de espera...")
        time.sleep(60)
        for categoria in pendientes:
            productos.extend(descargar_categoria(categoria, codigos_vistos))
            print(f"Total acumulado: {len(productos)}")
            if len(productos) > 0:
                guardar_csv(productos)

    if len(productos) == 0:
        print("No se descargó ningún producto. No se crea el CSV.")
        sys.exit(1)

    df = guardar_csv(productos)

    print()
    print(f"Guardado: {RUTA_SALIDA.relative_to(RAIZ)}")
    print(f"Productos únicos: {len(df)}")
    print(f"Categorías buscadas con resultados: {df['termino_busqueda'].nunique()}")
    if len(df) < OBJETIVO:
        print(f"AVISO: no se alcanzó el objetivo de {OBJETIVO} productos. "
              "Se guardan solo los descargados realmente (sin rellenar).")


if __name__ == "__main__":
    main()
