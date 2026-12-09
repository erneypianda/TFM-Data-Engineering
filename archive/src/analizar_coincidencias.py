
import pandas as pd

# 1. Leer las 100 coincidencias
ruta = "data/processed/coincidencias_dirigidas.csv"

df = pd.read_csv(ruta, dtype={"codigo": str})
df = df.drop_duplicates(subset=["codigo"])

print("PRODUCTOS COINCIDENTES:", len(df))

# 2. Campos nutricionales que vamos a comparar
nutrientes = ["grasas", "proteinas", "azucares", "energia"]

print("\n--- INFORMACIÓN FALTANTE ---")

for nutriente in nutrientes:

    columna_usda = nutriente + "_usda"
    columna_off = nutriente + "_off"

    # Convertir los datos a números
    df[columna_usda] = pd.to_numeric(
        df[columna_usda], errors="coerce"
    )

    df[columna_off] = pd.to_numeric(
        df[columna_off], errors="coerce"
    )

    # USDA tiene el dato, pero OFF no
    falta_off = (
        df[columna_off].isna() &
        df[columna_usda].notna()
    ).sum()

    # OFF tiene el dato, pero USDA no
    falta_usda = (
        df[columna_usda].isna() &
        df[columna_off].notna()
    ).sum()

    print(f"\n{nutriente.upper()}")
    print("USDA puede completar OFF:", falta_off)
    print("OFF puede completar USDA:", falta_usda)


# 3. Comparar valores de ambas fuentes
print("\n--- DIFERENCIAS NUTRICIONALES ---")

# Umbrales de prueba para detectar diferencias
umbrales = {
    "grasas": 2,
    "proteinas": 2,
    "azucares": 2,
    "energia": 20
}

for nutriente in nutrientes:

    columna_usda = nutriente + "_usda"
    columna_off = nutriente + "_off"

    # Productos con datos en las dos fuentes
    comparables = df[
        df[columna_usda].notna() &
        df[columna_off].notna()
    ].copy()

    # Calcular diferencia absoluta
    comparables["diferencia"] = (
        comparables[columna_usda] -
        comparables[columna_off]
    ).abs()

    # Contar diferencias importantes
    diferentes = (
        comparables["diferencia"] > umbrales[nutriente]
    ).sum()

    print(f"\n{nutriente.upper()}")
    print("Productos comparables:", len(comparables))
    print("Diferencias superiores al umbral:", diferentes)


# 4. Comparar ingredientes
print("\n--- INGREDIENTES ---")

ingredientes_usda = df["ingredientes_usda"].fillna("")
ingredientes_off = df["ingredientes_off"].fillna("")

# Comparación simple de texto
iguales = (
    ingredientes_usda.str.lower().str.strip() ==
    ingredientes_off.str.lower().str.strip()
)

ambos_con_datos = (
    ingredientes_usda.str.strip().ne("") &
    ingredientes_off.str.strip().ne("")
)

print("Ambas fuentes tienen ingredientes:",
      ambos_con_datos.sum())

print("Textos de ingredientes iguales:",
      (iguales & ambos_con_datos).sum())

print("Textos de ingredientes diferentes:",
      (~iguales & ambos_con_datos).sum())


# 5. Guardar los resultados originales
df.to_csv(
    "data/processed/productos_para_analisis.csv",
    index=False
)

print("\nAnálisis terminado.")
