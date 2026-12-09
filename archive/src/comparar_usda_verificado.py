
import pandas as pd
from pathlib import Path

# 1. Leer los archivos
anterior = pd.read_csv(
    "data/processed/coincidencias_dirigidas.csv",
    dtype={"codigo": str}
)

completo = pd.read_csv(
    "data/processed/usda_verificado.csv",
    dtype={"codigo": str}
)

# 2. Conservar registros válidos y únicos
anterior = anterior.dropna(subset=["codigo"])
anterior = anterior.drop_duplicates(subset=["codigo"])

completo = completo.dropna(subset=["codigo"])
completo = completo.drop_duplicates(subset=["codigo"])

# 3. Unir nuestros datos con la ficha completa USDA
df = anterior.merge(
    completo,
    on="codigo",
    how="inner"
)

print("PRODUCTOS COMPARADOS:", len(df))

nutrientes = ["grasas", "proteinas", "azucares", "energia"]

total_nuevos = 0
total_usda_a_off = 0
total_off_a_usda = 0

print("\n--- COMPARACIÓN DE NUTRIENTES ---")

for nutriente in nutrientes:

    vieja = nutriente + "_usda"
    nueva = nutriente + "_usda_completo"
    off = nutriente + "_off"

    # Convertir los valores a números
    for columna in [vieja, nueva, off]:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce"
        )

    # Antes no teníamos el nutriente,
    # pero la ficha completa USDA sí lo tiene
    nuevos = (
        df[vieja].isna() &
        df[nueva].notna()
    )

    # USDA completo puede aportar un dato a OFF
    completa_off = (
        df[off].isna() &
        df[nueva].notna()
    )

    # OFF puede aportar un dato ausente en USDA completo
    completa_usda = (
        df[nueva].isna() &
        df[off].notna()
    )

    # Comparar extracción anterior y ficha completa
    ambos = (
        df[vieja].notna() &
        df[nueva].notna()
    )

    diferentes = (
        ambos &
        ((df[vieja] - df[nueva]).abs() > 0.1)
    )

    print("\n", nutriente.upper())
    print("Nuevos datos recuperados en USDA:", int(nuevos.sum()))
    print("USDA puede completar OFF:", int(completa_off.sum()))
    print("OFF puede completar USDA:", int(completa_usda.sum()))
    print("Diferencias entre extracciones USDA:", int(diferentes.sum()))

    df[nutriente + "_nuevo_usda"] = nuevos
    df[nutriente + "_completa_off"] = completa_off
    df[nutriente + "_completa_usda"] = completa_usda
    df[nutriente + "_cambio_usda"] = diferentes

    total_nuevos += int(nuevos.sum())
    total_usda_a_off += int(completa_off.sum())
    total_off_a_usda += int(completa_usda.sum())

# 4. Guardar los resultados
Path("data/processed").mkdir(parents=True, exist_ok=True)

salida = "data/processed/comparacion_usda_verificado.csv"

df.to_csv(salida, index=False)

# 5. Resumen final
print("\n--- RESUMEN FINAL ---")
print("Productos estudiados:", len(df))
print("Nutrientes recuperados al consultar USDA completo:", total_nuevos)
print("Campos que USDA podría aportar a OFF:", total_usda_a_off)
print("Campos que OFF podría aportar a USDA:", total_off_a_usda)
print("Archivo guardado:", salida)
