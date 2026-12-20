"""
Carga el grafo Neo4j desde PostgreSQL (modelo: docs/03_arquitectura_tecnica.md).

- Producto se identifica por (fuente, id_fuente), NO solo por GTIN.
- No fusiona fichas USDA y OFF.
- Las 2 coincidencias locales: Producto USDA -> Producto OFF.
- Las 1.407 restantes: Producto USDA -> EvidenciaOff.
- Idempotente: MERGE + segunda ejecución sin duplicar.

Modos (independientes):
    python src/cargar_neo4j.py probar      # solo conexión
    python src/cargar_neo4j.py cargar      # LOAD + VERIFY (por defecto)
    python src/cargar_neo4j.py enriquecer  # ingredientes sueltos, categorías y consultas
"""


import csv
import hashlib
import os
import sys
from pathlib import Path

import psycopg2
import psycopg2.extras
from neo4j import GraphDatabase

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"
RUTA_CONSTRAINTS = RAIZ / "cypher" / "01_restricciones.cypher"
TAMANO_LOTE = 200


def decir(msg):
    print(msg, flush=True)


def cargar_dotenv():
    if not RUTA_ENV.exists():
        raise RuntimeError("Falta el archivo .env")
    for linea in RUTA_ENV.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave and clave not in os.environ:
            os.environ[clave] = valor


def texto(valor):
    if valor is None:
        return ""
    return str(valor)


def vacio(valor):
    return texto(valor).strip() == ""


def hash_texto(valor):
    return hashlib.sha1(texto(valor).encode("utf-8")).hexdigest()


def conectar_postgres():
    return psycopg2.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ.get("PGPASSWORD", ""),
    )


def conectar_neo4j():
    uri = os.environ["NEO4J_URI"]
    user = os.environ["NEO4J_USER"]
    password = os.environ["NEO4J_PASSWORD"]
    database = os.environ.get("NEO4J_DATABASE", "neo4j").strip() or "neo4j"
    driver = GraphDatabase.driver(uri, auth=(user, password))
    driver.verify_connectivity()
    return driver, database


def leer_tabla(conn, sql):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(sql)
        return list(cur.fetchall())


def lotes(lista, tamano=TAMANO_LOTE):
    for i in range(0, len(lista), tamano):
        yield lista[i: i + tamano]


def aplicar_restricciones(session):
    decir("== Restricciones e índices")
    for linea in RUTA_CONSTRAINTS.read_text(encoding="utf-8").splitlines():
        sentencia = linea.strip()
        if not sentencia or sentencia.startswith("//"):
            continue
        session.run(sentencia)
    decir("  OK")


def cargar_fuentes(session, productos):
    nombres = sorted({texto(p["fuente"]) for p in productos if not vacio(p["fuente"])})
    session.run(
        """
        UNWIND $filas AS fila
        MERGE (f:Fuente {nombre: fila.nombre})
        """,
        filas=[{"nombre": n} for n in nombres],
    )
    decir(f"  Fuente: {len(nombres)}")


def cargar_gtins(session, productos, evidencias):
    gtins = set()
    for p in productos:
        if not vacio(p.get("codigo_gtin14")):
            gtins.add(texto(p["codigo_gtin14"]))
    for e in evidencias:
        if not vacio(e.get("gtin14")):
            gtins.add(texto(e["gtin14"]))
    filas = [{"gtin14": g} for g in sorted(gtins)]
    for lote in lotes(filas):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (g:Gtin {gtin14: fila.gtin14})
            """,
            filas=lote,
        )
    decir(f"  Gtin: {len(filas)}")


def cargar_productos(session, productos):
    filas = []
    for p in productos:
        filas.append({
            "fuente": texto(p["fuente"]),
            "id_fuente": texto(p["id_fuente"]),
            "codigo_barras": texto(p.get("codigo_barras")),
            "codigo_gtin14": texto(p.get("codigo_gtin14")),
            "nombre": texto(p.get("nombre")),
            "marca": texto(p.get("marca")),
            "ingredientes": texto(p.get("ingredientes")),
            "categoria": texto(p.get("categoria")),
            "estado_calidad": texto(p.get("estado_calidad")),
            "energia_kcal": texto(p.get("energia_kcal")),
            "energia_kj": texto(p.get("energia_kj")),
        })

    for lote in lotes(filas):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            SET p.codigo_barras = fila.codigo_barras,
                p.codigo_gtin14 = fila.codigo_gtin14,
                p.nombre = fila.nombre,
                p.marca = fila.marca,
                p.ingredientes = fila.ingredientes,
                p.categoria = fila.categoria,
                p.estado_calidad = fila.estado_calidad,
                p.energia_kcal = fila.energia_kcal,
                p.energia_kj = fila.energia_kj
            WITH p, fila
            MATCH (f:Fuente {nombre: fila.fuente})
            MERGE (p)-[:PERTENECE_A]->(f)
            WITH p, fila
            WHERE fila.codigo_gtin14 <> ''
            MATCH (g:Gtin {gtin14: fila.codigo_gtin14})
            MERGE (p)-[:IDENTIFICADO_POR]->(g)
            """,
            filas=lote,
        )
    decir(f"  Producto: {len(filas)}")


def cargar_marcas(session, productos):
    filas = []
    vistos = set()
    for p in productos:
        marca = texto(p.get("marca")).strip()
        if marca == "" or marca in vistos:
            continue
        vistos.add(marca)
        filas.append({"nombre": marca})
    for lote in lotes(filas):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (m:Marca {nombre: fila.nombre})
            """,
            filas=lote,
        )

    rels = []
    for p in productos:
        marca = texto(p.get("marca")).strip()
        if marca == "":
            continue
        rels.append({
            "fuente": texto(p["fuente"]),
            "id_fuente": texto(p["id_fuente"]),
            "marca": marca,
        })
    for lote in lotes(rels):
        session.run(
            """
            UNWIND $filas AS fila
            MATCH (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            MATCH (m:Marca {nombre: fila.marca})
            MERGE (p)-[:TIENE_MARCA]->(m)
            """,
            filas=lote,
        )
    decir(f"  Marca: {len(filas)} | TIENE_MARCA: {len(rels)}")


def cargar_ingredientes(session, productos):
    nodos = {}
    rels = []
    for p in productos:
        ing = texto(p.get("ingredientes")).strip()
        if ing == "":
            continue
        tid = hash_texto(ing)
        nodos[tid] = ing
        rels.append({
            "fuente": texto(p["fuente"]),
            "id_fuente": texto(p["id_fuente"]),
            "texto_id": tid,
        })
    filas_nodo = [{"texto_id": k, "texto": v} for k, v in nodos.items()]
    for lote in lotes(filas_nodo):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (i:IngredienteTexto {texto_id: fila.texto_id})
            SET i.texto = fila.texto
            """,
            filas=lote,
        )
    for lote in lotes(rels):
        session.run(
            """
            UNWIND $filas AS fila
            MATCH (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            MATCH (i:IngredienteTexto {texto_id: fila.texto_id})
            MERGE (p)-[:DECLARA_INGREDIENTES]->(i)
            """,
            filas=lote,
        )
    decir(f"  IngredienteTexto: {len(filas_nodo)} | DECLARA_INGREDIENTES: {len(rels)}")


def cargar_incidencias(session, incidencias):
    filas = []
    for i in incidencias:
        filas.append({
            "incidencia_uid": texto(i["incidencia_uid"]),
            "fuente": texto(i["fuente"]),
            "id_fuente": texto(i["id_fuente"]),
            "codigo_barras": texto(i.get("codigo_barras")),
            "nombre": texto(i.get("nombre")),
            "campo": texto(i.get("campo")),
            "valor_observado": texto(i.get("valor_observado")),
            "regla": texto(i.get("regla")),
            "tipo": texto(i.get("tipo")),
            "motivo": texto(i.get("motivo")),
        })
    for lote in lotes(filas):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (i:Incidencia {incidencia_uid: fila.incidencia_uid})
            SET i.fuente = fila.fuente,
                i.id_fuente = fila.id_fuente,
                i.codigo_barras = fila.codigo_barras,
                i.nombre = fila.nombre,
                i.campo = fila.campo,
                i.valor_observado = fila.valor_observado,
                i.regla = fila.regla,
                i.tipo = fila.tipo,
                i.motivo = fila.motivo
            WITH i, fila
            MATCH (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            MERGE (p)-[:TIENE_INCIDENCIA]->(i)
            """,
            filas=lote,
        )
    decir(f"  Incidencia: {len(filas)}")


def cargar_evidencias(session, evidencias):
    """Solo evidencias OFF del estudio B (sin crear Producto OFF inventado)."""
    filas = []
    for e in evidencias:
        filas.append({
            "gtin14": texto(e["gtin14"]),
            "origen_registro": texto(e.get("origen_registro")),
            "nombre_off": texto(e.get("nombre_off")),
            "marca_off": texto(e.get("marca_off")),
            "categoria_off": texto(e.get("categoria_off")),
            "ingredientes_off": texto(e.get("ingredientes_off")),
            "grasas_off": texto(e.get("grasas_off")),
            "proteinas_off": texto(e.get("proteinas_off")),
            "azucares_off": texto(e.get("azucares_off")),
            "energia_kcal_off": texto(e.get("energia_kcal_off")),
            "energia_kj_off": texto(e.get("energia_kj_off")),
        })
    for lote in lotes(filas):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (e:EvidenciaOff {gtin14: fila.gtin14})
            SET e.origen_registro = fila.origen_registro,
                e.nombre_off = fila.nombre_off,
                e.marca_off = fila.marca_off,
                e.categoria_off = fila.categoria_off,
                e.ingredientes_off = fila.ingredientes_off,
                e.grasas_off = fila.grasas_off,
                e.proteinas_off = fila.proteinas_off,
                e.azucares_off = fila.azucares_off,
                e.energia_kcal_off = fila.energia_kcal_off,
                e.energia_kj_off = fila.energia_kj_off
            WITH e, fila
            MATCH (g:Gtin {gtin14: fila.gtin14})
            MERGE (e)-[:EVIDENCIA_OFF_PARA]->(g)
            """,
            filas=lote,
        )
    decir(f"  EvidenciaOff: {len(filas)}")


def rel_identidad(clase):
    if clase == "identidad_compatible":
        return "IDENTIDAD_COMPATIBLE"
    if clase == "identidad_dudosa":
        return "IDENTIDAD_DUDOSA"
    if clase == "identidad_incompatible":
        return "IDENTIDAD_INCOMPATIBLE"
    return None


def cargar_identidades(session, comparaciones, productos):
    """
    2 locales: Producto USDA -> Producto OFF
    1407 estudio: Producto USDA -> EvidenciaOff
    """
    off_por_gtin = {}
    usda_por_gtin = {}
    for p in productos:
        gtin = texto(p.get("codigo_gtin14"))
        if gtin == "":
            continue
        if p["fuente"] == "OpenFoodFacts":
            off_por_gtin[gtin] = texto(p["id_fuente"])
        elif p["fuente"] == "USDA":
            usda_por_gtin[gtin] = texto(p["id_fuente"])

    locales = []
    evidencias = []
    for c in comparaciones:
        gtin = texto(c["gtin14"])
        clase = texto(c["clase_identidad"])
        tipo_rel = rel_identidad(clase)
        if tipo_rel is None:
            continue
        props = {
            "gtin14": gtin,
            "clase_identidad": clase,
            "origen_coincidencia": texto(c.get("origen_coincidencia")),
            "motivo": texto(c.get("motivo")),
            "tipo_rel": tipo_rel,
        }
        origen = texto(c.get("origen_coincidencia"))
        if origen == "interseccion_csv" and gtin in usda_por_gtin and gtin in off_por_gtin:
            props["id_usda"] = usda_por_gtin[gtin]
            props["id_off"] = off_por_gtin[gtin]
            locales.append(props)
        else:
            # Estudio B: evidencia OFF (no ficha Producto inventada)
            if gtin not in usda_por_gtin:
                continue
            props["id_usda"] = usda_por_gtin[gtin]
            evidencias.append(props)

    # Relaciones por tipo (sin APOC): Producto->Producto y Producto->EvidenciaOff
    for tipo_rel in [
        "IDENTIDAD_COMPATIBLE",
        "IDENTIDAD_DUDOSA",
        "IDENTIDAD_INCOMPATIBLE",
    ]:
        lote_tipo = [f for f in locales if f["tipo_rel"] == tipo_rel]
        if lote_tipo:
            session.run(
                f"""
                UNWIND $filas AS fila
                MATCH (u:Producto {{fuente: 'USDA', id_fuente: fila.id_usda}})
                MATCH (o:Producto {{fuente: 'OpenFoodFacts', id_fuente: fila.id_off}})
                MERGE (u)-[r:{tipo_rel}]->(o)
                SET r.origen_coincidencia = fila.origen_coincidencia,
                    r.gtin14 = fila.gtin14,
                    r.motivo = fila.motivo,
                    r.destino = 'producto_off_local'
                """,
                filas=lote_tipo,
            )

        lote_ev = [f for f in evidencias if f["tipo_rel"] == tipo_rel]
        for trozo in lotes(lote_ev):
            session.run(
                f"""
                UNWIND $filas AS fila
                MATCH (u:Producto {{fuente: 'USDA', id_fuente: fila.id_usda}})
                MATCH (e:EvidenciaOff {{gtin14: fila.gtin14}})
                MERGE (u)-[r:{tipo_rel}]->(e)
                SET r.origen_coincidencia = fila.origen_coincidencia,
                    r.gtin14 = fila.gtin14,
                    r.motivo = fila.motivo,
                    r.destino = 'evidencia_off',
                    r.origen_registro = e.origen_registro
                """,
                filas=trozo,
            )

    decir(
        f"  Identidades locales Producto->Producto: {len(locales)} | "
        f"USDA->EvidenciaOff: {len(evidencias)} | total={len(locales)+len(evidencias)}"
    )


def verificar(session):
    decir("\n== VERIFY Neo4j")
    ok = True

    def contar(cypher):
        return session.run(cypher).single()[0]

    checks = [
        ("Producto", "MATCH (n:Producto) RETURN count(n)", 2700),
        ("Fuente", "MATCH (n:Fuente) RETURN count(n)", 2),
        ("Incidencia", "MATCH (n:Incidencia) RETURN count(n)", 680),
        (
            "identidades_total",
            """
            MATCH ()-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]->()
            RETURN count(r)
            """,
            1409,
        ),
        (
            "compatible",
            "MATCH ()-[r:IDENTIDAD_COMPATIBLE]->() RETURN count(r)",
            1321,
        ),
        (
            "dudosa",
            "MATCH ()-[r:IDENTIDAD_DUDOSA]->() RETURN count(r)",
            77,
        ),
        (
            "incompatible",
            "MATCH ()-[r:IDENTIDAD_INCOMPATIBLE]->() RETURN count(r)",
            11,
        ),
        (
            "locales_producto_producto",
            """
            MATCH (:Producto {fuente:'USDA'})-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]
                  ->(:Producto {fuente:'OpenFoodFacts'})
            RETURN count(r)
            """,
            2,
        ),
        (
            "usda_a_evidencia",
            """
            MATCH (:Producto {fuente:'USDA'})-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]
                  ->(:EvidenciaOff)
            RETURN count(r)
            """,
            1407,
        ),
        ("EvidenciaOff", "MATCH (n:EvidenciaOff) RETURN count(n)", 1407),
    ]

    for nombre, cypher, esperado in checks:
        obtenido = contar(cypher)
        marca = "OK" if obtenido == esperado else "FALLA"
        if obtenido != esperado:
            ok = False
        decir(f"  [{marca}] {nombre}: esperado={esperado} | neo4j={obtenido}")

    huerfanas = contar(
        """
        MATCH (i:Incidencia)
        WHERE NOT ()-[:TIENE_INCIDENCIA]->(i)
        RETURN count(i)
        """
    )
    marca = "OK" if huerfanas == 0 else "FALLA"
    if huerfanas != 0:
        ok = False
    decir(f"  [{marca}] incidencias huérfanas: {huerfanas}")

    # Conteos informativos
    for etiqueta in ["Gtin", "Marca", "IngredienteTexto"]:
        n = contar(f"MATCH (n:{etiqueta}) RETURN count(n)")
        decir(f"  [INFO] {etiqueta}: {n}")

    for rel in [
        "PERTENECE_A", "IDENTIFICADO_POR", "TIENE_MARCA",
        "DECLARA_INGREDIENTES", "TIENE_INCIDENCIA", "EVIDENCIA_OFF_PARA",
    ]:
        n = contar(f"MATCH ()-[r:{rel}]->() RETURN count(r)")
        decir(f"  [INFO] {rel}: {n}")

    return ok


def nombre_limpio(valor):
    limpio = texto(valor)
    for simbolo in "()[]{}":
        limpio = limpio.replace(simbolo, " ")
    return " ".join(limpio.replace(".", " ").split())


# Notas de función, no ingredientes: "soja (as an emulsifier)".
NOTAS_FUNCION = {
    "color",
    "colour",
    "emulsifier",
    "an emulsifier",
    "as an emulsifier",
    "as a emulsifier",
    "preservative",
    "a preservative",
    "as a preservative",
}


def _partes_en_nivel_cero(bloque):
    """Corta por comas que no están dentro de () [] {}. Un cierre suelto también separa."""
    partes = []
    actual = []
    pares = {"(": ")", "[": "]", "{": "}"}
    cierre = {")": "(", "]": "[", "}": "{"}
    pila = []
    cadena = texto(bloque)
    i = 0
    while i < len(cadena):
        caracter = cadena[i]
        if caracter in pares:
            pila.append(caracter)
            actual.append(caracter)
        elif caracter in cierre:
            if pila and pila[-1] == cierre[caracter]:
                pila.pop()
                actual.append(caracter)
                if not pila:
                    j = i + 1
                    while j < len(cadena) and cadena[j] in " .;":
                        j += 1
                    if j < len(cadena) and cadena[j] not in ",;" and cadena[j] not in cierre:
                        partes.append("".join(actual))
                        actual = []
            else:
                if "".join(actual).strip():
                    partes.append("".join(actual))
                actual = []
        elif caracter in ",;" and not pila:
            partes.append("".join(actual))
            actual = []
        else:
            actual.append(caracter)
        i += 1
    if actual:
        partes.append("".join(actual))
    return partes


def _emitir_ingrediente(bloque, vistos, claves):
    """Separa el compuesto de lo que va entre paréntesis y descarta notas de función."""
    pendiente = [texto(bloque).strip(" .;")]
    while pendiente:
        pieza = pendiente.pop(0).strip(" .;")
        if pieza == "":
            continue
        inicio = min(
            (pieza.find(marca) for marca in "([{]" if marca in pieza),
            default=-1,
        )
        if inicio == -1:
            for trozo in _partes_en_nivel_cero(pieza):
                for alternativa in trozo.replace(" AND/OR ", " AND ").split(" AND "):
                    nombre = nombre_limpio(alternativa.strip(" .;"))
                    clave = nombre.lower()
                    if len(clave) < 2 or clave in NOTAS_FUNCION or clave in claves:
                        continue
                    claves.add(clave)
                    vistos.append(nombre)
            continue
        cabeza = pieza[:inicio].strip(" .;")
        if cabeza:
            pendiente.append(cabeza)
        abre = pieza[inicio]
        if abre not in "([{":
            plano = pieza
            for simbolo in "()[]{}":
                plano = plano.replace(simbolo, ",")
            pendiente.extend(_partes_en_nivel_cero(plano))
            continue
        pares = {"(": ")", "[": "]", "{": "}"}
        cierra = {")": "(", "]": "[", "}": "{"}
        pila = [abre]
        cierre = -1
        for i, caracter in enumerate(pieza[inicio + 1:], start=inicio + 1):
            if caracter in pares:
                pila.append(caracter)
            elif caracter in cierra and pila and cierra[caracter] == pila[-1]:
                pila.pop()
                if not pila:
                    cierre = i
                    break
        if cierre == -1:
            plano = pieza
            for simbolo in "()[]{}":
                plano = plano.replace(simbolo, ",")
            pendiente.extend(_partes_en_nivel_cero(plano))
            continue
        interior = pieza[inicio + 1:cierre].strip()
        resto = pieza[cierre + 1:].strip(" .;")
        if interior:
            pendiente.extend(_partes_en_nivel_cero(interior))
        if resto:
            pendiente.append(resto)


def trocear_ingredientes(bloque):
    """Parte la lista por comas fuera de paréntesis. La clave es el nombre en minúsculas."""
    vistos = []
    claves = set()
    for parte in _partes_en_nivel_cero(bloque):
        _emitir_ingrediente(parte, vistos, claves)
    return vistos


def leer_categorias_off():
    """Jerarquía OFF que no está en PostgreSQL. Vacío si falta el CSV."""
    ruta = RAIZ / "data" / "raw" / "openfoodfacts_1000.csv"
    extra = {}
    if not ruta.exists():
        return extra
    with ruta.open(encoding="utf-8", newline="") as fichero:
        for fila in csv.DictReader(fichero):
            extra[texto(fila.get("id_fuente"))] = texto(fila.get("categorias_todas"))
    return extra


def categorias_de(producto, extra_off):
    if texto(producto.get("fuente")) == "USDA":
        nombre = nombre_limpio(producto.get("categoria"))
        return [nombre] if nombre else []
    texto_cat = extra_off.get(texto(producto.get("id_fuente")), "")
    vistos = []
    claves = set()
    for trozo in texto_cat.split(","):
        nombre = nombre_limpio(trozo)
        clave = nombre.lower()
        if len(clave) < 2 or clave in claves:
            continue
        claves.add(clave)
        vistos.append(nombre)
    return vistos


def enriquecer_en_sesion(session, productos):
    """Añade Ingrediente y Categoria sin borrar IngredienteTexto."""
    extra_off = leer_categorias_off()
    nodos_ing = {}
    rels_ing = []
    nodos_cat = {}
    rels_cat = []
    for producto in productos:
        fuente = texto(producto.get("fuente"))
        id_fuente = texto(producto.get("id_fuente"))
        for orden, nombre in enumerate(trocear_ingredientes(producto.get("ingredientes")), start=1):
            clave = nombre.lower()
            nodos_ing.setdefault(clave, nombre)
            rels_ing.append({
                "fuente": fuente,
                "id_fuente": id_fuente,
                "nombre": clave,
                "orden": orden,
            })
        for nombre in categorias_de(producto, extra_off):
            clave = nombre.lower()
            nodos_cat.setdefault(clave, nombre)
            rels_cat.append({
                "fuente": fuente,
                "id_fuente": id_fuente,
                "nombre": clave,
            })

    for lote in lotes([{"nombre": k, "texto": v} for k, v in nodos_ing.items()]):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (i:Ingrediente {nombre: fila.nombre})
            SET i.texto = fila.texto
            """,
            filas=lote,
        )
    for lote in lotes(rels_ing):
        session.run(
            """
            UNWIND $filas AS fila
            MATCH (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            MATCH (i:Ingrediente {nombre: fila.nombre})
            MERGE (p)-[r:CONTIENE]->(i)
            SET r.orden = fila.orden
            """,
            filas=lote,
        )
    for lote in lotes([{"nombre": k, "texto": v} for k, v in nodos_cat.items()]):
        session.run(
            """
            UNWIND $filas AS fila
            MERGE (c:Categoria {nombre: fila.nombre})
            SET c.texto = fila.texto
            """,
            filas=lote,
        )
    for lote in lotes(rels_cat):
        session.run(
            """
            UNWIND $filas AS fila
            MATCH (p:Producto {fuente: fila.fuente, id_fuente: fila.id_fuente})
            MATCH (c:Categoria {nombre: fila.nombre})
            MERGE (p)-[:CLASIFICADO_EN]->(c)
            """,
            filas=lote,
        )
    decir(
        f"  Ingrediente: {len(nodos_ing)} | CONTIENE: {len(rels_ing)} | "
        f"Categoria: {len(nodos_cat)} | CLASIFICADO_EN: {len(rels_cat)}"
    )


def consultas_enriquecidas(session):
    """Cuatro lecturas didácticas sobre ingredientes, categorías e incidencias."""
    decir("\n== Consultas")
    decir("-- Ingredientes compartidos por más productos")
    for fila in session.run(
        """
        MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
        RETURN i.texto AS ingrediente, count(DISTINCT p) AS productos
        ORDER BY productos DESC
        LIMIT 8
        """
    ):
        decir(f"  {fila['productos']:5}  {fila['ingrediente']}")

    decir("-- Ingredientes presentes en USDA y en Open Food Facts")
    for fila in session.run(
        """
        MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
        WITH i, collect(DISTINCT p.fuente) AS fuentes, count(DISTINCT p) AS productos
        WHERE size(fuentes) = 2
        RETURN i.texto AS ingrediente, productos
        ORDER BY productos DESC
        LIMIT 8
        """
    ):
        decir(f"  {fila['productos']:5}  {fila['ingrediente']}")

    decir("-- Categorías con más productos y cuántos tienen alguna incidencia")
    for fila in session.run(
        """
        MATCH (p:Producto)-[:CLASIFICADO_EN]->(c:Categoria)
        OPTIONAL MATCH (p)-[:TIENE_INCIDENCIA]->(inc:Incidencia)
        WITH c, p, count(inc) AS n_inc
        RETURN c.texto AS categoria,
               count(p) AS productos,
               sum(CASE WHEN n_inc > 0 THEN 1 ELSE 0 END) AS con_alerta
        ORDER BY productos DESC
        LIMIT 8
        """
    ):
        decir(
            f"  {fila['productos']:5} productos, {fila['con_alerta']:4} con alerta  "
            f"{fila['categoria']}"
        )

    decir("-- El ingrediente compartido más frecuente, por fuente")
    for fila in session.run(
        """
        MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
        WITH i, collect(DISTINCT p.fuente) AS fuentes, count(DISTINCT p) AS productos
        WHERE size(fuentes) = 2
        WITH i, productos
        ORDER BY productos DESC
        LIMIT 1
        MATCH (q:Producto)-[:CONTIENE]->(i)
        OPTIONAL MATCH (q)-[:TIENE_INCIDENCIA]->(inc:Incidencia)
        RETURN i.texto AS ingrediente, q.fuente AS fuente,
               count(DISTINCT q) AS productos, count(DISTINCT inc) AS incidencias
        ORDER BY fuente
        """
    ):
        decir(
            f"  {fila['ingrediente']} | {fila['fuente']}: "
            f"{fila['productos']} productos, {fila['incidencias']} incidencias"
        )


def enriquecer():
    """Solo ingredientes individuales, categorías y consultas. No recarga el grafo."""
    cargar_dotenv()
    decir("== Lectura PostgreSQL (ingredientes y categoría)")
    pg = conectar_postgres()
    try:
        productos = leer_tabla(
            pg,
            "SELECT fuente, id_fuente, ingredientes, categoria FROM productos",
        )
        decir(f"  productos={len(productos)}")
    finally:
        pg.close()

    driver, database = conectar_neo4j()
    decir(f"  database={database} (password oculta)")
    try:
        with driver.session(database=database) as session:
            aplicar_restricciones(session)
            decir("\n== ENRIQUECER")
            enriquecer_en_sesion(session, productos)
            consultas_enriquecidas(session)
    finally:
        driver.close()


def main():
    cargar_dotenv()
    decir("== Lectura PostgreSQL")
    pg = conectar_postgres()
    try:
        productos = leer_tabla(pg, "SELECT * FROM productos")
        incidencias = leer_tabla(pg, "SELECT * FROM incidencias")
        comparaciones = leer_tabla(pg, "SELECT * FROM comparacion_identidad")
        # Evidencias solo para comparaciones del estudio B (sin ficha OFF local)
        evidencias = leer_tabla(
            pg,
            """
            SELECT c.gtin14,
                   q.origen_registro,
                   c.nombre_off, c.marca_off, c.categoria_off,
                   c.ingredientes_off,
                   c.grasas_off, c.proteinas_off, c.azucares_off,
                   c.energia_kcal_off,
                   COALESCE(q.energia_kj_off, '') AS energia_kj_off
            FROM comparacion_identidad c
            LEFT JOIN consultas_gtin q ON q.gtin14 = c.gtin14
            WHERE c.origen_coincidencia = 'consulta_api_off'
            """,
        )
        decir(f"  productos={len(productos)} incidencias={len(incidencias)}")
        decir(
            f"  comparaciones={len(comparaciones)} "
            f"evidencias_off={len(evidencias)}"
        )
    finally:
        pg.close()

    decir("\n== Conexión Neo4j")
    driver, database = conectar_neo4j()
    decir(f"  database={database} (password oculta)")

    try:
        with driver.session(database=database) as session:
            aplicar_restricciones(session)

            decir("\n== CARGA (MERGE por lotes)")
            cargar_fuentes(session, productos)
            cargar_gtins(session, productos, evidencias)
            cargar_productos(session, productos)
            cargar_marcas(session, productos)
            cargar_ingredientes(session, productos)
            enriquecer_en_sesion(session, productos)
            cargar_incidencias(session, incidencias)
            cargar_evidencias(session, evidencias)
            cargar_identidades(session, comparaciones, productos)

            ok = verificar(session)
            if not ok:
                decir("\nVERIFY con diferencias. Revisa los FALLA.")
                sys.exit(3)
            decir("\nRESULTADO: carga Neo4j verificada.")
    finally:
        driver.close()


def probar_conexion():
    """Solo comprueba Neo4j; no carga nodos."""
    cargar_dotenv()
    uri = os.environ.get("NEO4J_URI", "").strip()
    user = os.environ.get("NEO4J_USER", "").strip()
    password = os.environ.get("NEO4J_PASSWORD", "")
    database = os.environ.get("NEO4J_DATABASE", "neo4j").strip() or "neo4j"
    if not uri or not user:
        print("Faltan NEO4J_URI o NEO4J_USER en el .env")
        sys.exit(1)
    print("Probando conexión a Neo4j...")
    print(f"  URI={uri}")
    print(f"  user={user}")
    print(f"  database={database}")
    print("  password=(oculta)")
    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        driver.verify_connectivity()
        with driver.session(database=database) as session:
            nodos = session.run("MATCH (n) RETURN count(n) AS n").single()["n"]
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS n").single()["n"]
            print(f"Nodos actuales: {nodos}")
            print(f"Relaciones actuales: {rels}")
        print("OK: Python se conecta correctamente a Neo4j.")
    except Exception as error:
        print(f"ERROR de conexión Neo4j: {error}")
        sys.exit(2)
    finally:
        driver.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        main()
    elif args[0] in ("-h", "--help", "help"):
        print("Uso: python src/cargar_neo4j.py [probar|cargar|enriquecer]")
    elif args[0] == "probar":
        probar_conexion()
    elif args[0] == "cargar":
        main()
    elif args[0] == "enriquecer":
        enriquecer()
    else:
        print(f"Modo desconocido: {args[0]}")
        sys.exit(1)
