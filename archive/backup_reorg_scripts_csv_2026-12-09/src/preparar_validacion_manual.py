"""
Prepara una muestra fija de 40 incidencias para revisión manual.

No modifica incidencias_calidad.csv ni las reglas.
No inventa valoraciones humanas: todas quedan en 'pendiente'.

Ejecutar:
    python src/preparar_validacion_manual.py

Salida:
    data/processed/validacion_manual.csv
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
RUTA_INC = RAIZ / "data" / "processed" / "incidencias_calidad.csv"
RUTA_PROD = RAIZ / "data" / "processed" / "productos_normalizados.csv"
RUTA_SALIDA = RAIZ / "data" / "processed" / "validacion_manual.csv"

# Cupos fijos para que la muestra sea reproducible (misma ordenación → mismas filas)
CUPOS = [
    # Casos energéticos kcal/kJ (en esta muestra solo aparecen en Open Food Facts)
    ("OpenFoodFacts", "kj_kcal_conversion_imposible", 6),
    ("OpenFoodFacts", "kj_kcal_inconsistencia_grave", 8),
    ("OpenFoodFacts", "kj_kcal_diferencia_moderada", 8),
    # Otras reglas OFF
    ("OpenFoodFacts", "ingredientes_vacios", 2),
    ("OpenFoodFacts", "nombre_vacio", 1),
    ("OpenFoodFacts", "informacion_nutricional_incompleta", 1),
    # USDA (equilibrio de fuente; no hay alertas kj_kcal en USDA Branded aquí)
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


def url_sugerida(fuente, id_fuente, codigo_barras):
    """Enlace de partida para contrastar con la ficha original (no es una revisión)."""
    if fuente == "USDA" and id_fuente not in (None, ""):
        return f"https://fdc.nal.usda.gov/fdc-app.html#/food-details/{id_fuente}/nutrients"
    if fuente == "OpenFoodFacts" and codigo_barras not in (None, ""):
        codigo = str(codigo_barras).strip()
        return f"https://world.openfoodfacts.org/product/{codigo}"
    return ""


def tomar_cupo(incidencias, fuente, regla, cantidad):
    """Toma las primeras filas de un grupo, ordenadas de forma estable."""
    grupo = incidencias[
        (incidencias["fuente"] == fuente) & (incidencias["regla"] == regla)
    ].copy()
    grupo = grupo.sort_values(
        by=["id_fuente", "codigo_barras", "campo", "motivo"],
        kind="mergesort",
    )
    return grupo.head(cantidad)


def main():
    incidencias = pd.read_csv(RUTA_INC, dtype=str)
    productos = pd.read_csv(RUTA_PROD, dtype=str)

    # Nutrientes útiles para revisar casos energéticos
    cols_prod = [
        "fuente", "id_fuente",
        "energia_kcal", "energia_kj",
        "grasas", "proteinas", "azucares",
        "base_nutrientes",
    ]
    productos_min = productos[cols_prod].copy()

    trozos = []
    for fuente, regla, cantidad in CUPOS:
        elegidas = tomar_cupo(incidencias, fuente, regla, cantidad)
        if len(elegidas) < cantidad:
            print(
                f"AVISO: {fuente} / {regla}: pedidas {cantidad}, "
                f"disponibles {len(elegidas)}"
            )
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
    RUTA_SALIDA.parent.mkdir(parents=True, exist_ok=True)
    salida.to_csv(RUTA_SALIDA, index=False, encoding="utf-8")

    print(f"Guardado: {RUTA_SALIDA.relative_to(RAIZ)}")
    print(f"Filas: {len(salida)}")
    print("Por fuente:")
    print(salida["fuente"].value_counts().to_string())
    print("Por regla:")
    print(salida["regla"].value_counts().to_string())
    print("Valoraciones:")
    print(salida["valoracion_humana"].value_counts().to_string())


if __name__ == "__main__":
    main()
