"""
Genera una tabla de revisión humana a partir de validacion_manual.csv.

No clasifica alertas como correctas ni falsos positivos.
No modifica reglas ni CSV originales de la pipeline.

Salidas:
  data/processed/tabla_revision_manual.csv
  bloque entre marcadores en docs/02_reglas_y_validacion_calidad.md

Ejecutar:
  python src/generar_tabla_revision_manual.py
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RUTA_IN = RAIZ / "data" / "processed" / "validacion_manual.csv"
RUTA_CSV = RAIZ / "data" / "processed" / "tabla_revision_manual.csv"
RUTA_DOC02 = RAIZ / "docs" / "02_reglas_y_validacion_calidad.md"
MARCA_INI = "<!-- INICIO_TABLA_REVISION_40 -->"
MARCA_FIN = "<!-- FIN_TABLA_REVISION_40 -->"

FACTOR = 4.184
RATIO_MIN = 3.9
RATIO_MAX = 4.5
DIFF_GRAVE = 15.0
TOL_ENERGIA = 0.7
MARGEN_KCAL = 20.0

# Orden de revisión: gravedad / tipo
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

    if regla.startswith("kj_kcal_"):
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
            formula = (
                "Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible"
            )
        elif regla == "kj_kcal_inconsistencia_grave":
            formula = (
                "Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave"
            )
        else:
            formula = (
                "Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada"
            )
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
                f"E_min={e_min:.2f}; 0,7·E_min={0.7*e_min:.2f}; "
                f"kcal={kcal:g}; hueco={e_min-kcal:.2f}"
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
                f"campo={fmt(fila.get('campo'))}; "
                f"valor_observado={fmt(valor)}; "
                f"G={fmt(grasas)}; P={fmt(proteinas)}; A={fmt(azucares)}; "
                f"kcal={fmt(kcal)}; kJ={fmt(kj)}"
            ),
        )

    return (
        "Ver regla en src/analizar_calidad.py",
        f"valor_observado={fmt(valor)}",
    )


def valores_originales(fila):
    partes = [
        f"campo={fmt(fila.get('campo'))}",
        f"valor_observado={fmt(fila.get('valor_observado'))}",
        f"energia_kcal={fmt(fila.get('energia_kcal'))}",
        f"energia_kj={fmt(fila.get('energia_kj'))}",
        f"grasas={fmt(fila.get('grasas'))}",
        f"proteinas={fmt(fila.get('proteinas'))}",
        f"azucares={fmt(fila.get('azucares'))}",
        f"base={fmt(fila.get('base_nutrientes'))}",
    ]
    return "; ".join(partes)


def main():
    df = pd.read_csv(RUTA_IN, dtype=str).fillna("")
    filas = []

    for _, fila in df.iterrows():
        formula, calculo = formula_y_calculo(fila)
        url = fila.get("url_sugerida", "").strip()
        if url == "":
            url = "NO DISPONIBLE"

        filas.append({
            "id_muestra": fila.get("id_muestra"),
            "gravedad_orden": gravedad(fila.get("regla"), fila.get("tipo")),
            "tipo": fila.get("tipo"),
            "regla": fila.get("regla"),
            "nombre_producto": fmt(fila.get("nombre")),
            "fuente": fila.get("fuente"),
            "id_fuente": fila.get("id_fuente"),
            "codigo_barras": fmt(fila.get("codigo_barras")),
            "url_ficha_original": url,
            "valores_originales_alerta": valores_originales(fila),
            "formula_pipeline": formula,
            "calculo_realizado": calculo,
            "motivo_alerta": fmt(fila.get("motivo")),
            "valoracion_humana": "pendiente",
            "observaciones": "",
        })

    out = pd.DataFrame(filas)
    out["regla_orden"] = out["regla"].apply(
        lambda r: ORDEN_REGLA.index(r) if r in ORDEN_REGLA else 99
    )
    out = out.sort_values(
        ["gravedad_orden", "regla_orden", "fuente", "id_muestra"]
    ).drop(columns=["regla_orden"])

    RUTA_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(RUTA_CSV, index=False, encoding="utf-8")

    # Bloque Markdown insertado en docs/02 (entre marcadores)
    lineas = [
        "",
        "Fuente: `data/processed/validacion_manual.csv`.",
        "CSV generado: `data/processed/tabla_revision_manual.csv`.",
        "",
        "**Importante:** todas las valoraciones humanas quedan en "
        "`pendiente`. Este bloque **no** marca correctas ni falsos positivos.",
        "",
        "Organización: primero errores/imposibles, luego graves, moderadas, "
        "otras anomalías y datos faltantes.",
        "",
    ]

    grupo_actual = None
    for _, fila in out.iterrows():
        grupo = f"{fila['gravedad_orden']} | {fila['tipo']} | {fila['regla']}"
        if grupo != grupo_actual:
            grupo_actual = grupo
            lineas.append(
                f"### {fila['gravedad_orden']} — `{fila['regla']}` ({fila['tipo']})"
            )
            lineas.append("")

        lineas.extend([
            f"#### Caso {fila['id_muestra']}: {fila['nombre_producto']}",
            "",
            f"- **Fuente:** {fila['fuente']}",
            f"- **id_fuente:** `{fila['id_fuente']}`",
            f"- **Código de barras:** `{fila['codigo_barras']}`",
            f"- **URL ficha original:** {fila['url_ficha_original']}",
            f"- **Regla:** `{fila['regla']}`",
            f"- **Valores originales:** {fila['valores_originales_alerta']}",
            f"- **Fórmula del pipeline:** {fila['formula_pipeline']}",
            f"- **Cálculo realizado:** {fila['calculo_realizado']}",
            f"- **Motivo de la alerta:** {fila['motivo_alerta']}",
            f"- **Valoración humana:** pendiente",
            f"- **Observaciones:** *(rellenar al revisar)*",
            "",
        ])

    bloque = "\n".join(lineas)
    if not RUTA_DOC02.exists():
        raise FileNotFoundError(f"No existe {RUTA_DOC02}")
    texto = RUTA_DOC02.read_text(encoding="utf-8")
    if MARCA_INI not in texto or MARCA_FIN not in texto:
        raise ValueError(
            f"Faltan marcadores {MARCA_INI} / {MARCA_FIN} en {RUTA_DOC02.name}"
        )
    antes, resto = texto.split(MARCA_INI, 1)
    _, despues = resto.split(MARCA_FIN, 1)
    nuevo = antes + MARCA_INI + "\n" + bloque + "\n" + MARCA_FIN + despues
    RUTA_DOC02.write_text(nuevo, encoding="utf-8")

    print(f"Guardado: {RUTA_CSV.relative_to(RAIZ)}")
    print(f"Actualizado bloque tabla 40 en: {RUTA_DOC02.relative_to(RAIZ)}")
    print(out.groupby(["gravedad_orden", "regla"]).size().to_string())


if __name__ == "__main__":
    main()
