"""
Aplica sql/02_crear_vistas.sql y muestra comprobaciones VERIFY de las vistas.

No modifica datos de tablas. No carga CSV.

Ejecutar:
    python src/aplicar_vistas.py
"""

import os
import sys
from pathlib import Path

import psycopg2

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"
RUTA_SQL = RAIZ / "sql" / "02_crear_vistas.sql"


def cargar_dotenv():
    if not RUTA_ENV.exists():
        print("Falta .env")
        sys.exit(1)
    for linea in RUTA_ENV.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave and clave not in os.environ:
            os.environ[clave] = valor


def conectar():
    return psycopg2.connect(
        host=os.environ.get("PGHOST", "localhost"),
        port=os.environ.get("PGPORT", "5432"),
        dbname=os.environ["PGDATABASE"],
        user=os.environ["PGUSER"],
        password=os.environ.get("PGPASSWORD", ""),
    )


def trocear_sql(texto):
    """Parte el script en sentencias (simple, sin procedimientos)."""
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


def main():
    cargar_dotenv()
    sql = RUTA_SQL.read_text(encoding="utf-8")
    sentencias = trocear_sql(sql)

    conn = conectar()
    cur = conn.cursor()
    try:
        print(f"Aplicando {len(sentencias)} sentencias de {RUTA_SQL.name}...")
        for sentencia in sentencias:
            cur.execute(sentencia)
        conn.commit()
        print("Vistas creadas/actualizadas.\n")

        print("== Vistas en public ==")
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.views
            WHERE table_schema = 'public'
            ORDER BY table_name
            """
        )
        for (nombre,) in cur.fetchall():
            print(" ", nombre)

        print("\n== v_resumen_calidad_general ==")
        cur.execute("SELECT * FROM v_resumen_calidad_general")
        cols = [d[0] for d in cur.description]
        fila = cur.fetchone()
        for c, v in zip(cols, fila):
            print(f"  {c}: {v}")

        print("\n== v_calidad_por_fuente ==")
        cur.execute("SELECT * FROM v_calidad_por_fuente ORDER BY fuente")
        for row in cur.fetchall():
            print(" ", row)

        print("\n== conteos detalle / energia ==")
        cur.execute("SELECT COUNT(*) FROM v_incidencias_detalle")
        print("  v_incidencias_detalle:", cur.fetchone()[0])
        cur.execute("SELECT COUNT(*) FROM v_alertas_energia")
        print("  v_alertas_energia:", cur.fetchone()[0])
        cur.execute(
            """
            SELECT gravedad, COUNT(*)
            FROM v_alertas_energia
            GROUP BY gravedad
            ORDER BY COUNT(*) DESC
            """
        )
        for row in cur.fetchall():
            print("   ", row)

        print("\n== v_identidad_resumen ==")
        cur.execute("SELECT * FROM v_identidad_resumen ORDER BY n_productos DESC")
        for row in cur.fetchall():
            print(" ", row)

        print("\n== v_cobertura_consultas_resumen ==")
        cur.execute("SELECT * FROM v_cobertura_consultas_resumen")
        cols = [d[0] for d in cur.description]
        fila = cur.fetchone()
        for c, v in zip(cols, fila):
            print(f"  {c}: {v}")

        print("\n== v_cobertura_consultas_gtin ==")
        cur.execute(
            "SELECT * FROM v_cobertura_consultas_gtin ORDER BY resultado, origen_registro"
        )
        for row in cur.fetchall():
            print(" ", row)

        print("\n== v_historial_ejecuciones ==")
        cur.execute(
            """
            SELECT id_ejecucion, estado, filas_productos, filas_incidencias,
                   filas_consultas, conflictos_en_ejecucion
            FROM v_historial_ejecuciones
            ORDER BY id_ejecucion
            """
        )
        for row in cur.fetchall():
            print(" ", row)

        # Comprobación anti-duplicado en el JOIN
        cur.execute(
            """
            SELECT COUNT(*) FROM v_incidencias_detalle
            """
        )
        n_det = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM incidencias")
        n_inc = cur.fetchone()[0]
        print(
            f"\nAnti-duplicado JOIN: incidencias={n_inc} | "
            f"v_incidencias_detalle={n_det} -> "
            f"{'OK' if n_det == n_inc else 'FALLA'}"
        )
    except Exception as error:
        conn.rollback()
        print("ERROR:", error)
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
