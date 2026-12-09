"""
Prueba de conexión a Neo4j (sin crear nodos ni relaciones).

Lee NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD y NEO4J_DATABASE del .env.
No imprime la contraseña.

Ejecutar:
    python src/probar_conexion_neo4j.py
"""

import os
import sys
from pathlib import Path

from neo4j import GraphDatabase

RAIZ = Path(__file__).resolve().parent.parent
RUTA_ENV = RAIZ / ".env"


def cargar_dotenv():
    if not RUTA_ENV.exists():
        print("No se encontró el archivo .env")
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


def main():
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
        print("verify_connectivity: OK")

        with driver.session(database=database) as session:
            # Consulta sencilla de comprobación
            fila = session.run(
                "RETURN 'tfm_alimentos' AS proyecto, "
                "datetime() AS momento"
            ).single()
            print(f"Cypher RETURN: proyecto={fila['proyecto']} momento={fila['momento']}")

            nodos = session.run("MATCH (n) RETURN count(n) AS n").single()["n"]
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS n").single()["n"]
            print(f"Nodos actuales: {nodos}")
            print(f"Relaciones actuales: {rels}")

            etiquetas = session.run(
                """
                CALL db.labels() YIELD label
                RETURN collect(label) AS etiquetas
                """
            ).single()["etiquetas"]
            print(f"Etiquetas: {etiquetas if etiquetas else '(ninguna)'}")

        print("OK: Python se conecta correctamente a Neo4j.")
    except Exception as error:
        print(f"ERROR de conexión Neo4j: {error}")
        sys.exit(2)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
