"""
Análisis de calidad de fichas de producto (USDA y Open Food Facts).

Lee data/raw/, analiza cada fuente POR SEPARADO y genera:
- data/processed/productos_normalizados.csv
- data/processed/incidencias_calidad.csv
- data/processed/resumen_calidad.csv

Tipos de incidencia:
- error_verificable : incumple una regla objetiva
- dato_faltante     : falta un dato en la ficha
- anomalia_revision : sospechoso; una persona debería revisarlo

Este script NO corrige ni inventa valores nutricionales.
Solo homogeneiza la escritura de unidades (por ejemplo "G" -> "g").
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

ERROR = "error_verificable"
FALTANTE = "dato_faltante"
ANOMALIA = "anomalia_revision"

# Unidad que esperamos en cada campo nutricional
UNIDAD_ESPERADA = {
    "grasas": "g",
    "proteinas": "g",
    "azucares": "g",
    "energia_kcal": "kcal",
    "energia_kj": "kj",
}

MACRONUTRIENTES = ["grasas", "proteinas", "azucares"]

# Formas de escribir cada unidad -> forma normalizada
UNIDADES_CONOCIDAS = {
    "g": "g",
    "gm": "g",
    "grm": "g",
    "mg": "mg",
    "ug": "µg",
    "µg": "µg",
    "mcg": "µg",
    "kcal": "kcal",
    "kj": "kj",
    "ml": "ml",
    "mlt": "ml",
    "iu": "iu",
}

# Longitudes válidas de un código GTIN
LONGITUDES_GTIN = [8, 12, 13, 14]

# Energía mínima vs macronutrientes (factores de Atwater)
TOLERANCIA_ENERGIA = 0.7
MARGEN_ENERGIA_KCAL = 20

# 1 kcal = 4,184 kJ. Diferencias pequeñas pueden ser redondeo de etiqueta.
FACTOR_KJ_POR_KCAL = 4.184
# Banda de ratio aceptable (~ ±7 % alrededor de 4,184), igual que la versión anterior.
RATIO_KJ_KCAL_MIN = 3.9
RATIO_KJ_KCAL_MAX = 4.5
# Dentro de los casos fuera de banda, separamos gravedad por % de diferencia.
DIFF_GRAVE_PCT = 15

COLUMNAS_INCIDENCIA = [
    "fuente",
    "id_fuente",
    "codigo_barras",
    "nombre",
    "campo",
    "valor_observado",
    "regla",
    "tipo",
    "motivo",
]


# --- Funciones de ayuda ----------------------------------------------------

def esta_vacio(valor):
    """True si el valor está vacío (NaN, None o texto en blanco)."""
    if valor is None:
        return True
    if pd.isna(valor):
        return True
    texto = str(valor).strip()
    return texto == ""


def a_numero(valor):
    """Convierte texto a número. Devuelve None si está vacío o no es numérico.

    Importante: un valor vacío NO se convierte en 0.
    """
    if esta_vacio(valor):
        return None
    try:
        return float(valor)
    except ValueError:
        return None


def normalizar_unidad(valor):
    """Escribe la unidad de forma homogénea. Si no se conoce, la deja en minúsculas."""
    if esta_vacio(valor):
        return None
    texto = str(valor).strip().lower()
    if texto in UNIDADES_CONOCIDAS:
        return UNIDADES_CONOCIDAS[texto]
    return texto


def calcular_base(fila, fuente):
    """Devuelve '100 g', '100 ml' o None si no se puede saber."""
    if fuente == "OpenFoodFacts":
        base = str(fila.get("base_declarada")).strip().lower()
        if base == "100ml":
            return "100 ml"
        return "100 g"

    # USDA Branded: la unidad de la ración indica la base de los nutrientes
    unidad = normalizar_unidad(fila.get("racion_unidad"))
    if unidad == "g":
        return "100 g"
    if unidad == "ml":
        return "100 ml"
    return None


def digito_control_correcto(codigo):
    """Comprueba el dígito de control GS1 de un GTIN."""
    digitos = [int(caracter) for caracter in codigo]
    cuerpo = digitos[:-1]
    control = digitos[-1]

    # Desde la derecha: se multiplica alternando por 3 y por 1
    suma = 0
    for posicion, digito in enumerate(reversed(cuerpo)):
        if posicion % 2 == 0:
            suma = suma + digito * 3
        else:
            suma = suma + digito

    esperado = (10 - (suma % 10)) % 10
    return esperado == control


def codigo_gtin14(codigo):
    """Devuelve el código con 14 dígitos (ceros a la izquierda) si el formato es válido.

    No modifica el código original guardado en codigo_barras.
    """
    if esta_vacio(codigo):
        return None

    texto = str(codigo).strip()
    if texto.isdigit() and len(texto) in LONGITUDES_GTIN:
        return texto.zfill(14)
    return None


def crear_incidencia(fila, campo, valor, regla, tipo, motivo):
    """Crea un diccionario con una incidencia."""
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


# --- Normalización ---------------------------------------------------------

def normalizar_producto(fila, fuente):
    """Crea una fila con columnas comunes. Los valores se copian tal cual."""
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

def regla_codigo(p):
    """Código vacío, formato inválido o dígito de control incorrecto."""
    codigo = p["codigo_barras"]

    if esta_vacio(codigo):
        return [crear_incidencia(
            p, "codigo_barras", codigo, "codigo_vacio", FALTANTE,
            "El producto no tiene código de barras"
        )]

    texto = str(codigo).strip()

    if not texto.isdigit():
        return [crear_incidencia(
            p, "codigo_barras", codigo, "codigo_no_numerico", ERROR,
            "Un GTIN solo puede contener dígitos"
        )]

    if len(texto) not in LONGITUDES_GTIN:
        return [crear_incidencia(
            p, "codigo_barras", codigo, "codigo_longitud_invalida", ERROR,
            f"Tiene {len(texto)} dígitos; un GTIN tiene 8, 12, 13 o 14"
        )]

    if not digito_control_correcto(texto):
        return [crear_incidencia(
            p, "codigo_barras", codigo, "codigo_digito_control", ERROR,
            "El dígito de control GS1 no coincide"
        )]

    return []


def regla_textos(p):
    """Productos sin nombre o sin ingredientes."""
    incidencias = []

    if esta_vacio(p["nombre"]):
        incidencias.append(crear_incidencia(
            p, "nombre", p["nombre"], "nombre_vacio", FALTANTE,
            "El producto no tiene nombre"
        ))

    if esta_vacio(p["ingredientes"]):
        incidencias.append(crear_incidencia(
            p, "ingredientes", p["ingredientes"], "ingredientes_vacios", FALTANTE,
            "El producto no tiene lista de ingredientes"
        ))

    return incidencias


def regla_valores_numericos(p):
    """Valores que no son números o que son negativos."""
    incidencias = []

    for campo in UNIDAD_ESPERADA:
        original = p[campo + "_texto_original"]
        valor = p[campo]

        if not esta_vacio(original) and valor is None:
            incidencias.append(crear_incidencia(
                p, campo, original, "valor_no_numerico", ERROR,
                "El valor no se puede interpretar como número"
            ))
        elif valor is not None and valor < 0:
            incidencias.append(crear_incidencia(
                p, campo, valor, "valor_negativo", ERROR,
                "Un nutriente no puede ser negativo"
            ))

    return incidencias


def regla_unidades(p):
    """Unidades no informadas, desconocidas o incompatibles con el campo."""
    incidencias = []

    for campo, esperada in UNIDAD_ESPERADA.items():
        if p[campo] is None:
            continue

        unidad = p[campo + "_unidad"]

        if unidad is None:
            incidencias.append(crear_incidencia(
                p, campo + "_unidad", unidad, "unidad_no_informada", ANOMALIA,
                "Hay valor pero no se indica la unidad"
            ))
        elif unidad not in UNIDADES_CONOCIDAS.values():
            incidencias.append(crear_incidencia(
                p, campo + "_unidad", unidad, "unidad_desconocida", ANOMALIA,
                "Unidad no reconocida; no se compara ni convierte"
            ))
        elif unidad != esperada:
            incidencias.append(crear_incidencia(
                p, campo + "_unidad", unidad, "unidad_incompatible", ANOMALIA,
                f"Se esperaba '{esperada}'; no se convierte automáticamente"
            ))

    if p["base_nutrientes"] is None:
        incidencias.append(crear_incidencia(
            p, "racion_unidad", p["racion_unidad_original"],
            "base_referencia_desconocida", ANOMALIA,
            "No se puede saber si los nutrientes son por 100 g o por 100 ml"
        ))

    return incidencias


def valor_comparable(p, campo):
    """Devuelve el valor solo si unidad y base son válidas para comparar."""
    if p[campo] is None:
        return None
    if p[campo] < 0:
        return None
    if p[campo + "_unidad"] != UNIDAD_ESPERADA[campo]:
        return None
    if p["base_nutrientes"] is None:
        return None
    return p[campo]


def tipo_segun_base(p):
    """Por 100 g, superar 100 g es imposible. Por 100 ml puede ser denso."""
    if p["base_nutrientes"] == "100 g":
        return ERROR
    return ANOMALIA


def regla_maximos(p):
    """Grasas, proteínas o azúcares > 100 g, o su suma > 100 g."""
    incidencias = []
    suma = 0
    todos_presentes = True

    for campo in MACRONUTRIENTES:
        valor = valor_comparable(p, campo)
        if valor is None:
            todos_presentes = False
            continue

        suma = suma + valor
        if valor > 100:
            incidencias.append(crear_incidencia(
                p, campo, valor, "macronutriente_mayor_100",
                tipo_segun_base(p),
                f"Más de 100 g por {p['base_nutrientes']}"
            ))

    # Azúcares forman parte de los carbohidratos: la suma no puede superar 100 g
    if todos_presentes and suma > 100:
        incidencias.append(crear_incidencia(
            p, "grasas+proteinas+azucares", round(suma, 2),
            "suma_macronutrientes_mayor_100", tipo_segun_base(p),
            f"La suma supera 100 g por {p['base_nutrientes']}"
        ))

    return incidencias


def regla_energia(p):
    """Inconsistencias entre energía y macronutrientes, y entre kcal y kJ."""
    incidencias = []

    kcal = valor_comparable(p, "energia_kcal")
    kj = valor_comparable(p, "energia_kj")

    # 1) Máximo físico: la grasa pura aporta 900 kcal por 100 g
    if kcal is not None and kcal > 900:
        incidencias.append(crear_incidencia(
            p, "energia_kcal", kcal, "energia_mayor_900_kcal",
            tipo_segun_base(p),
            "Ningún alimento supera 900 kcal por 100 g (grasa pura)"
        ))

    # 2) Energía mínima según Atwater: 9·grasa + 4·proteína + 4·azúcar
    #    (cota mínima: no usamos carbohidratos totales)
    grasas = valor_comparable(p, "grasas")
    proteinas = valor_comparable(p, "proteinas")
    azucares = valor_comparable(p, "azucares")

    if (
        kcal is not None
        and grasas is not None
        and proteinas is not None
        and azucares is not None
    ):
        minima = 9 * grasas + 4 * proteinas + 4 * azucares
        muy_baja = kcal < minima * TOLERANCIA_ENERGIA
        margen_grande = (minima - kcal) > MARGEN_ENERGIA_KCAL
        if muy_baja and margen_grande:
            incidencias.append(crear_incidencia(
                p, "energia_kcal", kcal, "energia_baja_vs_macros", ANOMALIA,
                f"Energía declarada {kcal:g} kcal; solo grasas, "
                f"proteínas y azúcares ya suman {minima:.0f} kcal"
            ))

    # 3) Coherencia entre kcal y kJ (1 kcal = 4,184 kJ)
    #    Primero: ¿está fuera de la banda aceptable?
    #    Después: ¿es imposible, grave o solo una diferencia moderada?
    if kcal is not None and kj is not None and kcal > 0:
        ratio = kj / kcal
        esperado = kcal * FACTOR_KJ_POR_KCAL
        diferencia_pct = abs(kj - esperado) / esperado * 100
        fuera_de_banda = ratio < RATIO_KJ_KCAL_MIN or ratio > RATIO_KJ_KCAL_MAX

        if fuera_de_banda:
            if ratio < 1 or ratio > 10 or kj == 0:
                incidencias.append(crear_incidencia(
                    p, "energia_kj", kj, "kj_kcal_conversion_imposible", ERROR,
                    f"kJ/kcal = {ratio:.2f}; una conversión correcta estaría cerca de 4,18"
                ))
            elif diferencia_pct > DIFF_GRAVE_PCT:
                incidencias.append(crear_incidencia(
                    p, "energia_kj", kj, "kj_kcal_inconsistencia_grave", ANOMALIA,
                    f"Diferencia del {diferencia_pct:.1f}% frente a {esperado:.0f} kJ esperados "
                    f"(ratio {ratio:.2f})"
                ))
            else:
                incidencias.append(crear_incidencia(
                    p, "energia_kj", kj, "kj_kcal_diferencia_moderada", ANOMALIA,
                    f"Diferencia del {diferencia_pct:.1f}% frente a {esperado:.0f} kJ esperados; "
                    "puede deberse a redondeo o a métodos de cálculo distintos"
                ))

    return incidencias


def regla_informacion_nutricional(p):
    """Productos sin información nutricional o con información incompleta."""
    faltan = []

    for campo in MACRONUTRIENTES:
        if p[campo] is None:
            faltan.append(campo)

    if p["energia_kcal"] is None and p["energia_kj"] is None:
        faltan.append("energia")

    if len(faltan) == 4:
        return [crear_incidencia(
            p, "nutrientes", None, "sin_informacion_nutricional", FALTANTE,
            "No hay grasas, proteínas, azúcares ni energía"
        )]

    if len(faltan) > 0:
        return [crear_incidencia(
            p, ", ".join(faltan), None, "informacion_nutricional_incompleta", FALTANTE,
            "Faltan: " + ", ".join(faltan)
        )]

    return []


def regla_codigos_repetidos(productos):
    """Códigos que aparecen más de una vez en la misma fuente (como GTIN-14)."""
    tabla = pd.DataFrame(productos)
    tabla = tabla[tabla["codigo_gtin14"].notna()]
    repetidos = tabla[tabla.duplicated("codigo_gtin14", keep=False)]

    incidencias = []
    for p in repetidos.to_dict("records"):
        veces = (repetidos["codigo_gtin14"] == p["codigo_gtin14"]).sum()
        incidencias.append(crear_incidencia(
            p, "codigo_barras", p["codigo_barras"], "codigo_repetido", ANOMALIA,
            f"El mismo GTIN aparece {veces} veces en esta fuente"
        ))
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
    """Lee el CSV de una fuente, normaliza y aplica las reglas."""
    print(f"\n== {fuente}: {ruta.relative_to(RAIZ)}")

    # dtype=str: todo como texto para no perder ceros del código de barras
    df = pd.read_csv(ruta, dtype=str)
    print(f"Productos leídos: {len(df)}")

    productos = []
    for fila in df.to_dict("records"):
        productos.append(normalizar_producto(fila, fuente))

    incidencias = []
    for producto in productos:
        for regla in REGLAS_POR_PRODUCTO:
            nuevas = regla(producto)
            for incidencia in nuevas:
                incidencias.append(incidencia)

    for incidencia in regla_codigos_repetidos(productos):
        incidencias.append(incidencia)

    print(f"Incidencias detectadas: {len(incidencias)}")
    return productos, incidencias


def anadir_estado(productos, incidencias):
    """Añade a cada producto el recuento de incidencias y un estado resumen."""
    # Contamos tipos una sola vez por producto (fuente + id_fuente)
    conteos = {}
    for incidencia in incidencias:
        clave = (incidencia["fuente"], incidencia["id_fuente"])
        if clave not in conteos:
            conteos[clave] = {ERROR: 0, ANOMALIA: 0, FALTANTE: 0}
        tipo = incidencia["tipo"]
        if tipo in conteos[clave]:
            conteos[clave][tipo] = conteos[clave][tipo] + 1

    for p in productos:
        clave = (p["fuente"], p["id_fuente"])
        tipos = conteos.get(clave, {ERROR: 0, ANOMALIA: 0, FALTANTE: 0})

        p["n_errores"] = tipos[ERROR]
        p["n_anomalias"] = tipos[ANOMALIA]
        p["n_datos_faltantes"] = tipos[FALTANTE]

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
        .agg(
            n_incidencias=("id_fuente", "size"),
            productos_afectados=("id_fuente", "nunique"),
        )
        .reset_index()
    )
    resumen["total_productos_fuente"] = resumen["fuente"].map(total_por_fuente)
    resumen["porcentaje_productos"] = (
        100 * resumen["productos_afectados"] / resumen["total_productos_fuente"]
    ).round(2)

    return resumen.sort_values(
        ["fuente", "tipo", "n_incidencias"],
        ascending=[True, True, False],
    )


def main():
    todos_productos = []
    todas_incidencias = []

    for fuente, ruta in ARCHIVOS_ENTRADA.items():
        if not ruta.exists():
            print(f"\nAVISO: no existe {ruta.relative_to(RAIZ)}. Ejecuta antes la extracción.")
            continue

        productos, incidencias = analizar_fuente(fuente, ruta)
        for producto in productos:
            todos_productos.append(producto)
        for incidencia in incidencias:
            todas_incidencias.append(incidencia)

    if len(todos_productos) == 0:
        print("No hay datos que analizar.")
        return

    anadir_estado(todos_productos, todas_incidencias)

    productos_df = pd.DataFrame(todos_productos)

    # Las columnas *_texto_original solo sirven para las reglas
    columnas_a_quitar = []
    for columna in productos_df.columns:
        if columna.endswith("_texto_original"):
            columnas_a_quitar.append(columna)
    productos_df = productos_df.drop(columns=columnas_a_quitar)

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
