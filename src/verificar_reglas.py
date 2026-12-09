"""
Verificación sencilla de las reglas de calidad.

No usa frameworks complejos. Crea productos de ejemplo (como manzanas y peras)
y comprueba que las reglas responden como esperamos.

Ejecutar:
    python src/verificar_reglas.py
"""

from analizar_calidad import (
    a_numero,
    codigo_gtin14,
    esta_vacio,
    normalizar_unidad,
    regla_energia,
    regla_maximos,
    regla_textos,
    regla_valores_numericos,
)

# Contadores de resultados
pasados = 0
fallados = 0


def comprobar(nombre, condicion, detalle=""):
    """Imprime OK o FALLO y actualiza el contador."""
    global pasados, fallados
    if condicion:
        pasados = pasados + 1
        print(f"  OK   - {nombre}")
    else:
        fallados = fallados + 1
        if detalle:
            print(f"  FALLO - {nombre}: {detalle}")
        else:
            print(f"  FALLO - {nombre}")


def producto_base():
    """Producto válido de ejemplo: una 'manzana' con datos coherentes."""
    return {
        "fuente": "Prueba",
        "id_fuente": "MANZANA001",
        "codigo_barras": "3017620429484",
        "nombre": "Manzana de prueba",
        "marca": "Huerto",
        "ingredientes": "manzana",
        "grasas": 0.2,
        "grasas_unidad": "g",
        "grasas_texto_original": "0.2",
        "proteinas": 0.3,
        "proteinas_unidad": "g",
        "proteinas_texto_original": "0.3",
        "azucares": 10.0,
        "azucares_unidad": "g",
        "azucares_texto_original": "10.0",
        "energia_kcal": 52.0,
        "energia_kcal_unidad": "kcal",
        "energia_kcal_texto_original": "52.0",
        "energia_kj": 218.0,  # 52 * 4.184 ≈ 217.6
        "energia_kj_unidad": "kj",
        "energia_kj_texto_original": "218.0",
        "base_nutrientes": "100 g",
        "racion_unidad_original": "g",
    }


def prueba_vacios_no_son_cero():
    print("\n1. Un valor vacío NO se interpreta como cero")
    comprobar("esta_vacio('') es True", esta_vacio("") is True)
    comprobar("esta_vacio(None) es True", esta_vacio(None) is True)
    comprobar("a_numero('') es None", a_numero("") is None)
    comprobar("a_numero(None) es None", a_numero(None) is None)
    comprobar("a_numero('0') sí es 0", a_numero("0") == 0.0)


def prueba_ceros_codigo_barras():
    print("\n2. Los códigos de barras conservan ceros a la izquierda")
    codigo = "0031146055010"
    gtin14 = codigo_gtin14(codigo)
    comprobar("GTIN-14 rellena ceros", gtin14 == "00031146055010")
    comprobar("el código original no se altera", codigo == "0031146055010")


def prueba_unidades():
    print("\n3. Las unidades se reconocen correctamente")
    comprobar("G -> g", normalizar_unidad("G") == "g")
    comprobar("GRM -> g", normalizar_unidad("GRM") == "g")
    comprobar("KCAL -> kcal", normalizar_unidad("KCAL") == "kcal")
    comprobar("kJ -> kj", normalizar_unidad("kJ") == "kj")
    comprobar("vacío -> None", normalizar_unidad("") is None)
    comprobar("xyz se deja como texto", normalizar_unidad("xyz") == "xyz")


def prueba_nutrientes_negativos():
    print("\n4. Detectamos nutrientes negativos")
    pera = producto_base()
    pera["id_fuente"] = "PERA_NEGATIVA"
    pera["nombre"] = "Pera con grasa negativa"
    pera["grasas"] = -2.0
    pera["grasas_texto_original"] = "-2.0"

    incidencias = regla_valores_numericos(pera)
    reglas = [i["regla"] for i in incidencias]
    comprobar("aparece valor_negativo", "valor_negativo" in reglas)


def prueba_macronutriente_mayor_100():
    print("\n5. Detectamos valores > 100 g por 100 g")
    pera = producto_base()
    pera["id_fuente"] = "PERA_IMPOSIBLE"
    pera["nombre"] = "Pera con 150 g de azúcar"
    pera["azucares"] = 150.0
    pera["azucares_texto_original"] = "150.0"

    incidencias = regla_maximos(pera)
    reglas = [i["regla"] for i in incidencias]
    comprobar("aparece macronutriente_mayor_100", "macronutriente_mayor_100" in reglas)


def prueba_kj_kcal_grave():
    print("\n6. Detectamos inconsistencias graves entre kcal y kJ")
    pera = producto_base()
    pera["id_fuente"] = "PERA_KJ"
    pera["nombre"] = "Pera con kJ imposible"
    pera["energia_kcal"] = 200.0
    pera["energia_kcal_texto_original"] = "200.0"
    pera["energia_kj"] = 4.0  # debería ser ~837 kJ
    pera["energia_kj_texto_original"] = "4.0"

    incidencias = regla_energia(pera)
    reglas = [i["regla"] for i in incidencias]
    comprobar(
        "aparece kj_kcal_conversion_imposible",
        "kj_kcal_conversion_imposible" in reglas,
        detalle=str(reglas),
    )


def prueba_producto_valido_sin_falsos():
    print("\n7. Un producto válido no genera incidencias falsas")
    manzana = producto_base()

    incidencias = []
    for regla in [regla_textos, regla_valores_numericos, regla_maximos, regla_energia]:
        for incidencia in regla(manzana):
            incidencias.append(incidencia)

    comprobar(
        "la manzana válida no tiene incidencias en estas reglas",
        len(incidencias) == 0,
        detalle=str(incidencias),
    )


def main():
    print("Pruebas de validación del TFM")
    print("=" * 40)

    prueba_vacios_no_son_cero()
    prueba_ceros_codigo_barras()
    prueba_unidades()
    prueba_nutrientes_negativos()
    prueba_macronutriente_mayor_100()
    prueba_kj_kcal_grave()
    prueba_producto_valido_sin_falsos()

    print("\n" + "=" * 40)
    print(f"Resultado: {pasados} OK, {fallados} fallos")
    if fallados > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
