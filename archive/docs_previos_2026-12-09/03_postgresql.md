# PostgreSQL en el TFM (Windows / PowerShell)

## Modelo de tablas

| Tabla | Contenido | Clave |
|---|---|---|
| `ejecuciones` | Cada vez que corre el cargador | `id_ejecucion` |
| `productos_usda_raw` | CSV original USDA | `id_fuente` |
| `productos_off_raw` | CSV original Open Food Facts | `id_fuente` |
| `productos` | Normalizados + estado de calidad | `(fuente, id_fuente)` |
| `incidencias` | Alertas de `analizar_calidad.py` | `incidencia_uid` |
| `coincidencias_csv` | Análisis A (2 GTIN entre CSV) | `gtin14` |
| `consultas_gtin` | Análisis B (1.617 consultas) | `gtin14` |
| `comparacion_identidad` | Compatible / dudosa / incompatible | `gtin14` |
| `carga_conflictos` | Choques al re-cargar con datos distintos | `id_conflicto` |

USDA y OFF **no se fusionan**: aunque compartan GTIN, hay dos filas en `productos` (y sus orígenes en tablas raw distintas).

## 1. Instalar dependencias

En PowerShell, desde la carpeta del proyecto:

```powershell
cd C:\Users\G6143\Desktop\TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Se usa `psycopg2-binary` (no hace falta compilar).

## 2. Configurar credenciales (sin subirlas a GitHub)

1. Copia `.env.example` a `.env` (si aún no existe).
2. Añade (ejemplo):

```env
PGHOST=localhost
PGPORT=5432
PGDATABASE=tfm_alimentos
PGUSER=postgres
PGPASSWORD=tu_password_aqui
```

Alternativa:

```env
DATABASE_URL=postgresql://postgres:tu_password_aqui@localhost:5432/tfm_alimentos
```

`.env` está en `.gitignore`. **No** pongas la contraseña en el código.

Antes del LOAD conviene probar:

```powershell
python src/probar_conexion.py
```

## 3. Crear la base de datos vacía

Con `psql` (ajusta el usuario):

```powershell
psql -U postgres -c "CREATE DATABASE tfm_alimentos;"
```

O desde pgAdmin: Create → Database → nombre `tfm_alimentos`.

## 4. Crear tablas y cargar datos

```powershell
python src/cargar_postgresql.py
```

El script:

1. Audita columnas e IDs de los CSV.
2. Ejecuta `sql/01_crear_tablas.sql`.
3. Hace UPSERT de raw, productos, incidencias y coincidencias.
4. Registra conflictos de contenido en `carga_conflictos` (no los ignora en silencio).
5. Corre **VERIFY** (conteos CSV vs PostgreSQL + FK).
6. Hace **COMMIT** si todo va bien, o **ROLLBACK** si falla.

Vuelve a ejecutar el mismo comando: no deben duplicarse productos, incidencias ni coincidencias.

## 5. Comprobar resultados en psql

```powershell
psql -U postgres -d tfm_data_engineering
```

Consultas útiles:

```sql
SELECT fuente, COUNT(*) FROM productos GROUP BY fuente;
SELECT COUNT(*) FROM incidencias;
SELECT resultado, COUNT(*) FROM consultas_gtin GROUP BY resultado;
SELECT clase_identidad, COUNT(*) FROM comparacion_identidad GROUP BY clase_identidad;
SELECT COUNT(*) FROM coincidencias_csv;

-- Incidencias huérfanas (debe ser 0)
SELECT COUNT(*)
FROM incidencias i
LEFT JOIN productos p ON i.fuente = p.fuente AND i.id_fuente = p.id_fuente
WHERE p.id_fuente IS NULL;

SELECT * FROM ejecuciones ORDER BY id_ejecucion DESC LIMIT 5;
SELECT COUNT(*) FROM carga_conflictos;
```

Valores esperados (muestra actual del TFM):

| Tabla / métrica | Esperado |
|---|---:|
| `productos` USDA | 1680 |
| `productos` OpenFoodFacts | 1020 |
| `productos` total | 2700 |
| `incidencias` | 680 |
| productos afectados | 593 |
| `consultas_gtin` | 1617 |
| encontrados / no_encontrados | 1409 / 208 |
| `comparacion_identidad` | 1409 |
| `coincidencias_csv` | 2 |

## Estado si no hay conexión

Si faltan credenciales o la contraseña es incorrecta, el script termina indicando que **PostgreSQL no está cargado ni verificado**. Los CSV y el resto del TFM no se modifican.
