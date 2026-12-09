
import pandas as pd

# 1. Leer los dos archivos
off = pd.read_csv(
    "data/raw/openfoodfacts_1000.csv",
    dtype={"codigo": "string"}
)

usda = pd.read_csv(
    "data/raw/usda_300_productos.csv",
    dtype={"codigo": "string"}
)

# 2. Eliminar códigos vacíos
off = off.dropna(subset=["codigo"])
usda = usda.dropna(subset=["codigo"])

# 3. Buscar códigos presentes en ambas fuentes
coincidencias = pd.merge(
    off,
    usda,
    on="codigo",
    how="inner",
    suffixes=("_off", "_usda")
)

# 4. Mostrar resultados
print("Productos Open Food Facts:", len(off))
print("Productos USDA:", len(usda))
print("Coincidencias encontradas:", len(coincidencias))

if len(coincidencias) > 0:

    print("\nProductos coincidentes:")

    print(coincidencias[[
        "codigo",
        "nombre_off",
        "nombre_usda",
        "marca_off",
        "marca_usda"
    ]].to_string(index=False))

else:
    print("\nNo encontramos coincidencias en estas muestras.")

# 5. Guardar resultados
coincidencias.to_csv(
    "data/processed/coincidencias_productos.csv",
    index=False
)

print("\nComparación terminada.")
