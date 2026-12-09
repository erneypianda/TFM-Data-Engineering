"""Temporal: segunda reorganización scripts/CSV. Borrar al terminar."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
SRC = RAIZ / "src"
PROC = RAIZ / "data" / "processed"
EST = PROC / "estudio_fuentes"
ARCH = RAIZ / "archive" / "backup_reorg_scripts_csv_2026-12-09"
ARCH_SCRIPTS = RAIZ / "archive" / "src_activos_antes_reorg_2026-12-09"


def escribir_extraer_datos():
    usda = (SRC / "extraer_usda.py").read_text(encoding="utf-8")
    off = (SRC / "extraer_openfoodfacts.py").read_text(encoding="utf-8")

    def quitar_main(texto: str) -> str:
        marcador = '\nif __name__ == "__main__":'
        if marcador in texto:
            texto = texto.split(marcador)[0].rstrip() + "\n"
        # Renombrar main internos
        texto = texto.replace("\ndef main():", "\ndef _main_impl():", 1)
        return texto

    # Prefijos de namespace vía indentación no; mejor renombrar funciones main
    u = quitar_main(usda).replace("def _main_impl():", "def extraer_usda():", 1)
    o = quitar_main(off).replace("def _main_impl():", "def extraer_openfoodfacts():", 1)

    # Evitar choques de rutas/URLs al unir ambos módulos en un archivo
    u = u.replace("RUTA_SALIDA", "RUTA_SALIDA_USDA")
    u = u.replace("URL_BUSQUEDA", "URL_BUSQUEDA_USDA")
    o = o.replace("RUTA_SALIDA", "RUTA_SALIDA_OFF")
    o = o.replace("URL_BUSQUEDA", "URL_BUSQUEDA_OFF")
    # RAIZ se redefine: inocuo. OBJETIVO/MAXIMO se redefinen: OK para cada main.

    cabecera = '''"""
Extracción de muestras USDA y Open Food Facts.

Modos (independientes; no se mezclan las fuentes):
    python src/extraer_datos.py usda
    python src/extraer_datos.py off
    python src/extraer_datos.py ambos

No inventa datos. Requiere USDA_API_KEY en .env para el modo usda.
"""
'''
    # Quitar docstrings iniciales de cada bloque
    if u.startswith('"""'):
        u = u.split('"""', 2)[2].lstrip("\n")
    if o.startswith('"""'):
        o = o.split('"""', 2)[2].lstrip("\n")

    pie = '''

def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Uso: python src/extraer_datos.py [usda|off|ambos]")
        sys.exit(0 if argv else 1)
    modo = argv[0].lower()
    if modo == "usda":
        extraer_usda()
    elif modo in ("off", "openfoodfacts"):
        extraer_openfoodfacts()
    elif modo == "ambos":
        extraer_usda()
        extraer_openfoodfacts()
    else:
        print(f"Modo desconocido: {modo}")
        sys.exit(1)


if __name__ == "__main__":
    main()
'''
    # Asegurar import sys en USDA (ya lo tiene) y OFF
    if "import sys" not in o:
        o = "import sys\n" + o

    (SRC / "extraer_datos.py").write_text(cabecera + "\n# === USDA ===\n" + u + "\n# === Open Food Facts ===\n" + o + pie, encoding="utf-8")
    print("OK extraer_datos.py")


def escribir_validacion_manual():
    """Une preparar + enriquecer en un solo CSV canónico."""
    prep = (SRC / "preparar_validacion_manual.py").read_text(encoding="utf-8")
    gen = (SRC / "generar_tabla_revision_manual.py").read_text(encoding="utf-8")

    # Tomar helpers de gen (todo menos main y rutas viejas) y prep
    # Más simple: escribir archivo nuevo limpio reutilizando lógica clave
    contenido = r'''"""
Validación manual de 40 alertas (muestra + enriquecimiento).

Fuente de verdad única:
    data/processed/validacion_manual.csv

También actualiza el bloque de la tabla en:
    docs/02_reglas_y_validacion_calidad.md

Modos:
    python src/validacion_manual.py preparar   # regenera muestra (valoraciones pendiente)
    python src/validacion_manual.py enriquecer # añade fórmula/cálculo; conserva valoraciones
    python src/validacion_manual.py todo       # preparar + enriquecer

No inventa valoraciones humanas.
"""

from pathlib import Path
import sys

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RUTA_INC = RAIZ / "data" / "processed" / "incidencias_calidad.csv"
RUTA_PROD = RAIZ / "data" / "processed" / "productos_normalizados.csv"
RUTA_CSV = RAIZ / "data" / "processed" / "validacion_manual.csv"
RUTA_DOC02 = RAIZ / "docs" / "02_reglas_y_validacion_calidad.md"
MARCA_INI = "<!-- INICIO_TABLA_REVISION_40 -->"
MARCA_FIN = "<!-- FIN_TABLA_REVISION_40 -->"

FACTOR = 4.184
RATIO_MIN = 3.9
RATIO_MAX = 4.5

CUPOS = [
    ("OpenFoodFacts", "kj_kcal_conversion_imposible", 6),
    ("OpenFoodFacts", "kj_kcal_inconsistencia_grave", 8),
    ("OpenFoodFacts", "kj_kcal_diferencia_moderada", 8),
    ("OpenFoodFacts", "ingredientes_vacios", 2),
    ("OpenFoodFacts", "nombre_vacio", 1),
    ("OpenFoodFacts", "informacion_nutricional_incompleta", 1),
    ("USDA", "codigo_longitud_invalida", 3),
    ("USDA", "codigo_digito_control", 2),
    ("USDA", "base_referencia_desconocida", 2),
    ("USDA", "informacion_nutricional_incompleta", 2),
    ("USDA", "ingredientes_vacios", 1),
    ("USDA", "macronutriente_mayor_100", 1),
    ("USDA", "energia_baja_vs_macros", 1),
    ("USDA", "energia_mayor_900_kcal", 1),
    ("USDA", "suma_macronutrientes_mayor_100", 1),
]

ORDEN_REGLA = [
    "kj_kcal_conversion_imposible",
    "energia_mayor_900_kcal",
    "macronutriente_mayor_100",
    "suma_macronutrientes_mayor_100",
    "codigo_digito_control",
    "codigo_longitud_invalida",
    "kj_kcal_inconsistencia_grave",
    "kj_kcal_diferencia_moderada",
    "energia_baja_vs_macros",
    "base_referencia_desconocida",
    "informacion_nutricional_incompleta",
    "ingredientes_vacios",
    "nombre_vacio",
]


def url_sugerida(fuente, id_fuente, codigo_barras):
    if fuente == "USDA" and id_fuente not in (None, ""):
        return f"https://fdc.nal.usda.gov/fdc-app.html#/food-details/{id_fuente}/nutrients"
    if fuente == "OpenFoodFacts" and codigo_barras not in (None, ""):
        return f"https://world.openfoodfacts.org/product/{str(codigo_barras).strip()}"
    return ""


def tomar_cupo(incidencias, fuente, regla, cantidad):
    grupo = incidencias[
        (incidencias["fuente"] == fuente) & (incidencias["regla"] == regla)
    ].copy()
    grupo = grupo.sort_values(
        by=["id_fuente", "codigo_barras", "campo", "motivo"],
        kind="mergesort",
    )
    return grupo.head(cantidad)


def a_num(valor):
    if valor is None:
        return None
    texto = str(valor).strip()
    if texto == "" or texto.lower() == "nan":
        return None
    try:
        return float(texto)
    except ValueError:
        return None


def fmt(valor, digitos=4):
    if valor is None:
        return "NO DISPONIBLE"
    if isinstance(valor, float):
        return f"{valor:.{digitos}g}"
    texto = str(valor).strip()
    return texto if texto != "" else "NO DISPONIBLE"


def gravedad(regla, tipo):
    if regla == "kj_kcal_conversion_imposible":
        return "1_imposible"
    if regla in (
        "energia_mayor_900_kcal",
        "macronutriente_mayor_100",
        "suma_macronutrientes_mayor_100",
        "codigo_digito_control",
        "codigo_longitud_invalida",
    ):
        return "2_error_verificable"
    if regla == "kj_kcal_inconsistencia_grave":
        return "3_grave"
    if regla == "kj_kcal_diferencia_moderada":
        return "4_moderada"
    if tipo == "anomalia_revision":
        return "5_anomalia"
    if tipo == "dato_faltante":
        return "6_dato_faltante"
    return "7_otro"


def formula_y_calculo(fila):
    regla = fila["regla"]
    kcal = a_num(fila.get("energia_kcal"))
    kj = a_num(fila.get("energia_kj"))
    grasas = a_num(fila.get("grasas"))
    proteinas = a_num(fila.get("proteinas"))
    azucares = a_num(fila.get("azucares"))
    base = fmt(fila.get("base_nutrientes"))
    valor = fila.get("valor_observado")

    if str(regla).startswith("kj_kcal_"):
        if kcal is None or kj is None or kcal == 0:
            return (
                "ratio=kJ/kcal; esperado=kcal×4,184; diff%=|kJ-esperado|/esperado×100",
                "NO DISPONIBLE: faltan kcal y/o kJ (o kcal=0) para recalcular",
            )
        ratio = kj / kcal
        esperado = kcal * FACTOR
        diff = abs(kj - esperado) / esperado * 100
        fuera = ratio < RATIO_MIN or ratio > RATIO_MAX
        calculo = (
            f"kcal={kcal:g}; kJ={kj:g}; ratio={ratio:.4f}; "
            f"esperado={esperado:.2f} kJ; diff%={diff:.2f}%; "
            f"fuera_banda_3.9_4.5={fuera}"
        )
        if regla == "kj_kcal_conversion_imposible":
            formula = "Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible"
        elif regla == "kj_kcal_inconsistencia_grave":
            formula = "Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave"
        else:
            formula = "Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada"
        return formula, calculo

    if regla == "energia_mayor_900_kcal":
        return (
            "Si energia_kcal > 900 (error si base 100 g; anomalía si 100 ml)",
            f"energia_kcal={fmt(kcal)}; base={base}; umbral=900",
        )
    if regla == "energia_baja_vs_macros":
        if None in (kcal, grasas, proteinas, azucares):
            return (
                "E_min=9G+4P+4A; alerta si kcal<0,7·E_min y (E_min-kcal)>20",
                "NO DISPONIBLE: faltan kcal y/o macros para recalcular",
            )
        e_min = 9 * grasas + 4 * proteinas + 4 * azucares
        return (
            "E_min=9·grasas+4·proteinas+4·azucares; "
            "alerta si kcal < 0,7·E_min y (E_min-kcal) > 20",
            (
                f"G={grasas:g}; P={proteinas:g}; A={azucares:g}; "
                f"E_min={e_min:.2f}; 0,7·E_min={0.7 * e_min:.2f}; "
                f"kcal={kcal:g}; hueco={e_min - kcal:.2f}"
            ),
        )
    if regla == "macronutriente_mayor_100":
        return (
            "Si un macro comparable > 100 g por base declarada",
            f"campo={fila.get('campo')}; valor={fmt(valor)}; base={base}",
        )
    if regla == "suma_macronutrientes_mayor_100":
        if None in (grasas, proteinas, azucares):
            return (
                "Si grasas+proteinas+azucares > 100 (con unidad/base válidas)",
                "NO DISPONIBLE: faltan macros para recalcular la suma",
            )
        suma = grasas + proteinas + azucares
        return (
            "Si grasas+proteinas+azucares > 100",
            f"suma={suma:.2f}; base={base}; valor_observado={fmt(valor)}",
        )
    if regla == "codigo_digito_control":
        return (
            "Algoritmo GS1 del dígito de control sobre el código",
            f"codigo_barras={fmt(fila.get('codigo_barras'))}",
        )
    if regla == "codigo_longitud_invalida":
        codigo = fmt(fila.get("codigo_barras"))
        longitud = len(codigo) if codigo != "NO DISPONIBLE" else "NO DISPONIBLE"
        return (
            "Longitud del código debe ser 8, 12, 13 o 14",
            f"codigo={codigo}; longitud={longitud}",
        )
    if regla == "base_referencia_desconocida":
        return (
            "No se pudo inferir si los nutrientes son por 100 g o 100 ml",
            f"base_nutrientes={base}; valor_observado={fmt(valor)}",
        )
    if regla in (
        "informacion_nutricional_incompleta",
        "ingredientes_vacios",
        "nombre_vacio",
        "sin_informacion_nutricional",
    ):
        return (
            "Comprobación de presencia/ausencia del campo requerido",
            (
                f"campo={fmt(fila.get('campo'))}; valor_observado={fmt(valor)}; "
                f"G={fmt(grasas)}; P={fmt(proteinas)}; A={fmt(azucares)}; "
                f"kcal={fmt(kcal)}; kJ={fmt(kj)}"
            ),
        )
    return ("Ver regla en src/analizar_calidad.py", f"valor_observado={fmt(valor)}")


def valores_originales(fila):
    return "; ".join([
        f"campo={fmt(fila.get('campo'))}",
        f"valor_observado={fmt(fila.get('valor_observado'))}",
        f"energia_kcal={fmt(fila.get('energia_kcal'))}",
        f"energia_kj={fmt(fila.get('energia_kj'))}",
        f"grasas={fmt(fila.get('grasas'))}",
        f"proteinas={fmt(fila.get('proteinas'))}",
        f"azucares={fmt(fila.get('azucares'))}",
        f"base={fmt(fila.get('base_nutrientes'))}",
    ])


def preparar():
    incidencias = pd.read_csv(RUTA_INC, dtype=str)
    productos = pd.read_csv(RUTA_PROD, dtype=str)
    cols_prod = [
        "fuente", "id_fuente", "energia_kcal", "energia_kj",
        "grasas", "proteinas", "azucares", "base_nutrientes",
    ]
    productos_min = productos[cols_prod].copy()
    trozos = []
    for fuente, regla, cantidad in CUPOS:
        elegidas = tomar_cupo(incidencias, fuente, regla, cantidad)
        if len(elegidas) < cantidad:
            print(f"AVISO: {fuente}/{regla}: pedidas {cantidad}, hay {len(elegidas)}")
        trozos.append(elegidas)
    muestra = pd.concat(trozos, ignore_index=True)
    muestra = muestra.merge(productos_min, on=["fuente", "id_fuente"], how="left")
    filas = []
    for i, fila in enumerate(muestra.to_dict("records"), start=1):
        filas.append({
            "id_muestra": i,
            "fuente": fila["fuente"],
            "id_fuente": fila["id_fuente"],
            "codigo_barras": fila["codigo_barras"],
            "nombre": fila["nombre"],
            "campo": fila["campo"],
            "valor_observado": fila["valor_observado"],
            "regla": fila["regla"],
            "tipo": fila["tipo"],
            "motivo": fila["motivo"],
            "energia_kcal": fila.get("energia_kcal"),
            "energia_kj": fila.get("energia_kj"),
            "grasas": fila.get("grasas"),
            "proteinas": fila.get("proteinas"),
            "azucares": fila.get("azucares"),
            "base_nutrientes": fila.get("base_nutrientes"),
            "url_sugerida": url_sugerida(
                fila["fuente"], fila["id_fuente"], fila["codigo_barras"]
            ),
            "url_o_referencia": "",
            "valoracion_humana": "pendiente",
            "observaciones": "",
            "fecha_revision": "",
        })
    salida = pd.DataFrame(filas)
    RUTA_CSV.parent.mkdir(parents=True, exist_ok=True)
    salida.to_csv(RUTA_CSV, index=False, encoding="utf-8")
    print(f"Guardado muestra: {RUTA_CSV.relative_to(RAIZ)} ({len(salida)} filas)")
    return salida


def enriquecer():
    if not RUTA_CSV.exists():
        raise FileNotFoundError(f"Falta {RUTA_CSV}; ejecuta primero: preparar")
    df = pd.read_csv(RUTA_CSV, dtype=str).fillna("")
    filas = []
    for _, fila in df.iterrows():
        formula, calculo = formula_y_calculo(fila)
        url = str(fila.get("url_sugerida", "")).strip()
        if url == "":
            url = "NO DISPONIBLE"
        # Conservar valoración/observaciones/fecha ya rellenadas
        valoracion = str(fila.get("valoracion_humana", "pendiente")).strip() or "pendiente"
        obs = str(fila.get("observaciones", ""))
        fecha = str(fila.get("fecha_revision", ""))
        filas.append({
            "id_muestra": fila.get("id_muestra"),
            "gravedad_orden": gravedad(fila.get("regla"), fila.get("tipo")),
            "fuente": fila.get("fuente"),
            "id_fuente": fila.get("id_fuente"),
            "codigo_barras": fmt(fila.get("codigo_barras")),
            "nombre": fmt(fila.get("nombre")),
            "campo": fila.get("campo"),
            "valor_observado": fila.get("valor_observado"),
            "regla": fila.get("regla"),
            "tipo": fila.get("tipo"),
            "motivo": fmt(fila.get("motivo")),
            "energia_kcal": fila.get("energia_kcal"),
            "energia_kj": fila.get("energia_kj"),
            "grasas": fila.get("grasas"),
            "proteinas": fila.get("proteinas"),
            "azucares": fila.get("azucares"),
            "base_nutrientes": fila.get("base_nutrientes"),
            "url_sugerida": url,
            "url_ficha_original": url,
            "url_o_referencia": fila.get("url_o_referencia", ""),
            "valores_originales_alerta": valores_originales(fila),
            "formula_pipeline": formula,
            "calculo_realizado": calculo,
            "valoracion_humana": valoracion,
            "observaciones": obs,
            "fecha_revision": fecha,
        })
    out = pd.DataFrame(filas)
    out["regla_orden"] = out["regla"].apply(
        lambda r: ORDEN_REGLA.index(r) if r in ORDEN_REGLA else 99
    )
    out = out.sort_values(
        ["gravedad_orden", "regla_orden", "fuente", "id_muestra"]
    ).drop(columns=["regla_orden"])
    out.to_csv(RUTA_CSV, index=False, encoding="utf-8")
    actualizar_doc(out)
    print(f"CSV unificado: {RUTA_CSV.relative_to(RAIZ)} ({len(out)} filas)")
    print(out.groupby(["gravedad_orden", "regla"]).size().to_string())
    return out


def actualizar_doc(out: pd.DataFrame):
    if not RUTA_DOC02.exists():
        print(f"AVISO: no existe {RUTA_DOC02.name}; se omite bloque Markdown")
        return
    lineas = [
        "",
        "Fuente de verdad: `data/processed/validacion_manual.csv`.",
        "",
        "**Importante:** las valoraciones humanas no se inventan en este script.",
        "",
    ]
    grupo_actual = None
    for _, fila in out.iterrows():
        if fila["gravedad_orden"] != grupo_actual:
            grupo_actual = fila["gravedad_orden"]
            lineas.append(
                f"### {fila['gravedad_orden']} — `{fila['regla']}` ({fila['tipo']})"
            )
            lineas.append("")
        lineas.extend([
            f"#### Caso {fila['id_muestra']}: {fila['nombre']}",
            "",
            f"- **Fuente:** {fila['fuente']}",
            f"- **id_fuente:** `{fila['id_fuente']}`",
            f"- **Código de barras:** `{fila['codigo_barras']}`",
            f"- **URL ficha original:** {fila['url_ficha_original']}",
            f"- **Regla:** `{fila['regla']}`",
            f"- **Valores originales:** {fila['valores_originales_alerta']}",
            f"- **Fórmula del pipeline:** {fila['formula_pipeline']}",
            f"- **Cálculo realizado:** {fila['calculo_realizado']}",
            f"- **Motivo de la alerta:** {fila['motivo']}",
            f"- **Valoración humana:** {fila['valoracion_humana']}",
            f"- **Observaciones:** {fila['observaciones'] or '*(rellenar al revisar)*'}",
            "",
        ])
    bloque = "\n".join(lineas)
    texto = RUTA_DOC02.read_text(encoding="utf-8")
    if MARCA_INI not in texto or MARCA_FIN not in texto:
        raise ValueError(f"Faltan marcadores en {RUTA_DOC02.name}")
    antes, resto = texto.split(MARCA_INI, 1)
    _, despues = resto.split(MARCA_FIN, 1)
    nuevo = antes + MARCA_INI + "\n" + bloque + "\n" + MARCA_FIN + despues
    RUTA_DOC02.write_text(nuevo, encoding="utf-8")
    print(f"Actualizado bloque tabla 40 en {RUTA_DOC02.relative_to(RAIZ)}")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Uso: python src/validacion_manual.py [preparar|enriquecer|todo]")
        sys.exit(0 if argv else 1)
    modo = argv[0].lower()
    if modo == "preparar":
        preparar()
    elif modo == "enriquecer":
        enriquecer()
    elif modo == "todo":
        preparar()
        enriquecer()
    else:
        print(f"Modo desconocido: {modo}")
        sys.exit(1)


if __name__ == "__main__":
    main()
'''
    (SRC / "validacion_manual.py").write_text(contenido, encoding="utf-8")
    print("OK validacion_manual.py")


def main():
    ARCH.mkdir(parents=True, exist_ok=True)
    ARCH_SCRIPTS.mkdir(parents=True, exist_ok=True)
    escribir_extraer_datos()
    escribir_validacion_manual()
    print("Parcial OK — continúa el agente con patches CLI")


if __name__ == "__main__":
    main()
