
import pandas as pd
from pathlib import Path

# 1. Leer nuestros productos coincidentes
ruta = "data/processed/coincidencias_dirigidas.csv"

df = pd.read_csv(ruta, dtype={"codigo": str})

# Quitar registros antiguos sin código
df = df.dropna(subset=["codigo"])
df = df.drop_duplicates(subset=["codigo"]).copy()

print("PRODUCTOS ANALIZADOS:", len(df))

# 2. Campos que vamos a estudiar
campos = [
    "marca",
    "ingredientes",
    "grasas",
    "proteinas",
    "azucares",
    "energia"
]

# Guardaremos aquí las oportunidades de mejora
resultados = []

print("\n--- COMPLEMENTARIEDAD ---")

# 3. Revisar cada campo
for campo in campos:

    columna_usda = campo + "_usda"
    columna_off = campo + "_off"

    # Comprobar si falta información
    if campo in ["marca", "ingredientes"]:

        falta_usda = (
            df[columna_usda].isna() |
            (df[columna_usda].fillna("").str.strip() == "")
        )

        falta_off = (
            df[columna_off].isna() |
            (df[columna_off].fillna("").str.strip() == "")
        )

    else:
        # En nutrientes, el valor cero puede ser válido
        df[columna_usda] = pd.to_numeric(
            df[columna_usda], errors="coerce"
        )

        df[columna_off] = pd.to_numeric(
            df[columna_off], errors="coerce"
        )

        falta_usda = df[columna_usda].isna()
        falta_off = df[columna_off].isna()

    # USDA tiene el dato y OFF no
    completa_off = (~falta_usda) & falta_off

    # OFF tiene el dato y USDA no
    completa_usda = falta_usda & (~falta_off)

    # Guardar indicadores por producto
    df[campo + "_completa_off"] = completa_off
    df[campo + "_completa_usda"] = completa_usda

    cantidad_off = int(completa_off.sum())
    cantidad_usda = int(completa_usda.sum())

    print("\nCAMPO:", campo.upper())
    print("USDA puede completar OFF:", cantidad_off)
    print("OFF puede completar USDA:", cantidad_usda)

    # Registrar cada oportunidad encontrada
    for _, fila in df.iterrows():

        if fila[campo + "_completa_off"]:
            resultados.append({
                "codigo": fila["codigo"],
                "campo": campo,
                "fuente_que_aporta": "USDA",
                "fuente_incompleta": "Open Food Facts",
                "valor_disponible": fila[columna_usda]
            })

        if fila[campo + "_completa_usda"]:
            resultados.append({
                "codigo": fila["codigo"],
                "campo": campo,
                "fuente_que_aporta": "Open Food Facts",
                "fuente_incompleta": "USDA",
                "valor_disponible": fila[columna_off]
            })

# 4. Contar productos con alguna oportunidad
columnas_mejora = [
    columna for columna in df.columns
    if columna.endswith("_completa_off")
    or columna.endswith("_completa_usda")
]

df["tiene_complementariedad"] = (
    df[columnas_mejora].any(axis=1)
)

# 5. Guardar resultados
Path("data/processed").mkdir(parents=True, exist_ok=True)

df.to_csv(
    "data/processed/analisis_complementariedad.csv",
    index=False
)

oportunidades = pd.DataFrame(
    resultados,
    columns=[
        "codigo",
        "campo",
        "fuente_que_aporta",
        "fuente_incompleta",
        "valor_disponible"
    ]
)

oportunidades.to_csv(
    "data/processed/oportunidades_complementariedad.csv",
    index=False
)

# 6. Resumen final
print("\n--- RESUMEN FINAL ---")

print("Productos estudiados:", len(df))

print(
    "Productos con alguna oportunidad de mejora:",
    int(df["tiene_complementariedad"].sum())
)

print(
    "Productos sin oportunidades detectadas:",
    int((~df["tiene_complementariedad"]).sum())
)

print(
    "Total de campos que podrían completarse:",
    len(oportunidades)
)

print("\nArchivos guardados correctamente.")
