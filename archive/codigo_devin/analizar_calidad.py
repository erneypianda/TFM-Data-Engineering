"""
Script 3: análisis de calidad de las fichas de producto.

Lee los dos CSV de data/raw/, analiza cada fuente POR SEPARADO y genera:
- data/processed/productos_normalizados.csv  -> productos con columnas comunes
- data/processed/incidencias_calidad.csv     -> una fila por incidencia detectada
- data/processed/resumen_calidad.csv         -> recuento por fuente, tipo y regla

Cada incidencia se clasifica en uno de tres tipos:
- error_verificable : incumple una regla objetiva (p. ej. valor negativo,
                      dígito de control del código de barras incorrecto).
- dato_faltante     : falta un dato (nombre, ingredientes, nutrientes...).
- anomalia_revision : algo sospechoso que una persona debería revisar
                      (p. ej. energía baja respecto a los macronutrientes).

Importante: este script NO corrige ni convierte valores nutricionales.
Solo normaliza la forma de escribir las unidades ("G", "GRM" -> "g").
"""

from pathlib import Path

import pandas as pd

# --- Configuración ---------------------------------------------------------

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS_ENTRADA = {
    "USDA": RAIZ / "data" / "raw" / "usda_1000.csv",
    "OpenFoodFacts": RAIZ / "data" / "raw" / "openfoodfacts_1000.csv",
}
CARPETA_SALIDA = RAIZ / "data" / "processed"

# Tipos de incidencia
ERROR = "error_verificable"
FALTANTE = "dato_faltante"
ANOMALIA = "anomalia_revision"

# Campos nutricionales y la unidad que esperamos en cada uno
UNIDAD_ESPERADA = {
    "grasas": "g",
    "proteinas": "g",
    "azucares": "g",
    "energia_kcal": "kcal",
    "energia_kj": "kj",
}
MACRONUTRIENTES = ["grasas", "proteinas", "azucares"]

# Formas de escribir cada unidad que aparecen en las APIs -> forma normalizada
UNIDADES_CONOCIDAS = {
    "g": "g", "gm": "g", "grm": "g",
    "mg": "mg",
    "ug": "µg", "µg": "µg", "mcg": "µg",
    "kcal": "kcal",
    "kj": "kj",
    "ml": "ml", "mlt": "ml",
    "iu": "iu",
}

# Longitudes válidas de un código GTIN (EAN-8, UPC-A, EAN-13, GTIN-14)
LONGITUDES_GTIN = [8, 12, 13, 14]

# Tolerancias para las reglas de energía (explicadas en cada función)
TOLERANCIA_ENERGIA = 0.7       # la energía declarada no debería ser < 70 % de la mínima
MARGEN_ENERGIA_KCAL = 20       # margen absoluto para redondeos de etiqueta
KJ_POR_KCAL_MIN = 3.9          # 1 kcal = 4,184 kJ; aceptamos entre 3,9 y 4,5
KJ_POR_KCAL_MAX = 4.5


# --- Funciones de ayuda ----------------------------------------------------

def esta_vacio(valor):
    """True si el valor está vacío (NaN, None o texto en blanco)."""
    if valor is None or pd.isna(valor):
        return True
    return str(valor).strip() == ""


def a_numero(valor):
    """Convierte texto a número. Devuelve None si está vacío o no es numérico."""
    if esta_vacio(valor):
        return None
    try:
        return float(valor)
    except ValueError:
        return None


def normalizar_unidad(valor):
    """Escribe la unidad de forma homogénea. Si no se conoce, la devuelve en minúsculas."""
    if esta_vacio(valor):
        return None
    texto = str(valor).strip().lower()
    return UNIDADES_CONOCIDAS.get(texto, texto)


def calcular_base(fila, fuente):
    """Devuelve la base a la que se refieren los nutrientes ('100 g', '100 ml') o None."""
    if fuente == "OpenFoodFacts":
        # Los campos *_100g de Open Food Facts son por 100 g, salvo que el
        # producto declare sus nutrientes por 100 ml (bebidas).
        if str(fila.get("base_declarada")).strip().lower() == "100ml":
            return "100 ml"
        return "100 g"

    # USDA Branded: nutrientes por 100 g o 100 ml según la unidad de la ración
    unidad = normalizar_unidad(fila.get("racion_unidad"))
    if unidad == "g":
        return "100 g"
    if unidad == "ml":
        return "100 ml"
    return None


def digito_control_correcto(codigo):
    """Comprueba el dígito de control de un GTIN (algoritmo estándar GS1)."""
    digitos = [int(c) for c in codigo]
    cuerpo = digitos[:-1]
    control = digitos[-1]

    # Desde la derecha, los dígitos se multiplican alternativamente por 3 y por 1
    suma = 0
    for posicion, digito in enumerate(reversed(cuerpo)):
        if posicion % 2 == 0:
            suma += digito * 3
        else:
            suma += digito
    esperado = (10 - suma % 10) % 10
    return esperado == control


def codigo_gtin14(codigo):
    """Devuelve el código con 14 dígitos (ceros a la izquierda) si su formato es válido."""
    if esta_vacio(codigo):
        return None
    texto = str(codigo).strip()
    if texto.isdigit() and len(texto) in LONGITUDES_GTIN:
        return texto.zfill(14)
    return None


def crear_incidencia(fila, campo, valor, regla, tipo, motivo):
    """Crea un diccionario con la información de una incidencia."""
    return {
        "fuente": fila["fuente"],
        "id_fuente": fila["id_fuente"],
        "codigo_barras": fila["codigo_barras"],
        "nombre": fila["nombre"],
        "campo": campo,
        "valor_observado": valor,
        "regla": regla,
        "tipo": tipo,
        "motivo": motivo,
    }


# Columnas del CSV de incidencias (sirve también si no hay ninguna incidencia)
COLUMNAS_INCIDENCIA = ["fuente", "id_fuente", "codigo_barras", "nombre", "campo",
                       "valor_observado", "regla", "tipo", "motivo"]


# --- Normalización ---------------------------------------------------------

def normalizar_producto(fila, fuente):
    """Crea una fila con las columnas comunes a las dos fuentes.

    Los valores nutricionales se copian tal cual (solo se pasan a número).
    """
    producto = {
        "fuente": fuente,
        "id_fuente": fila.get("id_fuente"),
        "codigo_barras": fila.get("codigo_barras"),
        "codigo_gtin14": codigo_gtin14(fila.get("codigo_barras")),
        "nombre": fila.get("nombre"),
        "marca": fila.get("marca"),
        "propietario_marca": fila.get("propietario_marca"),
        "ingredientes": fila.get("ingredientes"),
        "categoria": fila.get("categoria"),
        "termino_busqueda": fila.get("termino_busqueda"),
    }

    for campo in UNIDAD_ESPERADA:
        producto[campo] = a_numero(fila.get(campo))
        producto[campo + "_texto_original"] = fila.get(campo)
        producto[campo + "_unidad"] = normalizar_unidad(fila.get(campo + "_unidad"))

    producto["base_nutrientes"] = calcular_base(fila, fuente)
    producto["racion_unidad_original"] = fila.get("racion_unidad")
    producto["fecha_actualizacion"] = fila.get("fecha_actualizacion")
    producto["fecha_descarga"] = fila.get("fecha_descarga")
    return producto


# --- Reglas de calidad -----------------------------------------------------
# Cada regla recibe un producto normalizado y devuelve una lista de incidencias.

def regla_codigo(p):
    """Código de barras vacío, con formato inválido o con dígito de control incorrecto."""
    codigo = p["codigo_barras"]
    if esta_vacio(codigo):
        return [crear_incidencia(p, "codigo_barras", codigo, "codigo_vacio", FALTANTE,
                                 "El producto no tiene código de barras")]

    texto = str(codigo).strip()
    if not texto.isdigit():
        return [crear_incidencia(p, "codigo_barras", codigo, "codigo_no_numerico", ERROR,
                                 "Un GTIN solo puede contener dígitos")]

    if len(texto) not in LONGITUDES_GTIN:
        return [crear_incidencia(p, "codigo_barras", codigo, "codigo_longitud_invalida", ERROR,
                                 f"Tiene {len(texto)} dígitos; un GTIN tiene 8, 12, 13 o 14 "
                                 "(posible pérdida de ceros o del dígito de control)")]

    if not digito_control_correcto(texto):
        return [crear_incidencia(p, "codigo_barras", codigo, "codigo_digito_control", ERROR,
                                 "El dígito de control GS1 no coincide")]
    return []


def regla_textos(p):
    """Productos sin nombre o sin ingredientes."""
    incidencias = []
    if esta_vacio(p["nombre"]):
        incidencias.append(crear_incidencia(p, "nombre", p["nombre"], "nombre_vacio", FALTANTE,
                                            "El producto no tiene nombre"))
    if esta_vacio(p["ingredientes"]):
        incidencias.append(crear_incidencia(p, "ingredientes", p["ingredientes"],
                                            "ingredientes_vacios", FALTANTE,
                                            "El producto no tiene lista de ingredientes"))
    return incidencias


def regla_valores_numericos(p):
    """Valores que no son números o que son negativos."""
    incidencias = []
    for campo in UNIDAD_ESPERADA:
        original = p[campo + "_texto_original"]
        valor = p[campo]
        if not esta_vacio(original) and valor is None:
            incidencias.append(crear_incidencia(p, campo, original, "valor_no_numerico", ERROR,
                                                "El valor no se puede interpretar como número"))
        elif valor is not None and valor < 0:
            incidencias.append(crear_incidencia(p, campo, valor, "valor_negativo", ERROR,
                                                "Un nutriente no puede ser negativo"))
    return incidencias


def regla_unidades(p):
    """Unidades no informadas, desconocidas o incompatibles con el campo."""
    incidencias = []
    for campo, esperada in UNIDAD_ESPERADA.items():
        if p[campo] is None:
            continue  # sin valor no hay unidad que comprobar
        unidad = p[campo + "_unidad"]
        if unidad is None:
            incidencias.append(crear_incidencia(p, campo + "_unidad", unidad, "unidad_no_informada",
                                                ANOMALIA, "Hay valor pero no se indica la unidad"))
        elif unidad not in UNIDADES_CONOCIDAS.values():
            incidencias.append(crear_incidencia(p, campo + "_unidad", unidad, "unidad_desconocida",
                                                ANOMALIA, "Unidad no reconocida; no se compara ni convierte"))
        elif unidad != esperada:
            incidencias.append(crear_incidencia(p, campo + "_unidad", unidad, "unidad_incompatible",
                                                ANOMALIA, f"Se esperaba '{esperada}'; no se convierte automáticamente"))

    if p["base_nutrientes"] is None:
        incidencias.append(crear_incidencia(p, "racion_unidad", p["racion_unidad_original"],
                                            "base_referencia_desconocida", ANOMALIA,
                                            "No se puede saber si los nutrientes son por 100 g o por 100 ml"))
    return incidencias


def valor_comparable(p, campo):
    """Devuelve el valor solo si su unidad es la esperada y la base es conocida."""
    if p[campo] is None or p[campo] < 0:
        return None
    if p[campo + "_unidad"] != UNIDAD_ESPERADA[campo]:
        return None
    if p["base_nutrientes"] is None:
        return None
    return p[campo]


def tipo_segun_base(p):
    """Por 100 g superar 100 g es imposible (error). Por 100 ml podría pasar en líquidos densos."""
    if p["base_nutrientes"] == "100 g":
        return ERROR
    return ANOMALIA


def regla_maximos(p):
    """Grasas, proteínas o azúcares > 100 g, o su suma > 100 g, por 100 g/ml."""
    incidencias = []
    suma = 0
    todos_presentes = True

    for campo in MACRONUTRIENTES:
        valor = valor_comparable(p, campo)
        if valor is None:
            todos_presentes = False
            continue
        suma += valor
        if valor > 100:
            incidencias.append(crear_incidencia(p, campo, valor, "macronutriente_mayor_100",
                                                tipo_segun_base(p),
                                                f"Más de 100 g por {p['base_nutrientes']}"))

    # Los azúcares forman parte de los carbohidratos, así que grasas + proteínas
    # + azúcares nunca pueden superar el peso total (100 g).
    if todos_presentes and suma > 100:
        incidencias.append(crear_incidencia(p, "grasas+proteinas+azucares", round(suma, 2),
                                            "suma_macronutrientes_mayor_100", tipo_segun_base(p),
                                            f"La suma supera 100 g por {p['base_nutrientes']}"))
    return incidencias


def regla_energia(p):
    """Posibles inconsistencias entre energía y macronutrientes."""
    incidencias = []
    kcal = valor_comparable(p, "energia_kcal")
    kj = valor_comparable(p, "energia_kj")

    # 1) Máximo físico: la grasa pura aporta 900 kcal por 100 g.
    if kcal is not None and kcal > 900:
        incidencias.append(crear_incidencia(p, "energia_kcal", kcal, "energia_mayor_900_kcal",
                                            tipo_segun_base(p),
                                            "Ningún alimento supera 900 kcal por 100 g (grasa pura)"))

    # 2) Energía mínima según factores de Atwater: 9 kcal/g grasa, 4 kcal/g proteína y azúcar.
    #    No usamos carbohidratos totales ni fibra (no se extraen), por eso es una cota mínima.
    grasas = valor_comparable(p, "grasas")
    proteinas = valor_comparable(p, "proteinas")
    azucares = valor_comparable(p, "azucares")
    if kcal is not None and grasas is not None and proteinas is not None and azucares is not None:
        minima = 9 * grasas + 4 * proteinas + 4 * azucares
        if kcal < minima * TOLERANCIA_ENERGIA and (minima - kcal) > MARGEN_ENERGIA_KCAL:
            incidencias.append(crear_incidencia(p, "energia_kcal", kcal, "energia_baja_vs_macros",
                                                ANOMALIA,
                                                f"Energía declarada {kcal:g} kcal; solo grasas, "
                                                f"proteínas y azúcares ya suman {minima:.0f} kcal"))

    # 3) Coherencia entre kcal y kJ (1 kcal = 4,184 kJ)
    if kcal is not None and kj is not None and kcal > 0:
        ratio = kj / kcal
        if ratio < KJ_POR_KCAL_MIN or ratio > KJ_POR_KCAL_MAX:
            incidencias.append(crear_incidencia(p, "energia_kj", kj, "kj_kcal_inconsistentes",
                                                ANOMALIA,
                                                f"kJ/kcal = {ratio:.2f}; lo esperado es ~4,18"))
    return incidencias


def regla_informacion_nutricional(p):
    """Productos sin información nutricional o con información incompleta."""
    faltan = [campo for campo in MACRONUTRIENTES if p[campo] is None]
    if p["energia_kcal"] is None and p["energia_kj"] is None:
        faltan.append("energia")

    if len(faltan) == 4:
        return [crear_incidencia(p, "nutrientes", None, "sin_informacion_nutricional", FALTANTE,
                                 "No hay grasas, proteínas, azúcares ni energía")]
    if len(faltan) > 0:
        return [crear_incidencia(p, ", ".join(faltan), None, "informacion_nutricional_incompleta",
                                 FALTANTE, "Faltan: " + ", ".join(faltan))]
    return []


def regla_codigos_repetidos(productos):
    """Códigos de barras que aparecen más de una vez en la misma fuente.

    Se comparan en formato GTIN-14 para que '0123...' y '123...' cuenten como iguales.
    """
    tabla = pd.DataFrame(productos)
    tabla = tabla[tabla["codigo_gtin14"].notna()]
    repetidos = tabla[tabla.duplicated("codigo_gtin14", keep=False)]

    incidencias = []
    for p in repetidos.to_dict("records"):
        veces = (repetidos["codigo_gtin14"] == p["codigo_gtin14"]).sum()
        incidencias.append(crear_incidencia(p, "codigo_barras", p["codigo_barras"],
                                            "codigo_repetido", ANOMALIA,
                                            f"El mismo GTIN aparece {veces} veces en esta fuente; "
                                            "revisar si es el mismo producto o un error"))
    return incidencias


REGLAS_POR_PRODUCTO = [
    regla_codigo,
    regla_textos,
    regla_valores_numericos,
    regla_unidades,
    regla_maximos,
    regla_energia,
    regla_informacion_nutricional,
]


# --- Proceso principal -----------------------------------------------------

def analizar_fuente(fuente, ruta):
    """Lee el CSV de una fuente, normaliza sus productos y aplica las reglas."""
    print(f"\n== {fuente}: {ruta.relative_to(RAIZ)}")
    # dtype=str: leemos todo como texto para no perder ceros a la izquierda del código
    df = pd.read_csv(ruta, dtype=str)
    print(f"Productos leídos: {len(df)}")

    productos = [normalizar_producto(fila, fuente) for fila in df.to_dict("records")]

    incidencias = []
    for producto in productos:
        for regla in REGLAS_POR_PRODUCTO:
            incidencias.extend(regla(producto))
    incidencias.extend(regla_codigos_repetidos(productos))

    print(f"Incidencias detectadas: {len(incidencias)}")
    return productos, incidencias


def anadir_estado(productos, incidencias):
    """Añade a cada producto cuántas incidencias tiene de cada tipo y un estado resumen."""
    tabla_inc = pd.DataFrame(incidencias, columns=COLUMNAS_INCIDENCIA)
    for p in productos:
        if len(tabla_inc) > 0:
            propias = tabla_inc[(tabla_inc["fuente"] == p["fuente"]) &
                                (tabla_inc["id_fuente"] == p["id_fuente"])]
            tipos = propias["tipo"].value_counts()
        else:
            tipos = pd.Series(dtype=int)

        p["n_errores"] = int(tipos.get(ERROR, 0))
        p["n_anomalias"] = int(tipos.get(ANOMALIA, 0))
        p["n_datos_faltantes"] = int(tipos.get(FALTANTE, 0))

        if p["n_errores"] > 0:
            p["estado_calidad"] = "con_errores"
        elif p["n_anomalias"] > 0:
            p["estado_calidad"] = "requiere_revision"
        elif p["n_datos_faltantes"] > 0:
            p["estado_calidad"] = "datos_incompletos"
        else:
            p["estado_calidad"] = "sin_incidencias"


def crear_resumen(productos, incidencias):
    """Cuenta incidencias y productos afectados por fuente, tipo y regla."""
    tabla_prod = pd.DataFrame(productos)
    tabla_inc = pd.DataFrame(incidencias, columns=COLUMNAS_INCIDENCIA)
    total_por_fuente = tabla_prod.groupby("fuente").size()

    resumen = (
        tabla_inc.groupby(["fuente", "tipo", "regla"])
        .agg(n_incidencias=("id_fuente", "size"),
             productos_afectados=("id_fuente", "nunique"))
        .reset_index()
    )
    resumen["total_productos_fuente"] = resumen["fuente"].map(total_por_fuente)
    resumen["porcentaje_productos"] = (
        100 * resumen["productos_afectados"] / resumen["total_productos_fuente"]
    ).round(2)
    return resumen.sort_values(["fuente", "tipo", "n_incidencias"], ascending=[True, True, False])


def main():
    todos_productos = []
    todas_incidencias = []

    for fuente, ruta in ARCHIVOS_ENTRADA.items():
        if not ruta.exists():
            print(f"\nAVISO: no existe {ruta.relative_to(RAIZ)}. Ejecuta antes el script de extracción.")
            continue
        productos, incidencias = analizar_fuente(fuente, ruta)
        todos_productos.extend(productos)
        todas_incidencias.extend(incidencias)

    if len(todos_productos) == 0:
        print("No hay datos que analizar.")
        return

    anadir_estado(todos_productos, todas_incidencias)

    productos_df = pd.DataFrame(todos_productos)
    # Las columnas *_texto_original solo sirven para las reglas; no se guardan
    productos_df = productos_df.drop(columns=[c for c in productos_df.columns
                                              if c.endswith("_texto_original")])
    incidencias_df = pd.DataFrame(todas_incidencias, columns=COLUMNAS_INCIDENCIA)
    resumen_df = crear_resumen(todos_productos, todas_incidencias)

    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    productos_df.to_csv(CARPETA_SALIDA / "productos_normalizados.csv", index=False, encoding="utf-8")
    incidencias_df.to_csv(CARPETA_SALIDA / "incidencias_calidad.csv", index=False, encoding="utf-8")
    resumen_df.to_csv(CARPETA_SALIDA / "resumen_calidad.csv", index=False, encoding="utf-8")

    print("\n== Estado de los productos por fuente")
    print(productos_df.groupby(["fuente", "estado_calidad"]).size().to_string())
    print("\n== Incidencias por fuente y tipo")
    print(incidencias_df.groupby(["fuente", "tipo"]).size().to_string())
    print("\nArchivos guardados en data/processed/:")
    print("  productos_normalizados.csv, incidencias_calidad.csv, resumen_calidad.csv")


if __name__ == "__main__":
    main()
