"""
Prueba de conexión a PostgreSQL (sin crear tablas ni cargar datos).

Lee las credenciales del archivo .env y ejecuta:
    SELECT current_database();

Ejecutar:
    python src/probar_conexion.py
"""

import os
import sys
from pathlib import Path

import psycopg2

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"


def cargar_dotenv():
    """Carga variables del .env sin mostrar secretos."""
    if not RUTA_ENV.exists():
        print("No se encontró el archivo .env en la raíz del proyecto.")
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
    """Abre la conexión usando PG* o DATABASE_URL."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return psycopg2.connect(url)

    host = os.environ.get("PGHOST", "localhost")
    port = os.environ.get("PGPORT", "5432")
    dbname = os.environ.get("PGDATABASE", "").strip()
    user = os.environ.get("PGUSER", "").strip()
    password = os.environ.get("PGPASSWORD", "")

    if not dbname or not user:
        raise RuntimeError("Faltan PGDATABASE o PGUSER en el archivo .env")

    return psycopg2.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
    )


def main():
    cargar_dotenv()

    # Mostrar solo datos no secretos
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
        print("Revisa PGDATABASE (o DATABASE_URL) en el archivo .env.")
        sys.exit(3)

    print("OK: Python se conecta correctamente a tfm_alimentos.")


if __name__ == "__main__":
    main()
