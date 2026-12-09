
import pandas as pd
import requests
import time
import re
from pathlib import Path

# Archivos
entrada = "data/processed/productos_con_alertas.csv"
salida = "data/processed/patrones_racion.csv"

Path("data/processed").mkdir(parents=True, exist_ok=True)

# Recuperar resultados anteriores si existen
if Path(salida).exists():
    df = pd.read_csv(salida, dtype={"codigo": str})
else:
    df = pd.read_csv(entrada, dtype={"codigo": str})
    df["racion_g"] = float("nan")
    df["estado_consulta"] = ""
    df["nutrientes_coincidentes"] = 0
    df["posible_error_conversion"] = False

print("Productos con alertas:", len(df))

sesion = requests.Session()
sesion.headers.update({
    "User-Agent": "TFMDataEngineering/1.0 (academic research)"
})

# Buscar un tamaño de ración expresado en gramos
def obtener_gramos(texto):
    if not isinstance(texto, str):
        return None

    patron = r"(\d+(?:[.,]\d+)?)\s*(?:g|gram|grams)\b"
    resultado = re.search(patron, texto.lower())

    if resultado:
        return float(resultado.group(1).replace(",", "."))

    return None


# Revisar los productos
for i in df.index:

    # Saltar productos ya consultados
    estado = df.at[i, "estado_consulta"]

    if estado in ["completado", "sin_racion", "no_encontrado"]:
        continue

    codigo = str(df.at[i, "codigo"]).strip()

    url = (
        "https://world.openfoodfacts.org"
        f"/api/v2/product/{codigo}.json"
    )

    try:
        respuesta = sesion.get(url, timeout=20)
    except requests.RequestException as error:
        print("Error de conexión:", error)
        break

    if respuesta.status_code == 429:
        print("Límite de consultas (429).")
        print("Podrás ejecutar el script más tarde.")
        break

    if respuesta.status_code == 404:
        df.at[i, "estado_consulta"] = "no_encontrado"

    elif respuesta.status_code == 200:

        datos = respuesta.json()

        if datos.get("status") != 1:
            df.at[i, "estado_consulta"] = "no_encontrado"

        else:
            producto = datos.get("product", {})

            texto_racion = producto.get("serving_size", "")
            racion = obtener_gramos(texto_racion)

            if racion is None or racion <= 0:
                df.at[i, "estado_consulta"] = "sin_racion"
                print("SIN RACIÓN EN GRAMOS:", codigo)

            else:
                df.at[i, "racion_g"] = racion

                coincidencias = 0

                for nutriente in [
                    "grasas",
                    "proteinas",
                    "azucares"
                ]:

                    valor_usda = pd.to_numeric(
                        df.at[i, nutriente + "_usda"],
                        errors="coerce"
                    )

                    valor_off = pd.to_numeric(
                        df.at[i, nutriente + "_off"],
                        errors="coerce"
                    )

                    if pd.isna(valor_usda) or pd.isna(valor_off):
                        continue

                    if valor_usda <= 1:
                        continue

                    # Calcular lo que OFF representa por ración
                    valor_por_racion = valor_off * racion / 100

                    diferencia = abs(valor_por_racion - valor_usda)

                    tolerancia = max(0.2, valor_usda * 0.02)

                    if diferencia <= tolerancia:
                        coincidencias += 1

                df.at[i, "nutrientes_coincidentes"] = coincidencias

                # Exigir al menos dos nutrientes similares
                # y una ración menor de 100 g
                posible_error = (
                    coincidencias >= 2
                    and racion < 100
                )

                df.at[i, "posible_error_conversion"] = posible_error
                df.at[i, "estado_consulta"] = "completado"

                print(
                    codigo,
                    "| Ración:", racion, "g",
                    "| Coincidencias:", coincidencias,
                    "| Posible error:", posible_error
                )

    else:
        print("Error HTTP:", respuesta.status_code)
        break

    # Guardar el progreso
    df.to_csv(salida, index=False)

    time.sleep(6)


# Guardar el resultado final
df.to_csv(salida, index=False)

print("\n--- RESUMEN ---")
print("Productos con alertas:", len(df))

analizados = df[df["estado_consulta"] == "completado"]

print("Productos con ración verificada:", len(analizados))

print(
    "Posibles errores de conversión:",
    (analizados["posible_error_conversion"] == True).sum()
)

print("\nResultados guardados en:", salida)
