"""
Carga en PostgreSQL los CSV ya generados por la pipeline del TFM.

- No modifica CSV ni scripts ETL.
- USDA y OFF se guardan como fichas separadas (clave: fuente + id_fuente).
- Los datos raw no se sobrescriben con la versión normalizada.
- Repetir la carga no duplica filas (UPSERT).
- Si una clave ya existe con datos distintos, se registra en carga_conflictos.
- Usa transacciones: si falla algo, hace rollback.

Credenciales solo por variables de entorno / archivo .env
(nunca escribas la contraseña en este archivo).

Modos (independientes):
    python src/cargar_postgresql.py probar   # solo conexión
    python src/cargar_postgresql.py vistas   # aplica sql/02_crear_vistas.sql
    python src/cargar_postgresql.py cargar   # LOAD + VERIFY (por defecto si no hay args)
"""


import hashlib
import os
import sys
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_batch

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"
RUTA_SQL = RAIZ / "sql" / "01_crear_tablas.sql"

CSV = {
    "usda_raw": RAIZ / "data" / "raw" / "usda_1000.csv",
    "off_raw": RAIZ / "data" / "raw" / "openfoodfacts_1000.csv",
    "productos": RAIZ / "data" / "processed" / "productos_normalizados.csv",
    "incidencias": RAIZ / "data" / "processed" / "incidencias_calidad.csv",
    "coincidencias_csv": (
        RAIZ / "data" / "processed" / "estudio_fuentes" / "coincidencias_gtin.csv"
    ),
    "consultas_gtin": (
        RAIZ / "data" / "processed" / "estudio_fuentes" / "resultados_consultas_gtin.csv"
    ),
    "comparacion": (
        RAIZ
        / "data"
        / "processed"
        / "estudio_fuentes"
        / "comparacion_productos_coincidentes.csv"
    ),
}


def decir(texto):
    print(texto, flush=True)


def cargar_dotenv():
    """Carga .env en os.environ sin mostrar secretos."""
    if not RUTA_ENV.exists():
        return
    for linea in RUTA_ENV.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave and clave not in os.environ:
            os.environ[clave] = valor


def leer_csv(ruta):
    return pd.read_csv(ruta, dtype=str).fillna("")


def auditar_csv():
    """Revisa columnas e identificadores reales antes de cargar."""
    decir("== AUDITORÍA CSV")
    data = {}
    for nombre, ruta in CSV.items():
        if not ruta.exists():
            decir(f"  FALTA: {ruta}")
            return None
        df = leer_csv(ruta)
        data[nombre] = df
        decir(f"  {nombre}: {len(df)} filas, {len(df.columns)} columnas")
        decir(f"    columnas: {list(df.columns)}")

    # Duplicados relevantes
    dups_prod = data["productos"].duplicated(["fuente", "id_fuente"]).sum()
    dups_usda = data["usda_raw"].duplicated("id_fuente").sum()
    dups_off = data["off_raw"].duplicated("id_fuente").sum()
    dups_cons = data["consultas_gtin"].duplicated("gtin14").sum()
    dups_comp = data["comparacion"].duplicated("gtin14").sum()
    dups_coinc = data["coincidencias_csv"].duplicated("gtin14").sum()
    key_inc = [
        "fuente", "id_fuente", "regla", "campo",
        "valor_observado", "tipo", "motivo",
    ]
    dups_inc = data["incidencias"].duplicated(key_inc).sum()

    decir(
        "  duplicados: "
        f"productos={dups_prod}, usda={dups_usda}, off={dups_off}, "
        f"inc={dups_inc}, coinc={dups_coinc}, consultas={dups_cons}, "
        f"comparacion={dups_comp}"
    )
    if max(dups_prod, dups_usda, dups_off, dups_inc, dups_coinc, dups_cons, dups_comp) > 0:
        decir("  AVISO: hay duplicados; revisa antes de forzar unicidad.")
        return None

    # GTIN compartido entre fuentes en normalizados (filas separadas = correcto)
    ambos = (
        data["productos"][data["productos"]["codigo_gtin14"] != ""]
        .groupby("codigo_gtin14")["fuente"]
        .nunique()
    )
    decir(f"  GTIN en USDA y OFF a la vez (filas separadas): {int((ambos > 1).sum())}")
    return data


def conectar():
    """Abre conexión con variables de entorno. No imprime la contraseña."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return psycopg2.connect(url)

    host = os.environ.get("PGHOST", "localhost")
    port = os.environ.get("PGPORT", "5432")
    dbname = os.environ.get("PGDATABASE", "").strip()
    user = os.environ.get("PGUSER", "").strip()
    password = os.environ.get("PGPASSWORD", "")

    if not dbname or not user:
        raise RuntimeError(
            "Faltan PGDATABASE/PGUSER (o DATABASE_URL) en el entorno /.env"
        )

    return psycopg2.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
    )


def crear_tablas(cur):
    sql = RUTA_SQL.read_text(encoding="utf-8")
    cur.execute(sql)
    decir("Tablas creadas/verificadas con sql/01_crear_tablas.sql")


def uid_incidencia(fila):
    partes = [
        fila["fuente"], fila["id_fuente"], fila["regla"], fila["campo"],
        fila["valor_observado"], fila["tipo"], fila["motivo"],
        fila.get("codigo_barras", ""),
    ]
    return hashlib.sha1("||".join(partes).encode("utf-8")).hexdigest()


def registrar_conflicto(cur, id_ejecucion, tabla, clave, detalle):
    cur.execute(
        """
        INSERT INTO carga_conflictos (id_ejecucion, tabla_destino, clave, detalle)
        VALUES (%s, %s, %s, %s)
        """,
        (id_ejecucion, tabla, clave, detalle),
    )


def upsert_simple(cur, tabla, df, columnas, pk_cols, id_ejecucion):
    """
    Inserta o actualiza fila a fila.
    Si la clave ya existe y el contenido cambia, registra el conflicto.
    """
    if id_ejecucion is not None and "id_ejecucion" in columnas:
        df = df.copy()
        df["id_ejecucion"] = str(id_ejecucion)

    cols = [c for c in columnas if c in df.columns or c == "id_ejecucion"]
    for c in cols:
        if c not in df.columns:
            df[c] = ""

    no_pk = [c for c in cols if c not in pk_cols]
    placeholders = ", ".join(["%s"] * len(cols))
    col_sql = ", ".join(cols)
    set_sql = ", ".join([f"{c} = EXCLUDED.{c}" for c in no_pk])
    pk_sql = ", ".join(pk_cols)

    # Detectar conflictos de contenido
    where = " AND ".join([f"{c} = %s" for c in pk_cols])
    select_sql = f"SELECT {', '.join(cols)} FROM {tabla} WHERE {where}"

    conflictos = 0
    for _, fila in df.iterrows():
        pk_vals = tuple(str(fila[c]) for c in pk_cols)
        cur.execute(select_sql, pk_vals)
        anterior = cur.fetchone()
        if anterior is not None:
            nuevo = tuple(str(fila[c]) for c in cols)
            # Comparar columnas de datos (ignorando id_ejecucion al comparar)
            idxs = [i for i, c in enumerate(cols) if c != "id_ejecucion"]
            ant = tuple(anterior[i] if anterior[i] is not None else "" for i in idxs)
            nue = tuple(nuevo[i] for i in idxs)
            if ant != nue:
                conflictos += 1
                registrar_conflicto(
                    cur,
                    id_ejecucion,
                    tabla,
                    str(pk_vals),
                    "La clave ya existía con valores distintos; se actualiza y se registra.",
                )

    insert_sql = (
        f"INSERT INTO {tabla} ({col_sql}) VALUES ({placeholders}) "
        f"ON CONFLICT ({pk_sql}) DO UPDATE SET {set_sql}"
    )
    valores = [tuple(str(fila[c]) for c in cols) for _, fila in df.iterrows()]
    execute_batch(cur, insert_sql, valores, page_size=200)
    decir(f"  {tabla}: {len(valores)} filas (conflictos registrados: {conflictos})")
    return len(valores), conflictos


def iniciar_ejecucion(cur):
    cur.execute(
        """
        INSERT INTO ejecuciones (script, estado, mensaje)
        VALUES (%s, %s, %s)
        RETURNING id_ejecucion
        """,
        ("cargar_postgresql.py", "en_curso", "Carga iniciada"),
    )
    return cur.fetchone()[0]


def cerrar_ejecucion(cur, id_ejecucion, estado, mensaje, contadores):
    cur.execute(
        """
        UPDATE ejecuciones
        SET fecha_fin = NOW(),
            estado = %s,
            mensaje = %s,
            filas_productos = %s,
            filas_incidencias = %s,
            filas_coincidencias = %s,
            filas_consultas = %s
        WHERE id_ejecucion = %s
        """,
        (
            estado,
            mensaje,
            contadores.get("productos"),
            contadores.get("incidencias"),
            contadores.get("coincidencias"),
            contadores.get("consultas"),
            id_ejecucion,
        ),
    )


def verificar(cur, data):
    """VERIFY: compara CSV y PostgreSQL + relaciones básicas."""
    decir("\n== VERIFY")
    ok = True

    checks = [
        ("productos_usda_raw", len(data["usda_raw"])),
        ("productos_off_raw", len(data["off_raw"])),
        ("productos", len(data["productos"])),
        ("incidencias", len(data["incidencias"])),
        ("coincidencias_csv", len(data["coincidencias_csv"])),
        ("consultas_gtin", len(data["consultas_gtin"])),
        ("comparacion_identidad", len(data["comparacion"])),
    ]
    for tabla, esperado in checks:
        cur.execute(f"SELECT COUNT(*) FROM {tabla}")
        obtenido = cur.fetchone()[0]
        marca = "OK" if obtenido == esperado else "FALLA"
        if obtenido != esperado:
            ok = False
        decir(f"  [{marca}] {tabla}: CSV={esperado} | PG={obtenido}")

    # Productos por fuente (no fusionados)
    for fuente in ["USDA", "OpenFoodFacts"]:
        esperado = int((data["productos"]["fuente"] == fuente).sum())
        cur.execute("SELECT COUNT(*) FROM productos WHERE fuente = %s", (fuente,))
        obtenido = cur.fetchone()[0]
        marca = "OK" if obtenido == esperado else "FALLA"
        if obtenido != esperado:
            ok = False
        decir(f"  [{marca}] productos fuente={fuente}: CSV={esperado} | PG={obtenido}")

    # FK incidencias -> productos
    cur.execute(
        """
        SELECT COUNT(*)
        FROM incidencias i
        LEFT JOIN productos p
          ON i.fuente = p.fuente AND i.id_fuente = p.id_fuente
        WHERE p.id_fuente IS NULL
        """
    )
    huerfanas = cur.fetchone()[0]
    marca = "OK" if huerfanas == 0 else "FALLA"
    if huerfanas != 0:
        ok = False
    decir(f"  [{marca}] incidencias sin producto: {huerfanas}")

    # Afectados
    afectados_csv = data["incidencias"].groupby(["fuente", "id_fuente"]).ngroups
    cur.execute(
        "SELECT COUNT(*) FROM (SELECT 1 FROM incidencias GROUP BY fuente, id_fuente) t"
    )
    afectados_pg = cur.fetchone()[0]
    marca = "OK" if afectados_pg == afectados_csv else "FALLA"
    if afectados_pg != afectados_csv:
        ok = False
    decir(f"  [{marca}] productos afectados: CSV={afectados_csv} | PG={afectados_pg}")

    # Resultados análisis B
    for resultado, esperado in data["consultas_gtin"]["resultado"].value_counts().items():
        cur.execute(
            "SELECT COUNT(*) FROM consultas_gtin WHERE resultado = %s",
            (resultado,),
        )
        obtenido = cur.fetchone()[0]
        marca = "OK" if obtenido == int(esperado) else "FALLA"
        if obtenido != int(esperado):
            ok = False
        decir(
            f"  [{marca}] consultas_gtin.{resultado}: "
            f"CSV={int(esperado)} | PG={obtenido}"
        )

    cur.execute("SELECT COUNT(*) FROM carga_conflictos")
    n_conf = cur.fetchone()[0]
    decir(f"  [INFO] filas en carga_conflictos (histórico): {n_conf}")
    decir(
        "  [INFO] Vuelve a ejecutar este script: los COUNT(*) deben "
        "seguir iguales (sin duplicar productos/incidencias/coincidencias)."
    )
    return ok


def main():
    cargar_dotenv()
    data = auditar_csv()
    if data is None:
        decir("Auditoría fallida. No se carga nada.")
        sys.exit(1)

    decir("\n== CONEXIÓN")
    try:
        conn = conectar()
    except Exception as error:
        decir(f"No se pudo conectar: {error}")
        decir(
            "PostgreSQL NO está cargado ni verificado.\n"
            "Configura .env (PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD)\n"
            "o DATABASE_URL y vuelve a ejecutar."
        )
        sys.exit(2)

    id_ejecucion = None
    contadores = {}
    try:
        # 1) Crear tablas fuera de la transacción de carga
        conn.autocommit = True
        cur = conn.cursor()
        crear_tablas(cur)
        conn.autocommit = False
        cur = conn.cursor()

        id_ejecucion = iniciar_ejecucion(cur)

        decir("\n== CARGA")
        # Raw primero (procedencia original; sin columna id_ejecucion)
        upsert_simple(
            cur,
            "productos_usda_raw",
            data["usda_raw"],
            list(data["usda_raw"].columns),
            ["id_fuente"],
            None,
        )
        upsert_simple(
            cur,
            "productos_off_raw",
            data["off_raw"],
            list(data["off_raw"].columns),
            ["id_fuente"],
            None,
        )

        cols_prod = list(data["productos"].columns) + ["id_ejecucion"]
        n_prod, _ = upsert_simple(
            cur, "productos", data["productos"], cols_prod,
            ["fuente", "id_fuente"], id_ejecucion,
        )
        contadores["productos"] = n_prod

        inc = data["incidencias"].copy()
        inc["incidencia_uid"] = [uid_incidencia(f) for _, f in inc.iterrows()]
        cols_inc = ["incidencia_uid"] + list(data["incidencias"].columns) + ["id_ejecucion"]
        n_inc, _ = upsert_simple(
            cur, "incidencias", inc, cols_inc, ["incidencia_uid"], id_ejecucion,
        )
        contadores["incidencias"] = n_inc

        cols_coinc = list(data["coincidencias_csv"].columns) + ["id_ejecucion"]
        n_coinc, _ = upsert_simple(
            cur, "coincidencias_csv", data["coincidencias_csv"], cols_coinc,
            ["gtin14"], id_ejecucion,
        )
        contadores["coincidencias"] = n_coinc

        cols_cons = list(data["consultas_gtin"].columns) + ["id_ejecucion"]
        n_cons, _ = upsert_simple(
            cur, "consultas_gtin", data["consultas_gtin"], cols_cons,
            ["gtin14"], id_ejecucion,
        )
        contadores["consultas"] = n_cons

        cols_comp = list(data["comparacion"].columns) + ["id_ejecucion"]
        upsert_simple(
            cur, "comparacion_identidad", data["comparacion"], cols_comp,
            ["gtin14"], id_ejecucion,
        )

        ok = verificar(cur, data)
        if not ok:
            raise RuntimeError("VERIFY encontró diferencias CSV vs PostgreSQL")

        cerrar_ejecucion(
            cur, id_ejecucion, "ok",
            "Carga y VERIFY correctos", contadores,
        )
        conn.commit()
        decir("\nRESULTADO: carga verificada y confirmada (COMMIT).")
        decir(
            f"Filas cargadas/actualizadas: productos={contadores['productos']}, "
            f"incidencias={contadores['incidencias']}, "
            f"coincidencias_csv={contadores['coincidencias']}, "
            f"consultas={contadores['consultas']}"
        )
    except Exception as error:
        conn.rollback()
        decir(f"\nERROR: {error}")
        decir("Se hizo ROLLBACK. PostgreSQL no queda en un estado a medias.")
        # Intentar registrar fallo en ejecuciones en una transacción nueva
        try:
            cur2 = conn.cursor()
            if id_ejecucion is not None:
                cerrar_ejecucion(
                    cur2, id_ejecucion, "error", str(error), contadores,
                )
                conn.commit()
        except Exception:
            conn.rollback()
        sys.exit(3)
    finally:
        conn.close()


def probar_conexion():
    """Solo comprueba PostgreSQL; no crea tablas ni carga datos."""
    cargar_dotenv()
    host = os.environ.get("PGHOST", "localhost")
    port = os.environ.get("PGPORT", "5432")
    dbname = os.environ.get("PGDATABASE", "")
    user = os.environ.get("PGUSER", "")
    print("Probando conexión a PostgreSQL...")
    print(f"  host={host}  port={port}  database={dbname}  user={user}")
    print("  password=(oculta)")
    try:
        conn = conectar()
    except Exception as error:
        print(f"ERROR de conexión: {error}")
        sys.exit(2)
    try:
        cur = conn.cursor()
        cur.execute("SELECT current_database();")
        base_actual = cur.fetchone()[0]
        cur.execute("SELECT current_user, version();")
        usuario, version = cur.fetchone()
        cur.close()
    finally:
        conn.close()
    print(f"current_database() = {base_actual}")
    print(f"current_user      = {usuario}")
    print(f"version           = {version.split(',')[0]}")
    if base_actual != "tfm_alimentos":
        print(
            "AVISO: se esperaba la base 'tfm_alimentos', "
            f"pero la conexión usó '{base_actual}'."
        )
        sys.exit(3)
    print("OK: Python se conecta correctamente a tfm_alimentos.")


def trocear_sql(texto):
    partes = []
    actual = []
    for linea in texto.splitlines():
        if linea.strip().startswith("--"):
            continue
        actual.append(linea)
        if linea.rstrip().endswith(";"):
            bloque = "\n".join(actual).strip()
            if bloque:
                partes.append(bloque)
            actual = []
    resto = "\n".join(actual).strip()
    if resto:
        partes.append(resto)
    return partes


def aplicar_vistas():
    """Aplica sql/02_crear_vistas.sql y muestra comprobaciones. No carga CSV."""
    cargar_dotenv()
    ruta_vistas = RAIZ / "sql" / "02_crear_vistas.sql"
    sql = ruta_vistas.read_text(encoding="utf-8")
    sentencias = trocear_sql(sql)
    conn = conectar()
    cur = conn.cursor()
    try:
        print(f"Aplicando {len(sentencias)} sentencias de {ruta_vistas.name}...")
        for sentencia in sentencias:
            cur.execute(sentencia)
        conn.commit()
        print("Vistas creadas/actualizadas.")
        cur.execute("SELECT COUNT(*) FROM v_incidencias_detalle")
        n_det = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM incidencias")
        n_inc = cur.fetchone()[0]
        print(
            f"Anti-duplicado JOIN: incidencias={n_inc} | "
            f"v_incidencias_detalle={n_det} -> "
            f"{'OK' if n_det == n_inc else 'FALLA'}"
        )
        cur.execute("SELECT * FROM v_resumen_calidad_general")
        cols = [d[0] for d in cur.description]
        fila = cur.fetchone()
        print("v_resumen_calidad_general:")
        for c, v in zip(cols, fila):
            print(f"  {c}: {v}")
    except Exception as error:
        conn.rollback()
        print("ERROR:", error)
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        main()
    elif args[0] in ("-h", "--help", "help"):
        print("Uso: python src/cargar_postgresql.py [probar|vistas|cargar]")
    elif args[0] == "probar":
        probar_conexion()
    elif args[0] == "vistas":
        aplicar_vistas()
    elif args[0] == "cargar":
        main()
    else:
        print(f"Modo desconocido: {args[0]}")
        sys.exit(1)
