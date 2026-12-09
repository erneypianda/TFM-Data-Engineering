# TFM Data Engineering: calidad de fichas alimentarias

Pipeline ETL que **extrae** productos de USDA FoodData Central y Open Food Facts,
los **normaliza** a un esquema común y **detecta problemas de calidad** en sus fichas.
Incluye estudio de coincidencias por GTIN, carga en PostgreSQL y Neo4j, y conexión a Power BI.

Cada fuente se analiza **por separado**. Este proyecto **no fusiona** productos entre fuentes.

**Informe de avances:** [`docs/04_segundo_informe_avances.md`](docs/04_segundo_informe_avances.md).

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

## Estado actual (verificado 2026-12-09)

| Métrica | Valor |
|---|---:|
| Productos USDA / OFF / total | 1.680 / 1.020 / **2.700** |
| Incidencias (productos afectados) | **680** (593) |
| Alertas kJ/kcal | **269** = 23 + 126 + 120 |
| Consultas GTIN / encontrados / no | **1.617** / **1.409** / 208 |
| Identidades compatible / dudosa / incompatible | **1.321** / **77** / **11** |
| Coincidencias solo entre CSV locales | **2** (incluidas en las 1.409) |
| Muestra validación manual | **40** (valoraciones humanas pendientes) |

El **87,1 %** es cobertura **solo de esta muestra USDA**, no de toda USDA.

## Estructura

```
TFM-Data-Engineering/
├── src/                      # 7 scripts activos
├── data/raw/                 # usda_1000.csv, openfoodfacts_1000.csv
├── data/processed/           # 4 CSV de calidad/validación
│   └── estudio_fuentes/      # 3 CSV del estudio (+ .csv.gz local)
├── sql/  cypher/  docs/  powerbi/  archive/
├── .env.example  requirements.txt  README.md
```

### Scripts (`src/`)

| Script | Modos |
|---|---|
| `extraer_datos.py` | `usda` \| `off` \| `ambos` |
| `analizar_calidad.py` | (pipeline de calidad) |
| `verificar_reglas.py` | pruebas ligeras de reglas |
| `estudiar_fuentes.py` | `resumen` (ligero) \| `estudio` (costoso) |
| `validacion_manual.py` | `preparar` \| `enriquecer` \| `todo` |
| `cargar_postgresql.py` | `probar` \| `vistas` \| `cargar` |
| `cargar_neo4j.py` | `probar` \| `cargar` |

Comprobar conexión **no** lanza una carga. El resumen **no** relanza el estudio B.

### CSV procesados activos (7)

| Archivo | Rol |
|---|---|
| `productos_normalizados.csv` | Productos + estado calidad |
| `incidencias_calidad.csv` | 680 alertas |
| `resumen_calidad.csv` | Conteos por regla |
| `validacion_manual.csv` | **Fuente única** de las 40 alertas (campos + fórmulas + valoración) |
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
| [`04_segundo_informe_avances.md`](docs/04_segundo_informe_avances.md) | Informe para el tutor |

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
```

## Seguridad GitHub

`.gitignore` excluye: `.env`, `.venv/`, `__pycache__/`, `.vscode/`, `*.csv.gz`, `*.pbix`.

## Licencias y atribución de datos

- **USDA FoodData Central:** dominio público ([CC0 1.0](https://fdc.nal.usda.gov/data-documentation.html)).
- **Open Food Facts:** datos bajo [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/); al reutilizar o redistribuir, citar *© Open Food Facts contributors* y respetar share-alike.
- Este repositorio publica **muestras y resultados de análisis** del TFM, no un volcado completo de ninguna de las dos bases.
