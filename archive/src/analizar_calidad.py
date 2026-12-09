import pandas as pd 

df = pd.read_csv("data/raw/muestra_20_productos.csv")

print(df.head())

print("Total de productos :", len(df))

valores_nulos = df.isna().sum()
print(valores_nulos)

filas_con_nulos = df.isna().any(axis = 1).sum()
print(filas_con_nulos)

codigos = df["codigo"].dropna()
print("Codigos Duplicados:" , codigos.duplicated().sum())

porcentaje_nulos =  (df.isna().sum() / len(df)) * 100 

print(porcentaje_nulos.round(2))

calidad = pd.DataFrame({
    "campo": valores_nulos.index,
    "nulos": valores_nulos.values,
    "porcentaje_nulos": porcentaje_nulos.values
})

calidad.to_csv(
    "data/processed/calidad_openfoodfacts.csv",
    index=False
)
print("Resultados de calidad")
