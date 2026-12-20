# Arquitectura técnica: PostgreSQL, Neo4j y Power BI

Documento único de persistencia y visualización. **No** se fusionan fichas USDA y OFF.

Scripts: `src/cargar_postgresql.py`, `src/cargar_postgresql.py vistas`, `src/cargar_neo4j.py`,
`src/cargar_postgresql.py probar`, `src/cargar_neo4j.py probar`, `src/cargar_neo4j.py enriquecer`.
SQL: `sql/01_crear_tablas.sql`, `sql/02_crear_vistas.sql`.
Cypher: `cypher/01_restricciones.cypher`, `cypher/02_consultas_ejemplo.cypher`.

---

## 1. PostgreSQL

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
cd ruta\al\proyecto   # carpeta TFM-Data-Engineering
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
python src/cargar_postgresql.py probar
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

---

## 2. Vistas SQL (KPI / dashboards)

Archivo SQL: `sql/02_crear_vistas.sql`  
Aplicación: `python src/cargar_postgresql.py vistas`

Las vistas **no modifican** tablas ni reglas de calidad.  
**No fusionan** productos USDA y OFF.  
Las vistas no marcan las alertas como confirmadas. La revisión de las 40 alertas está en `data/processed/validacion_manual.csv` y en `docs/02`.

## Tablas base (9)

| Tabla | Rol |
|---|---|
| `productos_usda_raw` / `productos_off_raw` | Origen |
| `productos` | Normalizados; PK `(fuente, id_fuente)` |
| `incidencias` | Alertas; FK a `productos` |
| `coincidencias_csv` | Análisis A |
| `consultas_gtin` | Análisis B |
| `comparacion_identidad` | Identidad comercial |
| `ejecuciones` / `carga_conflictos` | Historial de LOAD |

## Vistas creadas

| Vista | Qué muestra | Uso futuro |
|---|---|---|
| `v_resumen_calidad_general` | KPI globales (2700 productos, 680 incidencias, 1409/208, identidades…) | Power BI tarjeta resumen; Streamlit home |
| `v_calidad_por_fuente` | Productos e incidencias por USDA / OFF y estado | Gráficos de barras por fuente |
| `v_incidencias_detalle` | Cada incidencia + campos del producto (JOIN 1:1) | Tabla filtrable; export a Excel/Power BI |
| `v_alertas_energia` | Solo reglas energéticas + `gravedad` | Panel kcal/kJ; priorizar revisión |
| `v_identidad_comercial` | Detalle compatible / dudosa / incompatible | Exploración caso a caso (sin fusionar) |
| `v_identidad_resumen` | Conteos y % por clase | Donut / KPI identidad |
| `v_cobertura_consultas_gtin` | Conteos por `resultado` × `origen_registro` | Desglose API vs exportación |
| `v_cobertura_consultas_resumen` | 1617 / 1409 / 208 y % sobre la muestra | KPI cobertura GTIN (no poblacional) |
| `v_historial_ejecuciones` | Cargas, filas y conflictos | Monitorización del pipeline |

## JOIN sin duplicar productos

`v_incidencias_detalle` y `v_alertas_energia` unen así:

```sql
incidencias i
INNER JOIN productos p
  ON i.fuente = p.fuente
 AND i.id_fuente = p.id_fuente
```

Una incidencia apunta a **una** ficha. El número de filas de `v_incidencias_detalle` debe igualar a `incidencias` (680).

## Indicadores que deben cuadrar

| Indicador | Valor esperado |
|---|---:|
| Productos | 2700 |
| USDA / OFF | 1680 / 1020 |
| Incidencias | 680 |
| Productos afectados | 593 |
| Alertas `kj_kcal_*` | 269 |
| Consultas GTIN | 1617 |
| Encontrados / no | 1409 / 208 |
| Identidades | 1321 / 77 / 11 |
| Coincidencias CSV | 2 |

El % de encontrados (~87,1 %) es **solo sobre esta muestra USDA**, no sobre toda USDA.

### Uso previsto con Power BI

1. Conectar a `tfm_alimentos`.
2. Importar las vistas (no hace falta modelar todo el esquema).
3. Usar `v_resumen_calidad_general` y `v_calidad_por_fuente` en la portada.
4. Usar `v_incidencias_detalle` / `v_alertas_energia` en páginas de detalle con filtros.

### Streamlit (fase posterior, fuera de esta entrega)

Consultas `SELECT * FROM v_...` con `psycopg2` + `pandas` para KPIs y tablas interactivas.

### Relación con Neo4j

Estas vistas no construyen el grafo. Sirven para **seleccionar** nodos/relaciones a exportar (p. ej. identidades incompatibles) sin tocar el modelo relacional.

---

## 3. Modelo Neo4j

Estado tras la carga (`src/cargar_neo4j.py`):

- Conexión OK
- Base `neo4j` en instancia local `tfm_alimentos`
- Carga verificada: 2700 Producto, 2 Fuente, 680 Incidencia, 1409 identidades
- Ampliación verificada el 18/12/2026 y recuentos releídos el 20/12/2026: 8351 `Ingrediente`, 618 `Categoria`, 44158 `CONTIENE`, 3511 `CLASIFICADO_EN`
- Se conservan 2409 `IngredienteTexto`. Producto sigue en 2700 e Incidencia en 680
- Detalle de ejecución: sección 4 de este documento

PostgreSQL aporta las fuentes de verdad: tablas + vistas (`v_identidad_comercial`, `v_incidencias_detalle`, etc.).

---

## Análisis de las 1.409 comparaciones (evidencia)

Campo `origen_coincidencia` en `comparacion_identidad`:

| Origen | n | Significado |
|---|---:|---|
| `interseccion_csv` | **2** | El GTIN está en **ambos** CSV locales → hay ficha USDA y ficha OFF en `productos` |
| `consulta_api_off` | **1.407** | GTIN USDA local encontrado en OFF vía estudio B (API o exportación). **No** implica ficha OFF en la muestra `productos` |

Cruce con `productos` (misma `codigo_gtin14` en USDA y OFF):

| Situación | n |
|---|---:|
| Ambas fichas locales en `productos` | **2** |
| Solo ficha USDA local; OFF viene del estudio de coincidencias | **1.407** |

Canal real del detalle OFF (`origen_registro` en `consultas_gtin`, unido por GTIN):

| `origen_registro` | n entre las 1.409 |
|---|---:|
| `exportacion_csv` | 800 |
| `api_producto` | 609 |

(Las 2 de intersección CSV también aparecen como `encontrado` en consultas; su OFF **local** está en `productos`, además del detalle del estudio.)

**Conclusión para el grafo:** no inventar un nodo `Producto` OFF completo si solo existe el detalle del estudio. Usar nodos distintos o propiedades de procedencia (`origen_registro` / `origen_coincidencia`).

---

## Principios del modelo

1. **Una ficha = un nodo Producto**, clave `(fuente, id_fuente)`.
2. **Compartir GTIN no fusiona** nodos Producto.
3. El GTIN es un nodo puente `Gtin`.
4. Las identidades comerciales son **relaciones** entre fichas (o entre Producto USDA y un nodo de evidencia OFF), nunca un merge.
5. No crear ingredientes/marcas inventados: solo si el campo no está vacío.

---

## Nodos propuestos

| Etiqueta | Clave / propiedades mínimas | Origen de datos |
|---|---|---|
| `Fuente` | `nombre` (`USDA` / `OpenFoodFacts`) | `productos.fuente` |
| `Producto` | `fuente`, `id_fuente`, `codigo_barras`, `nombre`, `estado_calidad`, … | `productos` (+ raw si se necesita) |
| `Gtin` | `gtin14` | `productos.codigo_gtin14` / estudio |
| `Marca` | `nombre` | `productos.marca` si no vacío |
| `IngredienteTexto` | hash o texto | solo si `ingredientes` no vacío (texto completo de la ficha) |
| `Ingrediente` | `nombre` en minúsculas | cada trozo de la lista, compartido entre productos |
| `Categoria` | `nombre` en minúsculas | USDA: `categoria`. OFF: cada nivel de `categorias_todas` |
| `Incidencia` | `incidencia_uid`, `regla`, `tipo`, `campo`, `valor_observado` | `incidencias` |
| `EvidenciaOff` | `gtin14`, `origen_registro`, campos OFF del estudio | `consultas_gtin` / comparación (para los 1.407 sin ficha OFF local) |
| `ClaseIdentidad` | `nombre` (`compatible` / `dudosa` / `incompatible`) | opcional, o solo como tipo de relación |

---

## Relaciones propuestas

| Relación | De → A | Nota |
|---|---|---|
| `PERTENECE_A` | `Producto` → `Fuente` | Procedencia |
| `IDENTIFICADO_POR` | `Producto` → `Gtin` | Puede haber 2 productos (USDA y OFF) al mismo `Gtin` |
| `TIENE_MARCA` | `Producto` → `Marca` | Si marca no vacía |
| `DECLARA_INGREDIENTES` | `Producto` → `IngredienteTexto` | Texto tal cual; no descomponer sin regla explícita |
| `CONTIENE` | `Producto` → `Ingrediente` | Un ingrediente de la lista. `orden` es su posición |
| `CLASIFICADO_EN` | `Producto` → `Categoria` | Categoría alimentaria compartida |
| `TIENE_INCIDENCIA` | `Producto` → `Incidencia` | JOIN `(fuente, id_fuente)` |
| `EVIDENCIA_OFF_PARA` | `EvidenciaOff` → `Gtin` | Detalle OFF del estudio B |
| `IDENTIDAD_COMPATIBLE` | `Producto(USDA)` → `Producto(OFF)` **o** → `EvidenciaOff` | Solo si existe el par en `comparacion_identidad` |
| `IDENTIDAD_DUDOSA` | igual | |
| `IDENTIDAD_INCOMPATIBLE` | igual | |

Para las **2** coincidencias con ambas fichas locales: relación entre dos nodos `Producto`.  
Para las **1.407** restantes: relación `Producto(USDA)` → `EvidenciaOff` (no inventar `Producto` OFF).

---

## Qué NO hacer en la carga futura

- No fusionar por GTIN.
- No crear nodos OFF “completos” sin fila en `productos` / raw.
- No inventar ingredientes que no estén en la lista de la ficha.
- La separación de `Ingrediente` no corta por comas dentro de `()`, `[]` o `{}`.
- No marcar incidencias como confirmadas automáticamente.
- No borrar el grafo de producción sin backup.

---

## Orden sugerido de carga (fase siguiente)

1. `Fuente`, `Gtin`, `Producto` (desde PostgreSQL `productos`).
2. `Marca` / `IngredienteTexto` solo con valores no vacíos.
3. `Incidencia` + `TIENE_INCIDENCIA`.
4. `EvidenciaOff` desde consultas/comparación para GTIN sin OFF local.
5. Relaciones de identidad según `clase_identidad` y disponibilidad de ficha OFF.
6. `Ingrediente` + `CONTIENE` y `Categoria` + `CLASIFICADO_EN`, sin borrar `IngredienteTexto`.

Script de carga: `src/cargar_neo4j.py` (implementado y verificado).
La ampliación se ejecuta con `python src/cargar_neo4j.py enriquecer` o dentro de `cargar`.

---

## 4. Carga Neo4j y VERIFY

## Ejecutar la carga

```powershell
cd ruta\al\proyecto   # carpeta TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
python src/cargar_neo4j.py
# Segunda vez (idempotencia):
python src/cargar_neo4j.py
python src/cargar_neo4j.py enriquecer
# Segunda vez de la ampliación:
python src/cargar_neo4j.py enriquecer
```

No modifica PostgreSQL ni los CSV. No imprime contraseñas.

## Resultado de la ampliación (18/12/2026, releído el 20/12/2026)

La primera y la segunda ejecución de `enriquecer` dejaron los mismos recuentos.

| Elemento | Cantidad |
|---|---:|
| Producto | 2.700 |
| Incidencia | 680 |
| IngredienteTexto | 2.409 |
| Ingrediente | 8.351 |
| Categoria | 618 |
| CONTIENE | 44.158 |
| CLASIFICADO_EN | 3.511 |
| Nodos totales | 20.145 |
| Relaciones totales | 61.705 |

Ejemplos reales de las consultas de `cypher/02_consultas_ejemplo.cypher`:

- Ingredientes en más productos: SALT 1.227, SUGAR 1.130, WATER 917.
- SALT aparece en las dos fuentes: Open Food Facts 315 productos y 112 incidencias; USDA 912 productos y 105 incidencias.
- USDA `1996127`, YOGURT RAISINS, queda en 10 ingredientes sueltos: YOGURT COATING, SUGAR, PARTIALLY HYDROGENATED PALM KERNEL OIL, TITANIUM DIOXIDE, SALT, PURE VANILLA, NONFAT YOGURT, NONFAT DRY MILK YOGURT CULTURE, SOY LECITHIN, RAISINS.

## Archivos

| Archivo | Uso |
|---|---|
| `src/cargar_neo4j.py` | Carga + VERIFY + ampliación `enriquecer` |
| `cypher/01_restricciones.cypher` | Constraints / índices |
| `cypher/02_consultas_ejemplo.cypher` | Consultas para Neo4j Browser |
| Este documento §3 | Modelo conceptual |

## Cómo usar las consultas en Neo4j Desktop

1. Abre la instancia `tfm_alimentos` → Open Neo4j Browser.
2. Abre `cypher/02_consultas_ejemplo.cypher`.
3. Copia **un bloque** cada vez (desde el comentario hasta el `;`) y ejecútalo.

## Identidades

- **2** relaciones `Producto(USDA) → Producto(OFF)` (`interseccion_csv`)
- **1.407** relaciones `Producto(USDA) → EvidenciaOff` (`consulta_api_off`)
- Tipos: `IDENTIDAD_COMPATIBLE` / `DUDOSA` / `INCOMPATIBLE` (1321 / 77 / 11)

---

## 5. Power BI

| Aspecto | Estado |
|---|---|
| Conexión a PostgreSQL `tfm_alimentos` | Comprobada por el estudiante |
| Dashboard inicial | 4 tarjetas + primeras gráficas |
| Archivo local | `powerbi/alimentos.pbix` (**no** se publica en GitHub) |
| Vistas recomendadas | `v_resumen_calidad_general`, `v_calidad_por_fuente`, `v_incidencias_detalle`, `v_alertas_energia`, `v_identidad_resumen`, `v_cobertura_consultas_resumen`, `v_historial_ejecuciones` |
| Verificación formal de cada visual vs VERIFY SQL | Pendiente / parcial |

El `.pbix` puede cachear credenciales: permanece solo en disco local (`.gitignore`: `*.pbix`).

---

## 6. Airflow y tercer proveedor

El DAG `tfm_calidad_pipeline` está en `airflow/`. Orquesta los scripts existentes con Docker Compose. La ejecución `manual_primera_20261210` del 10/12/2026 terminó las 9 tareas en SUCCESS y conservó 2.700 productos y 680 incidencias. Los logs quedan en `airflow/logs/` y no se publican. El detalle de arranque está en el `README.md`.

La simulación de un tercer proveedor **no está hecha**. No hay dataset, extracción, carga ni reglas de una tercera fuente. El modelo `(fuente, id_fuente)` permitiría añadirla más adelante sin fusionar productos.
