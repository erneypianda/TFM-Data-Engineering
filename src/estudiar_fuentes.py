"""
Estudio preliminar de fuentes: USDA vs Open Food Facts.

NO fusiona productos. Solo mide:
- campos comunes / específicos
- cobertura de información
- coincidencias GTIN entre nuestros CSV (análisis A)
- existencia de GTIN USDA en Open Food Facts (análisis B)
- compatibilidad comercial de las coincidencias

Análisis B: cruza los GTIN pendientes con la exportación CSV oficial
de OFF (~1,5 GB). Reanuda desde el CSV de progreso.

Modos:
    python src/estudiar_fuentes.py resumen   # solo conteos (ligero)
    python src/estudiar_fuentes.py estudio   # análisis completo (costoso)
"""


import gzip
import re
from pathlib import Path

import pandas as pd
import requests


def decir(mensaje):
    """Imprime y vacía el buffer para ver el progreso en tiempo real."""
    print(mensaje, flush=True)


# --- Configuración ---------------------------------------------------------

RAIZ = Path(__file__).resolve().parent.parent
RUTA_USDA = RAIZ / "data" / "raw" / "usda_1000.csv"
RUTA_OFF = RAIZ / "data" / "raw" / "openfoodfacts_1000.csv"
CARPETA = RAIZ / "data" / "processed" / "estudio_fuentes"

# Progreso de experimentos anteriores (muestra distinta)
RUTA_ARCHIVO_PROGRESO = RAIZ / "archive" / "data" / "processed" / "codigos_consultados.csv"

USER_AGENT = "TFMDataEngineering/1.0 (erneypianda@gmail.com)"
URL_EXPORT_CSV = (
    "https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz"
)
RUTA_EXPORT_CSV = CARPETA / "en.openfoodfacts.org.products.csv.gz"

LONGITUDES_GTIN = [8, 12, 13, 14]

COLUMNAS_PROGRESO = [
    "gtin14", "codigo_consultado", "resultado", "http_status",
    "nombre_off", "marca_off", "categoria_off", "cantidad_envase_off",
    "ingredientes_off", "grasas_off", "proteinas_off", "azucares_off",
    "energia_kcal_off", "energia_kj_off", "fecha_actualizacion_off",
    "origen_registro", "nota",
]

# Campos de cobertura (antes de la métrica "alguna info nutricional")
CAMPOS_COBERTURA_BASE = [
    ("nombre", "nombre"),
    ("marca", "marca"),
    ("ingredientes", "ingredientes"),
    ("categoria", "categoria"),
]
CAMPOS_COBERTURA_NUTRI = [
    ("grasas", "grasas"),
    ("proteinas", "proteinas"),
    ("azucares", "azucares"),
    ("energia_kcal", "energia_kcal"),
    ("energia_kj", "energia_kj"),
]


# --- Utilidades de texto y GTIN --------------------------------------------

def esta_vacio(valor):
    if valor is None or pd.isna(valor):
        return True
    return str(valor).strip() == ""


def texto_limpio(valor):
    if esta_vacio(valor):
        return ""
    return str(valor).strip()


def a_numero(valor):
    if esta_vacio(valor):
        return None
    try:
        return float(valor)
    except ValueError:
        return None


def digito_control_correcto(codigo):
    digitos = [int(c) for c in codigo]
    cuerpo = digitos[:-1]
    control = digitos[-1]
    suma = 0
    for posicion, digito in enumerate(reversed(cuerpo)):
        if posicion % 2 == 0:
            suma = suma + digito * 3
        else:
            suma = suma + digito
    esperado = (10 - (suma % 10)) % 10
    return esperado == control


def info_codigo(codigo_original, estado, gtin14, longitud):
    return {
        "codigo_original": codigo_original,
        "estado_codigo": estado,
        "gtin14": gtin14,
        "longitud": longitud,
    }


def analizar_codigo(codigo):
    """Devuelve estado del código y GTIN-14 si es válido. No corrige inválidos."""
    if esta_vacio(codigo):
        return info_codigo(None, "vacio", None, 0)

    texto = str(codigo).strip()
    if re.fullmatch(r"\d+\.0", texto):
        texto = texto[:-2]

    if not texto.isdigit():
        return info_codigo(texto, "no_numerico", None, len(texto))
    if len(texto) not in LONGITUDES_GTIN:
        return info_codigo(texto, "longitud_invalida", None, len(texto))
    if not digito_control_correcto(texto):
        return info_codigo(texto, "digito_control_invalido", None, len(texto))

    return info_codigo(texto, "valido", texto.zfill(14), len(texto))


def normalizar_texto_comparacion(valor):
    """Minúsculas, sin signos, para comparar nombres/marcas."""
    texto = texto_limpio(valor).lower()
    texto = texto.replace("&", " and ")
    texto = re.sub(r"[^a-z0-9ñáéíóúü\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def tokens_utiles(valor):
    texto = normalizar_texto_comparacion(valor)
    if texto == "":
        return set()

    evitar = {"the", "and", "with", "de", "la", "el", "los", "las", "y"}
    utiles = []
    for palabra in texto.split(" "):
        if len(palabra) < 3:
            continue
        if palabra in evitar:
            continue
        utiles.append(palabra)
    return set(utiles)


def solapan(a, b):
    ta = tokens_utiles(a)
    tb = tokens_utiles(b)
    if len(ta) == 0 or len(tb) == 0:
        return False
    return len(ta & tb) > 0


# --- Lectura y preparación -------------------------------------------------

def preparar_fuente(ruta, fuente):
    df = pd.read_csv(ruta, dtype=str)
    extras = [
        "racion_tamano", "racion_unidad", "racion_texto",
        "cantidad_envase", "base_declarada",
    ]

    filas = []
    for _, fila in df.iterrows():
        info = analizar_codigo(fila.get("codigo_barras"))
        registro = {
            "fuente": fuente,
            "id_fuente": fila.get("id_fuente"),
            "codigo_barras": info["codigo_original"],
            "estado_codigo": info["estado_codigo"],
            "gtin14": info["gtin14"],
            "longitud_codigo": info["longitud"],
            "nombre": fila.get("nombre"),
            "marca": fila.get("marca"),
            "propietario_marca": fila.get("propietario_marca"),
            "ingredientes": fila.get("ingredientes"),
            "categoria": fila.get("categoria"),
            "grasas": fila.get("grasas"),
            "proteinas": fila.get("proteinas"),
            "azucares": fila.get("azucares"),
            "energia_kcal": fila.get("energia_kcal"),
            "energia_kj": fila.get("energia_kj"),
            "fecha_actualizacion": fila.get("fecha_actualizacion"),
        }
        for col in extras:
            if col in df.columns:
                registro[col] = fila.get(col)
            else:
                registro[col] = None
        filas.append(registro)

    return pd.DataFrame(filas)


def gtin_unicos_validos(df):
    validos = df[df["estado_codigo"] == "valido"]
    return sorted(set(validos["gtin14"].dropna()))


# --- Campos comunes y cobertura --------------------------------------------

def crear_campos_comunes():
    """Tabla de equivalencias conceptuales (no fusiona datos)."""
    filas = [
        ["codigo_barras", "codigo_barras / gtinUpc", "code", "comparable",
         "Identificador comercial GTIN; comparable si es válido"],
        ["nombre", "description", "product_name", "comparable",
         "Nombre comercial del producto"],
        ["marca", "brandName", "brands", "comparable",
         "Marca comercial"],
        ["propietario_marca", "brandOwner", "brand_owner", "comparable_parcial",
         "Propietario de marca; en OFF a menudo vacío"],
        ["ingredientes", "ingredients", "ingredients_text", "comparable",
         "Lista de ingredientes en texto libre"],
        ["grasas", "nutrient 204", "fat_100g", "comparable",
         "Grasas por 100 g/ml (si la base coincide)"],
        ["proteinas", "nutrient 203", "proteins_100g", "comparable",
         "Proteínas por 100 g/ml"],
        ["azucares", "nutrient 269", "sugars_100g", "comparable",
         "Azúcares por 100 g/ml"],
        ["energia_kcal", "nutrient 208", "energy-kcal_100g", "comparable",
         "Energía en kcal por 100 g/ml"],
        ["energia_kj", "nutrient 268", "energy-kj_100g", "comparable_parcial",
         "USDA Branded casi nunca trae kJ; OFF sí con frecuencia"],
        ["fecha_actualizacion", "modifiedDate", "last_modified_t", "comparable_parcial",
         "Fechas con formatos distintos"],
        ["categoria", "foodCategory", "compared_to_category / categories",
         "parecido_no_equivalente",
         "Taxonomías distintas; no se pueden igualar automáticamente"],
        ["termino_busqueda", "nuestro query de búsqueda",
         "categories_tags_en usada al extraer", "parecido_no_equivalente",
         "Es metadato de extracción, no un campo de la ficha"],
        ["racion_tamano", "servingSize", "(no pedido en nuestra extracción OFF)",
         "solo_usda", "Tamaño de ración numérico"],
        ["racion_unidad", "servingSizeUnit",
         "nutrition_data_per / serving_size (distinto)", "solo_usda_parcial",
         "En OFF pedimos base_declarada y racion_texto"],
        ["fecha_publicacion", "publishedDate", "-", "solo_usda",
         "Fecha de publicación en FoodData Central"],
        ["id_fuente (fdcId)", "fdcId", "code (mismo que GTIN)", "solo_usda",
         "Identificador interno USDA; no es el GTIN"],
        ["categorias_todas", "-", "categories", "solo_off",
         "Jerarquía completa de categorías OFF"],
        ["base_declarada", "-", "nutrition_data_per", "solo_off",
         "Indica si los nutrientes son por 100g o 100ml"],
        ["cantidad_envase", "-", "quantity", "solo_off",
         "Texto de cantidad/envase"],
        ["fecha_creacion", "-", "created_t", "solo_off",
         "Fecha de alta en Open Food Facts"],
        ["alergenos", "no solicitado", "allergens / allergens_tags",
         "no_solicitado_en_extraccion", "Existe en OFF; nuestro script no lo pidió"],
        ["nutriscore / nova / ecoscore", "no aplica igual",
         "nutriscore_grade, nova_group...", "no_solicitado_en_extraccion",
         "Disponibles en OFF; no extraídos"],
        ["mas nutrientes", "calcium, fiber, sodium...", "otros nutriments",
         "no_solicitado_en_extraccion",
         "Las APIs tienen más nutrientes de los que pedimos"],
        ["imagenes", "no usado", "image_url...", "no_solicitado_en_extraccion",
         "OFF ofrece imágenes; fuera del alcance de este estudio"],
    ]
    return pd.DataFrame(
        filas,
        columns=[
            "campo_proyecto",
            "origen_usda",
            "origen_openfoodfacts",
            "tipo_equivalencia",
            "comentario",
        ],
    )


def porcentaje(parte, total):
    if total == 0:
        return 0.0
    return round(100.0 * parte / total, 2)


def contar_no_vacios(df, columna):
    cantidad = (~df[columna].map(esta_vacio)).sum()
    return cantidad, porcentaje(cantidad, len(df))


def crear_cobertura(df, fuente):
    total = len(df)
    validos = (df["estado_codigo"] == "valido").sum()
    unicos_validos = df.loc[df["estado_codigo"] == "valido", "gtin14"].nunique()

    resultado = {
        "fuente": fuente,
        "productos_totales": total,
        "codigos_validos_filas": int(validos),
        "codigos_validos_unicos": int(unicos_validos),
        "codigos_invalidos_o_vacios": int(total - validos),
    }

    for nombre, columna in CAMPOS_COBERTURA_BASE:
        cantidad, pct = contar_no_vacios(df, columna)
        resultado["con_" + nombre] = int(cantidad)
        resultado["pct_" + nombre] = pct

    con_nutriente = (
        (~df["grasas"].map(esta_vacio))
        | (~df["proteinas"].map(esta_vacio))
        | (~df["azucares"].map(esta_vacio))
        | (~df["energia_kcal"].map(esta_vacio))
        | (~df["energia_kj"].map(esta_vacio))
    )
    n_nutri = int(con_nutriente.sum())
    resultado["con_alguna_info_nutricional"] = n_nutri
    resultado["pct_alguna_info_nutricional"] = porcentaje(n_nutri, total)

    for nombre, columna in CAMPOS_COBERTURA_NUTRI:
        cantidad, pct = contar_no_vacios(df, columna)
        resultado["con_" + nombre] = int(cantidad)
        resultado["pct_" + nombre] = pct

    return resultado


# --- Análisis A: intersección de CSV ---------------------------------------

def analisis_a(usda, off):
    g_usda = set(gtin_unicos_validos(usda))
    g_off = set(gtin_unicos_validos(off))
    comunes = sorted(g_usda & g_off)

    filas = []
    for gtin in comunes:
        filas.append({
            "gtin14": gtin,
            "en_csv_usda": True,
            "en_csv_openfoodfacts": True,
            "origen_coincidencia": "interseccion_csv",
        })

    resumen = {
        "gtin_validos_unicos_usda": len(g_usda),
        "gtin_validos_unicos_off": len(g_off),
        "gtin_en_ambos_csv": len(comunes),
        "pct_sobre_usda": porcentaje(len(comunes), len(g_usda)),
        "pct_sobre_off": porcentaje(len(comunes), len(g_off)),
    }
    return pd.DataFrame(filas), resumen, comunes


# --- Análisis B: exportación OFF -------------------------------------------

def cargar_progreso():
    ruta = CARPETA / "resultados_consultas_gtin.csv"
    if ruta.exists():
        df = pd.read_csv(ruta, dtype=str)
        for col in COLUMNAS_PROGRESO:
            if col not in df.columns:
                df[col] = None
        return df[COLUMNAS_PROGRESO]
    return pd.DataFrame(columns=COLUMNAS_PROGRESO)


def guardar_progreso(df):
    CARPETA.mkdir(parents=True, exist_ok=True)
    df.to_csv(CARPETA / "resultados_consultas_gtin.csv", index=False, encoding="utf-8")


def fila_vacia_progreso(gtin, codigo, resultado, origen, nota):
    fila = {col: "" for col in COLUMNAS_PROGRESO}
    fila["gtin14"] = gtin
    fila["codigo_consultado"] = codigo
    fila["resultado"] = resultado
    fila["origen_registro"] = origen
    fila["nota"] = nota
    return fila


def sembrar_desde_archivo(progreso, gtin_usda):
    """Reutiliza encontrado/no_encontrado del experimento antiguo si el GTIN sigue vigente."""
    if not RUTA_ARCHIVO_PROGRESO.exists():
        return progreso

    antiguo = pd.read_csv(RUTA_ARCHIVO_PROGRESO, dtype=str)
    ya = set(progreso["gtin14"].dropna())
    nuevas = []

    for _, fila in antiguo.iterrows():
        info = analizar_codigo(fila.get("codigo"))
        gtin = info["gtin14"]
        if gtin is None or gtin not in gtin_usda or gtin in ya:
            continue

        resultado = texto_limpio(fila.get("resultado")).lower()
        if resultado not in ("encontrado", "no_encontrado"):
            continue

        if resultado == "encontrado":
            estado = "pendiente_detalle"
            nota = "Antes encontrado en archive; falta detalle OFF para comparar"
        else:
            estado = "no_encontrado"
            nota = "Reutilizado de archive/data/processed/codigos_consultados.csv"

        nuevas.append(
            fila_vacia_progreso(
                gtin, info["codigo_original"], estado, "archive_previo", nota
            )
        )
        ya.add(gtin)

    if len(nuevas) > 0:
        progreso = pd.concat([progreso, pd.DataFrame(nuevas)], ignore_index=True)
    return progreso


def extraer_campos_off(producto):
    if not producto:
        return {}
    nutrientes = producto.get("nutriments") or {}
    return {
        "nombre_off": texto_limpio(producto.get("product_name")),
        "marca_off": texto_limpio(producto.get("brands")),
        "categoria_off": texto_limpio(
            producto.get("compared_to_category") or producto.get("categories")
        ),
        "cantidad_envase_off": texto_limpio(producto.get("quantity")),
        "ingredientes_off": texto_limpio(producto.get("ingredients_text")),
        "grasas_off": nutrientes.get("fat_100g"),
        "proteinas_off": nutrientes.get("proteins_100g"),
        "azucares_off": nutrientes.get("sugars_100g"),
        "energia_kcal_off": nutrientes.get("energy-kcal_100g"),
        "energia_kj_off": nutrientes.get("energy-kj_100g"),
        "fecha_actualizacion_off": producto.get("last_modified_t"),
    }


def codigo_para_consulta(usda, gtin14):
    """Usa el código original de USDA (sin rellenar a 14)."""
    filas = usda[(usda["gtin14"] == gtin14) & (usda["estado_codigo"] == "valido")]
    if len(filas) == 0:
        return gtin14
    return filas.iloc[0]["codigo_barras"]


def fila_resultado(gtin, codigo, resultado, http_status, producto, nota):
    campos = extraer_campos_off(producto)
    return {
        "gtin14": gtin,
        "codigo_consultado": codigo,
        "resultado": resultado,
        "http_status": http_status,
        "nombre_off": campos.get("nombre_off", ""),
        "marca_off": campos.get("marca_off", ""),
        "categoria_off": campos.get("categoria_off", ""),
        "cantidad_envase_off": campos.get("cantidad_envase_off", ""),
        "ingredientes_off": campos.get("ingredientes_off", ""),
        "grasas_off": campos.get("grasas_off", ""),
        "proteinas_off": campos.get("proteinas_off", ""),
        "azucares_off": campos.get("azucares_off", ""),
        "energia_kcal_off": campos.get("energia_kcal_off", ""),
        "energia_kj_off": campos.get("energia_kj_off", ""),
        "fecha_actualizacion_off": campos.get("fecha_actualizacion_off", ""),
        "origen_registro": "exportacion_csv",
        "nota": nota,
    }


def listar_pendientes(usda, progreso):
    """GTIN USDA válidos que aún no están en encontrado/no_encontrado."""
    gtin_usda = gtin_unicos_validos(usda)
    progreso = sembrar_desde_archivo(progreso, set(gtin_usda))

    hechos = set(
        progreso.loc[
            progreso["resultado"].isin(["encontrado", "no_encontrado"]),
            "gtin14",
        ].dropna()
    )

    pendientes = []
    for gtin in gtin_usda:
        if gtin not in hechos:
            pendientes.append(gtin)

    decir(f"GTIN USDA válidos únicos: {len(gtin_usda)}")
    decir(f"Ya resueltos (encontrado/no_encontrado): {len(hechos)}")
    decir(f"Pendientes de consulta: {len(pendientes)}")
    return progreso, pendientes


def descargar_exportacion_csv():
    """Descarga el CSV.gz oficial si aún no está en disco."""
    CARPETA.mkdir(parents=True, exist_ok=True)
    if RUTA_EXPORT_CSV.exists() and RUTA_EXPORT_CSV.stat().st_size > 1_000_000:
        decir(f"Exportación ya disponible: {RUTA_EXPORT_CSV.name}")
        return True

    temporal = RUTA_EXPORT_CSV.with_suffix(".csv.gz.part")
    decir("Descargando exportación oficial Open Food Facts (~1,5 GB)...")
    decir(f"URL: {URL_EXPORT_CSV}")

    try:
        with requests.get(
            URL_EXPORT_CSV, headers={"User-Agent": USER_AGENT}, stream=True, timeout=120
        ) as respuesta:
            if respuesta.status_code != 200:
                decir(f"No se pudo descargar: HTTP {respuesta.status_code}")
                return False

            total = respuesta.headers.get("content-length")
            total = int(total) if total else None
            escrito = 0
            with open(temporal, "wb") as salida:
                for trozo in respuesta.iter_content(chunk_size=1024 * 1024):
                    if not trozo:
                        continue
                    salida.write(trozo)
                    escrito = escrito + len(trozo)
                    if total and escrito % (20 * 1024 * 1024) < 1024 * 1024:
                        pct = 100 * escrito / total
                        decir(f"  descargado {escrito // (1024 * 1024)} MB ({pct:.1f}%)")

        with gzip.open(temporal, "rt", encoding="utf-8", errors="replace") as prueba:
            cabecera = prueba.readline()
            if "code" not in cabecera:
                decir("El archivo descargado no parece el CSV de Open Food Facts")
                return False

        temporal.replace(RUTA_EXPORT_CSV)
        decir(f"Descarga completada: {RUTA_EXPORT_CSV.name}")
        return True
    except requests.RequestException as error:
        decir(f"Error de descarga: {type(error).__name__}: {error}")
        return False
    except OSError as error:
        decir(f"Error de archivo: {error}")
        return False


def valor_celda(partes, indice):
    if indice >= len(partes):
        return ""
    return partes[indice]


def completar_con_exportacion(usda, progreso, pendientes):
    """Cruza pendientes con el CSV oficial, línea a línea."""
    if not descargar_exportacion_csv():
        return progreso, 0

    pendientes_set = set(pendientes)
    codigo_por_gtin = {}
    for gtin in pendientes:
        codigo_por_gtin[gtin] = str(codigo_para_consulta(usda, gtin))

    decir("Recorriendo exportación (solo pendientes)...")
    hallados = {}
    lineas = 0

    with gzip.open(RUTA_EXPORT_CSV, "rt", encoding="utf-8", errors="replace") as fichero:
        cabecera = fichero.readline().rstrip("\n").split("\t")
        try:
            i_code = cabecera.index("code")
            i_name = cabecera.index("product_name")
            i_brands = cabecera.index("brands")
            i_cat = cabecera.index("categories")
            i_qty = cabecera.index("quantity")
            i_ing = cabecera.index("ingredients_text")
            i_fat = cabecera.index("fat_100g")
            i_prot = cabecera.index("proteins_100g")
            i_sug = cabecera.index("sugars_100g")
            i_kcal = cabecera.index("energy-kcal_100g")
            i_kj = cabecera.index("energy-kj_100g")
            i_mod = cabecera.index("last_modified_t")
        except ValueError as error:
            decir(f"Falta una columna en el CSV: {error}")
            return progreso, 0

        for linea in fichero:
            lineas = lineas + 1
            partes = linea.rstrip("\n").split("\t")
            if len(partes) <= i_code:
                continue

            code = partes[i_code].strip()
            if code == "" or not code.isdigit():
                continue

            gtin = code.zfill(14)
            if gtin not in pendientes_set:
                continue

            hallados[gtin] = {
                "product_name": valor_celda(partes, i_name),
                "brands": valor_celda(partes, i_brands),
                "categories": valor_celda(partes, i_cat),
                "compared_to_category": "",
                "quantity": valor_celda(partes, i_qty),
                "ingredients_text": valor_celda(partes, i_ing),
                "nutriments": {
                    "fat_100g": valor_celda(partes, i_fat) or None,
                    "proteins_100g": valor_celda(partes, i_prot) or None,
                    "sugars_100g": valor_celda(partes, i_sug) or None,
                    "energy-kcal_100g": valor_celda(partes, i_kcal) or None,
                    "energy-kj_100g": valor_celda(partes, i_kj) or None,
                },
                "last_modified_t": valor_celda(partes, i_mod),
            }

            if lineas % 500000 == 0:
                decir(f"  líneas leídas: {lineas} | hallados: {len(hallados)}")

    decir(f"Lectura terminada: {lineas} líneas | hallados: {len(hallados)}")

    nuevas = []
    for gtin in pendientes:
        codigo = codigo_por_gtin[gtin]
        if gtin in hallados:
            fila = fila_resultado(
                gtin, codigo, "encontrado", "export_csv", hallados[gtin], ""
            )
        else:
            fila = fila_resultado(
                gtin,
                codigo,
                "no_encontrado",
                "export_csv",
                None,
                "no aparece en la exportación oficial CSV",
            )
        nuevas.append(fila)

    progreso = progreso[~progreso["gtin14"].isin(pendientes_set)]
    progreso = pd.concat([progreso, pd.DataFrame(nuevas)], ignore_index=True)
    guardar_progreso(progreso)

    decir(f"Pendientes resueltos en esta pasada: {len(nuevas)}")
    return progreso, len(nuevas)


def ejecutar_consultas(usda, progreso):
    """Completa pendientes con la exportación CSV. No repite resueltos."""
    progreso, pendientes = listar_pendientes(usda, progreso)
    if len(pendientes) == 0:
        decir("No hay códigos pendientes.")
        return progreso, 0
    decir("Método: exportación CSV oficial")
    return completar_con_exportacion(usda, progreso, pendientes)


# --- Comparación de identidades --------------------------------------------

def diferencia_nutriente(a, b, margen):
    na = a_numero(a)
    nb = a_numero(b)
    if na is None or nb is None:
        return None
    return abs(na - nb) > margen


def clasificar_identidad(usda_fila, off_campos, origen):
    """Compara ficha USDA con datos OFF del mismo GTIN. No fusiona."""
    nombre_u = usda_fila.get("nombre")
    nombre_o = off_campos.get("nombre_off")
    marca_u = usda_fila.get("marca")
    marca_o = off_campos.get("marca_off")

    nombre_u_ok = not esta_vacio(nombre_u)
    nombre_o_ok = not esta_vacio(nombre_o)
    marca_u_ok = not esta_vacio(marca_u)
    marca_o_ok = not esta_vacio(marca_o)

    if nombre_u_ok and nombre_o_ok:
        nombres_solapan = solapan(nombre_u, nombre_o)
    else:
        nombres_solapan = None

    if marca_u_ok and marca_o_ok:
        marcas_solapan = solapan(marca_u, marca_o)
    else:
        marcas_solapan = None

    diffs = []
    for campo_u, campo_o, margen in [
        ("grasas", "grasas_off", 5),
        ("proteinas", "proteinas_off", 5),
        ("azucares", "azucares_off", 5),
        ("energia_kcal", "energia_kcal_off", 50),
    ]:
        if diferencia_nutriente(usda_fila.get(campo_u), off_campos.get(campo_o), margen):
            diffs.append(campo_u)

    if nombres_solapan is False and marcas_solapan is False:
        clase = "identidad_incompatible"
        motivo = "Nombre y marca no compatibles pese a compartir GTIN"
    elif nombres_solapan is False and marca_u_ok and marca_o_ok and marcas_solapan is False:
        clase = "identidad_incompatible"
        motivo = "Marcas distintas y nombres sin solape"
    elif len(diffs) >= 3 and nombres_solapan is False:
        clase = "identidad_incompatible"
        motivo = "Varios nutrientes muy distintos y nombres sin solape"
    elif nombres_solapan is True or marcas_solapan is True:
        if len(diffs) >= 3:
            clase = "identidad_dudosa"
            motivo = "Hay solape comercial, pero varios nutrientes discrepan mucho"
        else:
            clase = "identidad_compatible"
            motivo = "Mismo GTIN e información comercial compatible"
    elif not nombre_u_ok or not nombre_o_ok:
        clase = "identidad_dudosa"
        motivo = "Faltan nombres para confirmar la identidad comercial"
    else:
        clase = "identidad_dudosa"
        motivo = "Datos insuficientes o parcialmente contradictorios"

    return {
        "gtin14": usda_fila.get("gtin14"),
        "codigo_usda": usda_fila.get("codigo_barras"),
        "origen_coincidencia": origen,
        "nombre_usda": nombre_u,
        "nombre_off": nombre_o,
        "marca_usda": marca_u,
        "marca_off": marca_o,
        "categoria_usda": usda_fila.get("categoria"),
        "categoria_off": off_campos.get("categoria_off"),
        "presentacion_usda": (
            texto_limpio(usda_fila.get("racion_tamano"))
            + " "
            + texto_limpio(usda_fila.get("racion_unidad"))
        ),
        "presentacion_off": off_campos.get("cantidad_envase_off"),
        "ingredientes_usda": usda_fila.get("ingredientes"),
        "ingredientes_off": off_campos.get("ingredientes_off"),
        "grasas_usda": usda_fila.get("grasas"),
        "grasas_off": off_campos.get("grasas_off"),
        "proteinas_usda": usda_fila.get("proteinas"),
        "proteinas_off": off_campos.get("proteinas_off"),
        "azucares_usda": usda_fila.get("azucares"),
        "azucares_off": off_campos.get("azucares_off"),
        "energia_kcal_usda": usda_fila.get("energia_kcal"),
        "energia_kcal_off": off_campos.get("energia_kcal_off"),
        "fecha_usda": usda_fila.get("fecha_actualizacion"),
        "fecha_off": off_campos.get("fecha_actualizacion_off"),
        "nombres_solapan": nombres_solapan,
        "marcas_solapan": marcas_solapan,
        "nutrientes_con_gran_diferencia": ", ".join(diffs),
        "clase_identidad": clase,
        "motivo": motivo,
    }


def campos_off_desde_serie(fila, mapa):
    """Construye el diccionario OFF a partir de una fila y un mapa de columnas."""
    campos = {}
    for destino, origen in mapa.items():
        campos[destino] = fila.get(origen)
    return campos


MAPA_OFF_CSV = {
    "nombre_off": "nombre",
    "marca_off": "marca",
    "categoria_off": "categoria",
    "cantidad_envase_off": "cantidad_envase",
    "ingredientes_off": "ingredientes",
    "grasas_off": "grasas",
    "proteinas_off": "proteinas",
    "azucares_off": "azucares",
    "energia_kcal_off": "energia_kcal",
    "energia_kj_off": "energia_kj",
    "fecha_actualizacion_off": "fecha_actualizacion",
}

MAPA_OFF_PROGRESO = {
    "nombre_off": "nombre_off",
    "marca_off": "marca_off",
    "categoria_off": "categoria_off",
    "cantidad_envase_off": "cantidad_envase_off",
    "ingredientes_off": "ingredientes_off",
    "grasas_off": "grasas_off",
    "proteinas_off": "proteinas_off",
    "azucares_off": "azucares_off",
    "energia_kcal_off": "energia_kcal_off",
    "energia_kj_off": "energia_kj_off",
    "fecha_actualizacion_off": "fecha_actualizacion_off",
}


def comparar_coincidencias(usda, off, comunes_csv, progreso):
    comparaciones = []

    # 1) Coincidencias del análisis A (ambos CSV)
    for gtin in comunes_csv:
        u = usda[(usda["gtin14"] == gtin) & (usda["estado_codigo"] == "valido")].iloc[0]
        o = off[(off["gtin14"] == gtin) & (off["estado_codigo"] == "valido")].iloc[0]
        off_campos = campos_off_desde_serie(o, MAPA_OFF_CSV)
        comparaciones.append(clasificar_identidad(u, off_campos, "interseccion_csv"))

    # 2) Encontrados por consulta OFF, sin duplicar los del CSV
    encontrados = progreso[progreso["resultado"] == "encontrado"]
    for _, fila in encontrados.iterrows():
        gtin = fila.get("gtin14")
        if gtin in comunes_csv:
            continue
        filas_u = usda[(usda["gtin14"] == gtin) & (usda["estado_codigo"] == "valido")]
        if len(filas_u) == 0:
            continue
        off_campos = campos_off_desde_serie(fila, MAPA_OFF_PROGRESO)
        comparaciones.append(
            clasificar_identidad(filas_u.iloc[0], off_campos, "consulta_api_off")
        )

    return pd.DataFrame(comparaciones)


# --- Resumen ---------------------------------------------------------------

def crear_resumen(cobertura, resumen_a, progreso, comparacion, consultas_hechas):
    encontrados = (progreso["resultado"] == "encontrado").sum()
    no_encontrados = (progreso["resultado"] == "no_encontrado").sum()
    errores = (progreso["resultado"] == "error_consulta").sum()
    pendientes_detalle = (progreso["resultado"] == "pendiente_detalle").sum()

    if len(comparacion) > 0:
        compatibles = (comparacion["clase_identidad"] == "identidad_compatible").sum()
        dudosos = (comparacion["clase_identidad"] == "identidad_dudosa").sum()
        incompatibles = (comparacion["clase_identidad"] == "identidad_incompatible").sum()
    else:
        compatibles = 0
        dudosos = 0
        incompatibles = 0

    cov = {c["fuente"]: c for c in cobertura}

    filas = [
        ["productos_usda", cov["USDA"]["productos_totales"],
         "Filas en data/raw/usda_1000.csv"],
        ["productos_openfoodfacts", cov["OpenFoodFacts"]["productos_totales"],
         "Filas en data/raw/openfoodfacts_1000.csv"],
        ["gtin_validos_unicos_usda", cov["USDA"]["codigos_validos_unicos"],
         "GTIN con formato y dígito GS1 correctos"],
        ["gtin_validos_unicos_off", cov["OpenFoodFacts"]["codigos_validos_unicos"],
         "GTIN válidos en la muestra OFF"],
        ["coincidencias_entre_csv", resumen_a["gtin_en_ambos_csv"],
         "Análisis A: intersección de nuestras muestras"],
        ["pct_coincidencias_csv_sobre_usda", resumen_a["pct_sobre_usda"],
         "% de GTIN USDA válidos también en CSV OFF"],
        ["pct_coincidencias_csv_sobre_off", resumen_a["pct_sobre_off"],
         "% de GTIN OFF válidos también en CSV USDA"],
        ["consultas_api_esta_ejecucion", consultas_hechas,
         "Consultas nuevas hechas ahora"],
        ["consultas_resultado_encontrado", int(encontrados),
         "GTIN USDA encontrados en OFF (API o detalle)"],
        ["consultas_resultado_no_encontrado", int(no_encontrados),
         "GTIN USDA no presentes en OFF"],
        ["consultas_resultado_error", int(errores),
         "Fallos de API; NO cuentan como ausencia"],
        ["consultas_pendiente_detalle", int(pendientes_detalle),
         "Antes encontrados; falta/quedó detalle"],
        ["identidades_compatibles", int(compatibles),
         "Mismo GTIN e info comercial compatible"],
        ["identidades_dudosas", int(dudosos),
         "Mismo GTIN pero datos insuficientes/contradictorios"],
        ["identidades_incompatibles", int(incompatibles),
         "Evidencia de fichas comerciales incompatibles"],
        ["pct_ingredientes_usda", cov["USDA"]["pct_ingredientes"],
         "Cobertura de ingredientes en USDA"],
        ["pct_ingredientes_off", cov["OpenFoodFacts"]["pct_ingredientes"],
         "Cobertura de ingredientes en OFF"],
        ["pct_marca_usda", cov["USDA"]["pct_marca"],
         "Cobertura de marca en USDA"],
        ["pct_marca_off", cov["OpenFoodFacts"]["pct_marca"],
         "Cobertura de marca en OFF"],
        ["pct_nutricion_usda", cov["USDA"]["pct_alguna_info_nutricional"],
         "Algún nutriente presente en USDA"],
        ["pct_nutricion_off", cov["OpenFoodFacts"]["pct_alguna_info_nutricional"],
         "Algún nutriente presente en OFF"],
    ]
    return pd.DataFrame(filas, columns=["metrica", "valor", "comentario"])


# --- Main ------------------------------------------------------------------

def main():
    CARPETA.mkdir(parents=True, exist_ok=True)

    decir("== 1. Lectura de CSV (sin modificarlos)")
    usda = preparar_fuente(RUTA_USDA, "USDA")
    off = preparar_fuente(RUTA_OFF, "OpenFoodFacts")
    decir(f"USDA: {len(usda)} filas | OFF: {len(off)} filas")

    decir("\n== 2. Campos comunes y cobertura")
    campos = crear_campos_comunes()
    cobertura = [
        crear_cobertura(usda, "USDA"),
        crear_cobertura(off, "OpenFoodFacts"),
    ]
    cobertura_df = pd.DataFrame(cobertura)

    decir("\n== 3. Análisis A: coincidencias entre CSV")
    coincidencias_df, resumen_a, comunes_csv = analisis_a(usda, off)
    decir(f"GTIN en ambos CSV: {resumen_a['gtin_en_ambos_csv']}")

    decir("\n== 4. Análisis B: consultas a Open Food Facts (exportación)")
    progreso = cargar_progreso()
    progreso, consultas_hechas = ejecutar_consultas(usda, progreso)
    guardar_progreso(progreso)

    resueltos = set(
        progreso.loc[
            progreso["resultado"].isin(["encontrado", "no_encontrado"]),
            "gtin14",
        ].dropna()
    )
    todos = set(gtin_unicos_validos(usda))
    faltan = sorted(todos - resueltos)
    decir(f"GTIN USDA aún sin resultado definitivo: {len(faltan)}")

    decir("\n== 5. Comparación de identidades (sin fusionar)")
    comparacion = comparar_coincidencias(usda, off, comunes_csv, progreso)
    if len(comparacion) > 0:
        decir(comparacion["clase_identidad"].value_counts().to_string())
    else:
        decir("No hay coincidencias para comparar todavía.")

    decir("\n== 6. Guardar resultados")
    resumen = crear_resumen(cobertura, resumen_a, progreso, comparacion, consultas_hechas)
    resumen.loc[len(resumen)] = [
        "gtin_usda_pendientes_consulta",
        len(faltan),
        "Quedan por consultar o con error/pendiente_detalle",
    ]

    # CSV activos del estudio (evidencia costosa / necesaria)
    coincidencias_df.to_csv(CARPETA / "coincidencias_gtin.csv", index=False, encoding="utf-8")
    progreso.to_csv(CARPETA / "resultados_consultas_gtin.csv", index=False, encoding="utf-8")
    comparacion.to_csv(
        CARPETA / "comparacion_productos_coincidentes.csv", index=False, encoding="utf-8"
    )
    # Auxiliares regenerables: solo se imprimen; copia opcional en archive si hace falta
    decir("(campos_comunes / cobertura / resumen se muestran abajo; no se escriben como CSV activos)")
    decir(campos.to_string(index=False))
    decir(cobertura_df.to_string(index=False))
    decir(f"Archivos activos en {CARPETA.relative_to(RAIZ)}")
    decir(resumen.to_string(index=False))


def resumen_cifras():
    """Lee resultados ya guardados e imprime conteos (no relanza el estudio)."""
    inc = pd.read_csv(RAIZ / "data/processed/incidencias_calidad.csv", dtype=str)
    cons = pd.read_csv(CARPETA / "resultados_consultas_gtin.csv", dtype=str)
    comp = pd.read_csv(CARPETA / "comparacion_productos_coincidentes.csv", dtype=str)
    usda = pd.read_csv(RUTA_USDA, dtype=str)
    off = pd.read_csv(RUTA_OFF, dtype=str)
    val = RAIZ / "data/processed/validacion_manual.csv"

    print("USDA filas", len(usda), "cols", len(usda.columns))
    print("OFF filas", len(off), "cols", len(off.columns))
    print("Incidencias", len(inc))
    print(
        "Productos afectados",
        inc[["fuente", "id_fuente"]].drop_duplicates().shape[0],
    )
    print("Consultas GTIN", len(cons))
    print(cons["resultado"].value_counts().to_string())
    print("Comparacion", len(comp))
    print(comp["clase_identidad"].value_counts().to_string())
    print("Reglas kj:")
    print(
        inc[inc["regla"].str.startswith("kj_kcal", na=False)]["regla"]
        .value_counts()
        .to_string()
    )
    if val.exists():
        v = pd.read_csv(val, dtype=str)
        print("Validacion manual filas", len(v))
        if "valoracion_humana" in v.columns:
            print(v["valoracion_humana"].value_counts().to_string())


if __name__ == "__main__":
    import sys

    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "help"):
        print("Uso: python src/estudiar_fuentes.py [resumen|estudio]")
        sys.exit(0 if args else 1)
    modo = args[0].lower()
    if modo == "resumen":
        resumen_cifras()
    elif modo == "estudio":
        main()
    else:
        print(f"Modo desconocido: {modo}")
        sys.exit(1)
