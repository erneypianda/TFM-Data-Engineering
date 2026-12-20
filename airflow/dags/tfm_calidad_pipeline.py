"""
DAG didáctico del TFM: orquesta los scripts existentes sin reescribir reglas.

- No descarga productos (extraer_datos).
- No lanza el estudio costoso de GTIN (estudiar_fuentes estudio).
- No regenera la muestra de validación manual (validacion_manual preparar).

El DAG nace PAUSADO. No lo actives hasta comprobar conexiones.
"""

from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

# Carpeta del TFM montada por docker-compose
PROYECTO = "/opt/airflow/project"

# Prefijo común: entrar al proyecto y usar su código
CD = f"cd {PROYECTO}"


def bash_tfm(comando: str) -> str:
    """Ejecuta un comando en el proyecto; cualquier exit != 0 falla la tarea en Airflow."""
    return f"set -euo pipefail; {CD} && {comando}"


with DAG(
    dag_id="tfm_calidad_pipeline",
    description="Pipeline de calidad TFM (CSV -> calidad -> PostgreSQL -> Neo4j)",
    start_date=datetime(2026, 1, 1),
    schedule=None,  # solo ejecución manual
    catchup=False,
    is_paused_upon_creation=True,
    tags=["tfm", "calidad", "etl"],
) as dag:

    # --- Comprobaciones ligeras (seguras: no escriben en las BD del TFM) ---
    verificar_csv_entrada = BashOperator(
        task_id="verificar_csv_entrada",
        bash_command=bash_tfm(
            "test -f data/raw/usda_1000.csv "
            "&& test -f data/raw/openfoodfacts_1000.csv "
            "&& echo 'CSV de entrada OK'"
        ),
    )

    comprobar_postgres = BashOperator(
        task_id="comprobar_postgres",
        bash_command=bash_tfm("python src/cargar_postgresql.py probar"),
    )

    comprobar_neo4j = BashOperator(
        task_id="comprobar_neo4j",
        bash_command=bash_tfm("python src/cargar_neo4j.py probar"),
    )

    # --- Pipeline (no ejecutar todavía en producción local del TFM) ---
    analizar_calidad = BashOperator(
        task_id="analizar_calidad",
        bash_command=bash_tfm("python src/analizar_calidad.py"),
    )

    verificar_reglas = BashOperator(
        task_id="verificar_reglas",
        bash_command=bash_tfm("python src/verificar_reglas.py"),
    )

    cargar_postgresql = BashOperator(
        task_id="cargar_postgresql",
        bash_command=bash_tfm("python src/cargar_postgresql.py cargar"),
    )

    aplicar_vistas = BashOperator(
        task_id="aplicar_vistas",
        bash_command=bash_tfm("python src/cargar_postgresql.py vistas"),
    )

    cargar_neo4j = BashOperator(
        task_id="cargar_neo4j",
        bash_command=bash_tfm("python src/cargar_neo4j.py cargar"),
    )

    verificar_resultados = BashOperator(
        task_id="verificar_resultados",
        bash_command=bash_tfm("python src/estudiar_fuentes.py resumen"),
    )

    # Dependencias
    (
        verificar_csv_entrada
        >> comprobar_postgres
        >> comprobar_neo4j
        >> analizar_calidad
        >> verificar_reglas
        >> cargar_postgresql
        >> aplicar_vistas
        >> cargar_neo4j
        >> verificar_resultados
    )
