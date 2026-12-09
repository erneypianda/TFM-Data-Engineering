import pandas as pd

# 1. Leer los productos
ruta = "data/raw/openfoodfacts_1000.csv"

df = pd.read_csv(ruta, dtype={"codigo": "string"})

# 2. Contar los productos
print("Total de productos:", len(df))

# 3. Contar los valores vacíos de cada columna
nulos = df.isna().sum()

print("\nValores vacíos por columna:")
print(nulos)

# 4. Calcular el porcentaje de valores vacíos
porcentajes = (nulos / len(df)) * 100

print("\nPorcentaje de valores vacíos:")
print(porcentajes)

# 5. Comprobar códigos duplicados
duplicados = df["codigo"].dropna().duplicated().sum()

print("\nCódigos duplicados:", duplicados)

# Contar los valores vacíos de cada columna
nulos = df.isna().sum()

print("\nValores vacíos por columna:")
print(nulos)

# Calcular qué porcentaje está vacío
porcentajes = (nulos / len(df)) * 100

print("\nPorcentaje de valores vacíos:")
print(porcentajes.round(2))