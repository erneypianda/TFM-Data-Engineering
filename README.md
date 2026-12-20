# TFM Data Engineering: calidad de fichas alimentarias

Pipeline ETL que **extrae** productos de USDA FoodData Central y Open Food Facts,
los **normaliza** a un esquema común y **detecta problemas de calidad** en sus fichas.
Incluye estudio de coincidencias por GTIN, carga en PostgreSQL y Neo4j, y conexión a Power BI.

Cada fuente se analiza **por separado**. Este proyecto **no fusiona** productos entre fuentes.

**Informe del segundo avance:** [`docs/04_segundo_informe_avances.md`](docs/04_segundo_informe_avances.md).
Ese informe describe el estado del 09/12/2026. El estado actual está en esta página,
en [`docs/02_reglas_y_validacion_calidad.md`](docs/02_reglas_y_validacion_calidad.md) y
en [`docs/03_arquitectura_tecnica.md`](docs/03_arquitectura_tecnica.md).

## Visión del pipeline

```mermaid
flowchart LR
  A[USDA API / OFF API] --> B[data/raw CSV]
  B --> C[analizar_calidad.py]
  C --> D[data/processed]
  D --> E[estudiar_fuentes.py]
  D --> F[PostgreSQL]
  F --> G[Neo4j]
  F --> H[Power BI]
  D --> I[validacion_manual.py]
```

## Estado actual (verificado 2026-12-20)

| Métrica | Valor |
|---|---:|
| Productos USDA / OFF / total | 1.680 / 1.020 / **2.700** |
| Incidencias (productos afectados) | **680** (593) |
| Alertas kJ/kcal | **269** = 23 + 126 + 120 |
| Consultas GTIN / encontrados / no | **1.617** / **1.409** / 208 |
| Identidades compatible / dudosa / incompatible | **1.321** / **77** / **11** |
| Coincidencias solo entre CSV locales | **2** (incluidas en las 1.409) |
| Muestra validación manual | **40**: 30 correcta, 10 indeterminada, 0 falso positivo |
| Muestra sin alertas | **20** (10 USDA + 10 Open Food Facts) |
| Neo4j Ingrediente / Categoria | **8.351** / **618** |
| Neo4j CONTIENE / CLASIFICADO_EN | **44.158** / **3.511** |
| DAG Airflow `tfm_calidad_pipeline` | 9 tareas en SUCCESS el 10/12/2026 |
| Simulación de un tercer proveedor | **Pendiente**. No hay dataset, carga ni reglas de una tercera fuente |

El **87,1 %** es cobertura **solo de esta muestra USDA**, no de toda USDA.

La revisión de productos sin alerta está en `docs/02`. El 20/12/2026 no se pudieron abrir las fichas USDA en FoodData Central; ese contraste queda limitado al CSV original. Ningún producto de la muestra de 20 está cerrado como falso negativo confirmado.

## Estructura

```
TFM-Data-Engineering/
├── src/                      # 7 scripts activos
├── data/raw/                 # usda_1000.csv, openfoodfacts_1000.csv
├── data/processed/           # CSV de calidad, validación y muestra sin alertas
│   └── estudio_fuentes/      # 3 CSV del estudio (+ .csv.gz local)
├── sql/  cypher/  docs/  powerbi/  archive/
├── airflow/                  # Docker Compose, DAG y ejemplo de entorno
├── .env.example  requirements.txt  README.md
```

### Scripts (`src/`)

| Script | Modos |
|---|---|
| `extraer_datos.py` | `usda` \| `off` \| `ambos` |
| `analizar_calidad.py` | (pipeline de calidad) |
| `verificar_reglas.py` | pruebas ligeras de reglas |
| `estudiar_fuentes.py` | `resumen` (ligero) \| `estudio` (costoso) |
| `validacion_manual.py` | `preparar` \| `enriquecer` \| `todo` \| `sin_alertas` |
| `cargar_postgresql.py` | `probar` \| `vistas` \| `cargar` |
| `cargar_neo4j.py` | `probar` \| `cargar` \| `enriquecer` |

Comprobar conexión **no** lanza una carga. El resumen **no** relanza el estudio B.

### CSV procesados activos

| Archivo | Rol |
|---|---|
| `productos_normalizados.csv` | Productos + estado calidad |
| `incidencias_calidad.csv` | 680 alertas |
| `resumen_calidad.csv` | Conteos por regla |
| `validacion_manual.csv` | **Fuente única** de las 40 alertas (campos + fórmulas + valoración) |
| `muestra_sin_alertas.csv` | 20 productos sin incidencias, para revisar posibles falsos negativos |
| `estudio_fuentes/coincidencias_gtin.csv` | Análisis A (2 GTIN) |
| `estudio_fuentes/resultados_consultas_gtin.csv` | Análisis B (1.617) |
| `estudio_fuentes/comparacion_productos_coincidentes.csv` | 1.409 identidades |

El export OFF `*.csv.gz` (~1,5 GB) permanece en disco y **fuera de Git**.

## Documentación (`docs/`)

| Doc | Contenido |
|---|---|
| [`01_estudio_fuentes.md`](docs/01_estudio_fuentes.md) | Muestras, 2 ⊂ 1.409, identidad |
| [`02_reglas_y_validacion_calidad.md`](docs/02_reglas_y_validacion_calidad.md) | Reglas, umbrales, tabla 40 |
| [`03_arquitectura_tecnica.md`](docs/03_arquitectura_tecnica.md) | PostgreSQL, Neo4j, Power BI |
| [`04_segundo_informe_avances.md`](docs/04_segundo_informe_avances.md) | Segundo informe (09/12/2026). No describe el tercer avance |

## Ejecución habitual (sin re-extraer)

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # solo la primera vez; editar secretos

python src/analizar_calidad.py
python src/verificar_reglas.py
python src/estudiar_fuentes.py resumen
python src/validacion_manual.py enriquecer
python src/cargar_postgresql.py probar
python src/cargar_postgresql.py cargar
python src/cargar_postgresql.py vistas
python src/cargar_neo4j.py probar
python src/cargar_neo4j.py cargar
python src/cargar_neo4j.py enriquecer
python src/validacion_manual.py sin_alertas
```

## Airflow con Docker

El DAG `tfm_calidad_pipeline` orquesta los scripts existentes. No descarga productos, no relanza el estudio GTIN y no regenera la muestra de validación. Nace pausado y `schedule=None`.

```powershell
cd airflow
copy env.example .env   # solo la primera vez; no subir este archivo
docker compose --env-file .env up -d
```

La interfaz queda en `http://127.0.0.1:8080`. PostgreSQL y Neo4j del TFM siguen en el host; el contenedor usa `host.docker.internal`.

Ejecución verificada: run `manual_primera_20261210`, 10/12/2026. Las 9 tareas terminaron en SUCCESS:

1. `verificar_csv_entrada`
2. `comprobar_postgres`
3. `comprobar_neo4j`
4. `analizar_calidad`
5. `verificar_reglas`
6. `cargar_postgresql`
7. `aplicar_vistas`
8. `cargar_neo4j`
9. `verificar_resultados`

Esa pasada conservó 2.700 productos y 680 incidencias. Los logs están solo en local (`airflow/logs/`) y no se publican. El 20/12/2026 Docker Desktop no estaba en marcha; no se relanzó el DAG para esta publicación.

## Tercer proveedor

La simulación de un tercer proveedor **no está hecha**. El modelo identifica cada ficha por `(fuente, id_fuente)`, así que una fuente nueva no obligaría a fusionar productos. Falta el dataset, la extracción, la carga y la comprobación de calidad de esa tercera fuente. Este avance no la presenta como terminada.

## Seguridad GitHub

`.gitignore` excluye: `.env`, `airflow/.env`, `.venv/`, `__pycache__/`, `.vscode/`, `*.csv.gz`, `*.pbix`, `airflow/logs/` y `data/backups/`.

## Licencias y atribución de datos

- **USDA FoodData Central:** dominio público ([CC0 1.0](https://fdc.nal.usda.gov/data-documentation.html)).
- **Open Food Facts:** datos bajo [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/); al reutilizar o redistribuir, citar *© Open Food Facts contributors* y respetar share-alike.
- Este repositorio publica **muestras y resultados de análisis** del TFM, no un volcado completo de ninguna de las dos bases.
