"""
Resumen reproducible de cifras del estudio preliminar.

No modifica CSV ni reglas. Solo lee archivos existentes e imprime conteos.

Ejecutar:
    python src/resumen_estudio.py
"""

from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent


def main():
    inc = pd.read_csv(RAIZ / "data/processed/incidencias_calidad.csv", dtype=str)
    cons = pd.read_csv(
        RAIZ / "data/processed/estudio_fuentes/resultados_consultas_gtin.csv",
        dtype=str,
    )
    comp = pd.read_csv(
        RAIZ / "data/processed/estudio_fuentes/comparacion_productos_coincidentes.csv",
        dtype=str,
    )
    cov = pd.read_csv(RAIZ / "data/processed/estudio_fuentes/cobertura_datos.csv")
    usda = pd.read_csv(RAIZ / "data/raw/usda_1000.csv", dtype=str)
    off = pd.read_csv(RAIZ / "data/raw/openfoodfacts_1000.csv", dtype=str)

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
    print("Cobertura:")
    print(cov.to_string(index=False))
    print("Reglas kj:")
    print(
        inc[inc["regla"].str.startswith("kj_kcal", na=False)]["regla"]
        .value_counts()
        .to_string()
    )


if __name__ == "__main__":
    main()
