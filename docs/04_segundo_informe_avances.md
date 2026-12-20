# Segundo informe de avances — TFM Data Engineering

**Proyecto:** calidad y coincidencia de fichas alimentarias (USDA Branded Foods y Open Food Facts)  
**Fecha del informe:** 2026-12-09  
**Alcance:** documentar el estado del repositorio en esa fecha. **No** se inventan resultados ni se modifican datos.

Este archivo es el **segundo** informe. No describe el tercer avance. La validación de las 40 alertas, la muestra sin incidencias, el grafo ampliado y Airflow están en `README.md`, `docs/02_reglas_y_validacion_calidad.md` y `docs/03_arquitectura_tecnica.md`. La simulación de un tercer proveedor sigue pendiente.

### Cómo leer este informe

| Estado | Significado |
|---|---|
| **Implementado** | Existe en código, SQL, Cypher o CSV del proyecto |
| **Verificado** | Se midió/ejecutó con éxito (conteos, LOAD, VERIFY, pruebas) |
| **Pendiente** | Aún no hecho o no cerrado |

---

## Resumen ejecutivo

| Ámbito | Estado |
|---|---|
| Extracción muestras USDA / OFF | Implementado y verificado (CSV raw) |
| Análisis de calidad (680 / 593) | Implementado y verificado |
| Estudio coincidencias (2 + 1.409) | Implementado y verificado |
| Clasificación identidad 1321 / 77 / 11 | Implementado y verificado (automática por código) |
| Validación manual 40 alertas | Muestreo + tabla de revisión preparados; **pendiente** la valoración humana caso a caso |
| PostgreSQL `tfm_alimentos` | Implementado, cargado y verificado (idempotencia) |
| Vistas SQL | Implementado y verificado |
| Power BI → PostgreSQL | **Conectado** (declarado por el estudiante); dashboard inicial con 4 tarjetas y primeras gráficas |
| Neo4j | Implementado, cargado y verificado (idempotencia) |
| Git local | Implementado (commit inicial) |
| GitHub remoto / publicación | **Pendiente** (no hay `remote` configurado en este repo) |
| Streamlit / automatización avanzada | **Pendiente** (fuera de esta fase) |

Cifras clave **verificadas** en CSV (2026-12-09):

- Productos: **2.700** (USDA **1.680**, Open Food Facts **1.020**)
- Incidencias: **680** en **593** productos
- Alertas kJ/kcal: **269** = 23 + 126 + 120
- GTIN USDA válidos consultados: **1.617** → **1.409** encontrados / **208** no
- Identidades: **1.321** compatibles / **77** dudosas / **11** incompatibles
- Coincidencias solo entre CSV locales: **2** (incluidas dentro de las **1.409** comparaciones de identidad; no son un total aparte)

---

## 1. Metodología de selección y extracción de las muestras

### 1.1 Implementado

**USDA** (`src/extraer_datos.py (modo usda)`):

- API FoodData Central `foods/search`
- Solo `dataType=Branded`
- 28 términos alimentarios (yogurt, cheese, milk, …)
- Tope **60** productos por término; deduplicación por `fdcId` y código de barras
- Sin inventar valores vacíos

**Open Food Facts** (`src/extraer_datos.py (modo off)`):

- API search v2
- País: Estados Unidos
- Categorías por tags; orden por escaneos (`unique_scans_n`)
- Tope **60** por categoría; User-Agent identificativo; pausas ante límites

### 1.2 Verificado (resultado en disco)

| Archivo | Filas |
|---|---:|
| `data/raw/usda_1000.csv` | 1.680 (= 28 × 60) |
| `data/raw/openfoodfacts_1000.csv` | 1.020 (= 17 × 60) |

Fecha de descarga en CSV: **2026-11-17**.

El script OFF define 28 categorías; en el CSV final solo aparecen **17**. Las 11 ausentes no tienen log persistente categoría a categoría en el repo: el código, tras fallos (p. ej. 429/503), continúa sin inventar filas.

### 1.3 Pendiente / limitaciones

- Las muestras **no** representan el universo USDA ni OFF.
- No se ha re-extraído para este informe (no hace falta para documentar).

Detalle ampliado: `docs/01_estudio_fuentes.md`.

---

## 2. Las 2 coincidencias iniciales y las 1.409 posteriores

### 2.1 Análisis A — intersección de CSV locales (**verificado: 2**)

Se normalizan códigos a GTIN-14 **válidos** (longitud 8/12/13/14 + dígito GS1) y se calcula la intersección de conjuntos.

| Métrica | Valor |
|---|---:|
| GTIN válidos únicos USDA | 1.617 |
| GTIN válidos únicos OFF (muestra) | 1.000 |
| En ambos CSV | **2** |

Esas 2 están en `coincidencias_gtin.csv` y tienen ficha en **ambas** tablas/local `productos`.

**Interpretación:** el solape bajo no implica que USDA y OFF “casi no compartan productos” en general; solo que **estas dos muestras independientes** casi no se solapan (diseño no emparejado por GTIN).

### 2.2 Análisis B — GTIN USDA frente a OFF amplio (**verificado: 1.409 / 208**)

Pregunta: de los 1.617 GTIN USDA válidos, ¿cuántos existen en Open Food Facts más allá del CSV OFF de 1.020?

Método implementado: progreso en `resultados_consultas_gtin.csv` + cruce con exportación oficial CSV.gz y, en fases previas, API de producto.

| Resultado | n |
|---|---:|
| `encontrado` | **1.409** |
| `no_encontrado` | **208** |
| Total | **1.617** |

Canal de resolución de las 1.617 consultas (`origen_registro`):

| Canal | n |
|---|---:|
| `exportacion_csv` | 923 |
| `api_producto` | 688 |
| `archive_previo` | 6 |

De los **1.409 encontrados**: **800** export + **609** API.

En la comparación de identidad (`comparacion_productos_coincidentes.csv`):

| `origen_coincidencia` | n |
|---|---:|
| `interseccion_csv` | 2 |
| `consulta_api_off` | 1.407 |
| **Total comparaciones** | **1.409** |

**Aclaración importante:** las **2 coincidencias locales** (análisis A, ambas fichas en los CSV del proyecto) **están incluidas** dentro de las **1.409** comparaciones totales. No deben sumarse otra vez (2 + 1.409). Desglose: 2 locales + 1.407 del estudio B = 1.409.

**Nota de nomenclatura:** `consulta_api_off` etiqueta el análisis B en el CSV de comparación; **incluye** hallazgos por API y por exportación. El desglose real de canal está en `origen_registro`.

\[
1409 / 1617 \approx 87{,}1\%
\]

Ese porcentaje es **solo sobre esta muestra USDA**, no sobre toda USDA (**no** debe presentarse como cobertura poblacional).

---

## 3. Criterios exactos de identidad comercial

Implementados en `clasificar_identidad()` (`src/estudiar_fuentes.py`). **No fusionan** fichas.

### 3.1 Texto (nombre / marca)

1. Minúsculas; `&` → `and`; se quitan signos; se colapsan espacios.
2. Tokens; se descartan longitud &lt; 3 y palabras: `the`, `and`, `with`, `de`, `la`, `el`, `los`, `las`, `y`.
3. `solapan` = intersección de tokens no vacía.
4. Si falta nombre o marca en un lado → solape `None` (no decidible).

### 3.2 Nutrientes (“gran diferencia”)

Si ambos valores existen y \(|a-b|\) supera el margen:

| Campo | Margen |
|---|---:|
| grasas / proteínas / azúcares | 5 |
| energía kcal | 50 |

`diffs` = campos con gran diferencia. Umbral crítico: **`len(diffs) ≥ 3`**.

### 3.3 Árbol de decisión (orden del código)

| Orden | Condición | Clase |
|---|---|---|
| 1 | nombres no solapan **y** marcas no solapan | `identidad_incompatible` |
| 2 | nombres no solapan **y** ambas marcas informadas **y** marcas no solapan | `identidad_incompatible` |
| 3 | ≥ 3 diffs **y** nombres no solapan | `identidad_incompatible` |
| 4a | (nombres o marcas solapan) **y** ≥ 3 diffs | `identidad_dudosa` |
| 4b | (nombres o marcas solapan) **y** &lt; 3 diffs | `identidad_compatible` |
| 5 | falta nombre USDA u OFF | `identidad_dudosa` |
| 6 | resto | `identidad_dudosa` |

### 3.4 Resultado verificado

| Clase | n |
|---|---:|
| compatible | **1.321** |
| dudosa | **77** |
| incompatible | **11** |
| Total | **1.409** |

**Limitación (declarada):** son heurísticas de solape de tokens y umbrales fijos; **no** hay validación humana de las 1.409 clases ni referencia bibliográfica formal de los márgenes 5 g / 50 kcal en el repo. Conviene citarlas ante el tutor como **reglas operativas del prototipo**, susceptibles de calibración.

---

## 4. Clasificación por código e intervención de Cursor

### 4.1 Qué hace el código (**implementado + verificado**)

Al ejecutar `python src/estudiar_fuentes.py`:

1. Prepara fichas y GTIN válidos.
2. Completa / reutiliza consultas OFF.
3. Para cada coincidencia llama a `clasificar_identidad()`.
4. Escribe `comparacion_productos_coincidentes.csv`.

La clasificación de las **1.409** filas es **automática**.

### 4.2 Qué ha hecho Cursor / asistencia al desarrollo

- Ayudó a **diseñar, escribir y depurar** scripts, reglas, documentación, carga PostgreSQL/Neo4j y este informe.
- **No** sustituye una revisión humana producto a producto de las 1.409 identidades.
- Los 5 ejemplos de `ejemplos_productos_comparados.csv` tienen notas de selección para el informe; su `clase_identidad` coincide con la salida automática, **sin** afirmar auditoría humana masiva.

### 4.3 Pendiente

- Revisión humana muestral de identidades (si el tutor lo exige).
- Calibración documentada de umbrales con bibliografía o expertos.

---

## 5. Reglas de calidad implementadas

Script: `src/analizar_calidad.py`.  
Tipos: `error_verificable` | `dato_faltante` | `anomalia_revision`.  
**No corrige** nutrientes; solo detecta (homogeneiza escritura de unidades).

### 5.1 Inventario (código)

| Regla | Tipo habitual | Criterio resumido | En muestra actual |
|---|---|---|---:|
| `codigo_vacio` | faltante | Sin código | 0 |
| `codigo_no_numerico` | error | No solo dígitos | 0 |
| `codigo_longitud_invalida` | error | Longitud ∉ {8,12,13,14} | 50 |
| `codigo_digito_control` | error | GS1 incorrecto | 33 |
| `codigo_repetido` | anomalía | Mismo GTIN-14 &gt; 1 en la fuente | 0 |
| `nombre_vacio` | faltante | Nombre vacío | 15 |
| `ingredientes_vacios` | faltante | Ingredientes vacíos | 60 |
| `valor_no_numerico` / `valor_negativo` | error | No número / &lt; 0 | 0 / 0 |
| `unidad_*` | anomalía | Unidad ausente / desconocida / incompatible | 0 |
| `base_referencia_desconocida` | anomalía | No se sabe 100 g vs 100 ml | 41 |
| `macronutriente_mayor_100` | error (100 g) / anomalía (100 ml) | valor &gt; 100 | 9 |
| `suma_macronutrientes_mayor_100` | igual | G+P+A &gt; 100 | 5 |
| `energia_mayor_900_kcal` | error/anomalía según base | kcal &gt; 900 | 6 |
| `energia_baja_vs_macros` | anomalía | ver §5.2 | 12 |
| `kj_kcal_conversion_imposible` | error | ver §6 | 23 |
| `kj_kcal_inconsistencia_grave` | anomalía | ver §6 | 126 |
| `kj_kcal_diferencia_moderada` | anomalía | ver §6 | 120 |
| `sin_informacion_nutricional` | faltante | Faltan macros y energía | 41 |
| `informacion_nutricional_incompleta` | faltante | Falta alguno, no todos | 139 |

**Totales verificados:** 680 incidencias; 593 productos afectados; por tipo: error 126, faltante 255, anomalía 299.

### 5.2 Energía vs macronutrientes

Constantes:

- `TOLERANCIA_ENERGIA = 0.7`
- `MARGEN_ENERGIA_KCAL = 20`

\[
E_{min} = 9\cdot grasas + 4\cdot proteinas + 4\cdot azucares
\]

Se dispara `energia_baja_vs_macros` si kcal, grasas, proteínas y azúcares son comparables y:

`kcal < 0,7 · E_min` **y** `(E_min - kcal) > 20`.

**Nota científica (pendiente de reforzar):** los factores 9/4/4 siguen la lógica Atwater habitual en etiquetado, pero aquí se usan **azúcares** (no carbohidratos totales) como cota mínima parcial. Conviene citar Atwater/FAO o guía de etiquetado si el tutor pide respaldo bibliográfico; **en el repo aún no hay ficha bibliográfica formal de esta regla**.

### 5.3 Pendiente

- Validación manual (§7).
- Posible ampliación de referencias científicas para umbrales.

---

## 6. Alertas kcal / kJ: imposibles, graves y moderadas

### 6.1 Constantes (código)

| Constante | Valor |
|---|---:|
| `FACTOR_KJ_POR_KCAL` | 4,184 |
| `RATIO_KJ_KCAL_MIN` | 3,9 |
| `RATIO_KJ_KCAL_MAX` | 4,5 |
| `DIFF_GRAVE_PCT` | 15 |

Factor **4,184 kJ/kcal**: conversión termodinámica estándar (ampliamente usada en nutrición/etiquetado). La banda 3,9–4,5 es una **tolerancia operativa del prototipo** (~±7 % alrededor de 4,184), no una norma legal citada en el código.

### 6.2 Fórmulas

Si hay kcal y kJ comparables y `kcal > 0`:

\[
ratio = \frac{kJ}{kcal},\quad
esperado = kcal \times 4{,}184,\quad
diff\% = \frac{|kJ-esperado|}{esperado}\times 100
\]

Fuera de banda: `ratio < 3,9` o `ratio > 4,5`.

| Categoría | Regla | Condición adicional | Tipo |
|---|---|---|---|
| Imposible | `kj_kcal_conversion_imposible` | `ratio < 1` **o** `ratio > 10` **o** `kJ = 0` | error_verificable |
| Grave | `kj_kcal_inconsistencia_grave` | no imposible **y** `diff% > 15` | anomalia_revision |
| Moderada | `kj_kcal_diferencia_moderada` | no imposible **y** `diff% ≤ 15` | anomalia_revision |

### 6.3 Justificación operativa (sin sobreclaim científico)

- **Imposible:** el par no puede ser una conversión razonable (p. ej. kJ≈0, o ratio absurdo).
- **Grave:** fuera de banda y lejos del valor esperado (&gt; 15 %).
- **Moderada:** fuera de banda pero desviación ≤ 15 % (posible redondeo, métodos distintos u error menor).

La regla **no decide** si el error está en kcal, en kJ o en ambos: solo marca inconsistencia entre campos.

### 6.4 Verificado

23 + 126 + 120 = **269**, todas en **Open Food Facts** en esta muestra (USDA Branded llega sin kJ útiles aquí).

**Declarado en esta entrega:** 3,9 / 4,5 / 15 % son umbrales **experimentales** del prototipo (§7.5 y `docs/02` §4bis). Citas formales Atwater/FAO/GS1 → memoria final.

---

## 7. Estado de la validación manual (40 alertas)

### 7.1 Implementado

- Script de muestreo: `src/validacion_manual.py (modo preparar)`
- Muestra base: `data/processed/validacion_manual.csv`
- Tabla de revisión para el tutor/estudiante:
  - `data/processed/validacion_manual.csv`
  - `docs/02_reglas_y_validacion_calidad.md (sección tabla 40)`
- Generador: `src/validacion_manual.py (modo enriquecer)` (recalcula fórmulas; **no** asigna valoración humana)
- Documentación: `docs/02_reglas_y_validacion_calidad.md` (incluye §4bis umbrales y §6 validaciones previas)
- Muestra reproducible: **26 OFF** (22 energéticas kJ/kcal + 4 otras) y **14 USDA**
- Organizada por gravedad/tipo (imposible → error → grave → moderada → anomalía → faltante)

### 7.2 Validaciones anteriores: ¿hay algo aprovechable?

Tras revisar `archive/` y CSV históricos:

| Hallazgo | Conclusión |
|---|---|
| `archive/.../validacion_nutrientes.csv` | Comparación **automática** entre fuentes; **no** son juicios humanos |
| Otros CSV de alertas en `archive/` | Salidas de reglas; **no** sustituyen FP/correcta |
| Muestra actual de 40 | **Única** base preparada para valoración humana |

**No existen valoraciones humanas previas** (`correcta` / `falso_positivo`) que se puedan reutilizar. Lo aprovechable es la muestra + tabla de revisión ya generadas.

### 7.3 Verificado (estado actual)

```
valoracion_humana = pendiente  →  40 / 40
```

**No** hay valoraciones `correcta` ni `falso_positivo` inventadas ni automáticas.

### 7.4 Cómo completar lo que falta (para esta entrega o justo después)

Orden sugerido (objetivo → subjetivo):

1. 6× `kj_kcal_conversion_imposible` + 5× reglas de código.
2. 8 graves + 8 moderadas kJ/kcal.
3. Anomalías y datos faltantes.

En cada fila: abrir URL → contrastar campo → marcar en `validacion_manual.csv` → observaciones.  
Tasas FP: solo sobre filas decididas (`docs/02` §5.3).

Para el **segundo informe** se puede entregar la tabla aún con pendientes, dejando claro el método.

Hasta entonces **no** se afirma que las 680 alertas sean errores reales confirmados.

### 7.5 Umbrales: bibliografía vs experimentales (respuesta al tutor)

Resumen (detalle en `docs/02` §4bis):

- **Citable / estándar:** GS1 (longitud y dígito de control); imposibilidad física &gt;100 g/100 g; ~900 kcal/100 g; factor **4,184**; factores Atwater 9/4/4 como idea base.
- **Experimental del prototipo (declarado):** banda 3,9–4,5; umbral 15 %; ratio &lt;1/&gt;10; tolerancia 0,7 y margen 20 kcal; Atwater con **azúcares**; márgenes de identidad 5 g / 50 kcal / ≥3 diffs.

En esta entrega se **documentan y separan**; la ficha bibliográfica formal puede ir en la memoria final.

---

## 8. Arquitectura PostgreSQL

### 8.1 Implementado

Base: **`tfm_alimentos`**  
Scripts: `sql/01_crear_tablas.sql`, `sql/02_crear_vistas.sql`, `src/cargar_postgresql.py`, `src/cargar_postgresql.py probar`, `src/cargar_postgresql.py vistas`  
Docs: `docs/03_arquitectura_tecnica.md`

**Tablas (9):**

| Tabla | Rol | Clave |
|---|---|---|
| `ejecuciones` | Historial de cargas | `id_ejecucion` |
| `productos_usda_raw` / `productos_off_raw` | Origen | `id_fuente` |
| `productos` | Normalizados | `(fuente, id_fuente)` |
| `incidencias` | Alertas | `incidencia_uid` (+ FK a productos) |
| `coincidencias_csv` | Análisis A | `gtin14` |
| `consultas_gtin` | Análisis B | `gtin14` |
| `comparacion_identidad` | Identidades | `gtin14` |
| `carga_conflictos` | Conflictos de re-carga | `id_conflicto` |

Códigos de barras en **TEXT** (ceros a la izquierda). USDA y OFF **no se fusionan** por GTIN.

**Vistas:** `v_resumen_calidad_general`, `v_calidad_por_fuente`, `v_incidencias_detalle`, `v_alertas_energia`, `v_identidad_comercial`, `v_identidad_resumen`, `v_cobertura_consultas_gtin`, `v_cobertura_consultas_resumen`, `v_historial_ejecuciones`.

### 8.2 Verificado

- Conexión Python OK.
- LOAD + VERIFY: conteos CSV = PostgreSQL (2700, 680, 1617, 1409, etc.).
- Segunda ejecución: **idempotente** (UPSERT; sin duplicar; `carga_conflictos` = 0 en esas pasadas).
- JOIN incidencias–productos sin huérfanas.

### 8.3 Power BI (estado mixto)

| Aspecto | Estado |
|---|---|
| Conexión Power BI Desktop → PostgreSQL `tfm_alimentos` | **Comprobado por el estudiante** (ya conecta) |
| Dashboard inicial | **Implementado** (declarado): **4 tarjetas** y primeras gráficas sobre vistas/tablas PG |
| Revisión formal de cada visual vs VERIFY SQL | **Pendiente de verificación** detallada en memoria/tutoría |
| Diagnóstico previo de auth fallida | Quedó **superado** tras corregir credenciales/caché en Power BI |

No se ha modificado `pg_hba` ni contraseñas desde este informe.

---

## 9. Modelo Neo4j

### 9.1 Implementado

- Driver `neo4j` en `requirements.txt`
- `src/cargar_neo4j.py probar`, `src/cargar_neo4j.py`
- `cypher/01_restricciones.cypher`, `cypher/02_consultas_ejemplo.cypher`
- Docs: `docs/03_arquitectura_tecnica.md`

**Nodos:** `Fuente`, `Producto(fuente,id_fuente)`, `Gtin`, `Marca`, `IngredienteTexto`, `Incidencia`, `EvidenciaOff`  
**Relaciones:** `PERTENECE_A`, `IDENTIFICADO_POR`, `TIENE_MARCA`, `DECLARA_INGREDIENTES`, `TIENE_INCIDENCIA`, `EVIDENCIA_OFF_PARA`, `IDENTIDAD_COMPATIBLE|DUDOSA|INCOMPATIBLE`

Identidades:

- **2** locales: `Producto USDA → Producto OFF`
- **1.407**: `Producto USDA → EvidenciaOff` (no se inventa ficha OFF completa)

### 9.2 Verificado (carga + 2ª pasada idempotente)

| Check | Valor |
|---|---:|
| Producto | 2.700 |
| Fuente | 2 |
| Incidencia | 680 (0 huérfanas) |
| Identidades | 1.409 (1321 / 77 / 11) |
| Locales producto–producto | 2 |
| USDA→EvidenciaOff | 1.407 |
| EvidenciaOff | 1.407 |

También: Gtin 2.648, Marca 1.330, IngredienteTexto 2.392 (conteos informativos de la carga).

Consultas de ejemplo listas para Neo4j Browser (`cypher/02_consultas_ejemplo.cypher`).

### 9.3 Pendiente

- Visualizaciones narrativas para la memoria / demo tutor.
- Integración Streamlit u otras UIs sobre el grafo.

---

## 10. GitHub, README y reproducibilidad

### 10.1 Implementado (local)

- Repositorio Git **dentro** de `TFM-Data-Engineering`.
- Commit base: `fff9456` (estado previo); README y `.gitignore` actualizados para publicación.
- `.gitignore` excluye: `.env`, `.venv/`, `*.csv.gz`, **`*.pbix`**, basura IDE.
- `README.md` describe pipeline, PG/Neo4j/Power BI, docs y seguridad.
- Documentación técnica: `docs/01`–`04`.

### 10.2 Comprobación de secretos (antes de publicar)

| Elemento | ¿Se publica? | Evidencia |
|---|---|---|
| `.env` (API key / passwords) | **No** | En `.gitignore`; solo plantilla `.env.example` |
| Contraseñas en código | **No** | Lectura vía `os.environ` / `.env` |
| Export OFF `*.csv.gz` | **No** | Ignorado (~1,5 GB) |
| `powerbi/alimentos.pbix` | **No** | Sacado del índice Git + `*.pbix` en `.gitignore` (puede cachear credenciales) |
| CSV raw / processed de muestra | Sí | Datos de prueba necesarios para reproducir |

Pendiente operativo: crear `git remote`, push y compartir URL con Cristian.

### 10.3 Reproducibilidad práctica

```powershell
cd ruta\al\proyecto   # carpeta TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Configurar .env (USDA_API_KEY, PG*, NEO4J_*)
python src/cargar_postgresql.py probar
python src/cargar_neo4j.py probar
python src/analizar_calidad.py
python src/estudiar_fuentes.py resumen
python src/cargar_postgresql.py
python src/cargar_postgresql.py vistas
python src/cargar_neo4j.py
```

Extracciones API solo si hace falta regenerar raw.  
Estudio B completo depende del CSV.gz o de reconsultas costosas.

---

## 11. Resultados actuales: PostgreSQL, Neo4j y Power BI

### 11.1 PostgreSQL — **verificado**

| Aspecto | Resultado |
|---|---|
| Base | `tfm_alimentos` |
| Tablas | 9 (raw USDA/OFF, productos, incidencias, coincidencias, consultas, identidad, ejecuciones, conflictos) |
| Vistas | 9 KPI (`v_resumen_calidad_general`, `v_calidad_por_fuente`, `v_incidencias_detalle`, `v_alertas_energia`, `v_identidad_*`, `v_cobertura_*`, `v_historial_ejecuciones`) |
| VERIFY | Conteos CSV = PG (2.700 / 680 / 1.617 / 1.409 / 1.321·77·11) |
| Idempotencia | Segunda carga sin duplicar; `carga_conflictos` = 0 en esas pasadas |
| Principio | USDA y OFF **no** se fusionan; PK `(fuente, id_fuente)` |

### 11.2 Neo4j — **verificado** (modelo base; sin ampliación analítica en esta entrega)

| Aspecto | Resultado |
|---|---|
| Productos / fuentes / incidencias | 2.700 / 2 / 680 |
| Identidades | 1.409 (2 Producto↔Producto + 1.407 → `EvidenciaOff`) |
| Puente GTIN | Nodo `Gtin` + `IDENTIFICADO_POR` (sin merge de fichas) |
| Consultas ejemplo | `cypher/02_consultas_ejemplo.cypher` |
| Idempotencia | MERGE; 2ª pasada verificada |

Fuera de esta entrega (y del alcance pedido ahora): consultas avanzadas de ingredientes frecuentes, benchmarks SQL↔Cypher, Streamlit.

### 11.3 Power BI — **estado mixto** (declarado por el estudiante)

| Aspecto | Estado |
|---|---|
| Conexión a PostgreSQL | **Comprobado** |
| Dashboard inicial | **Implementado**: 4 tarjetas + primeras gráficas |
| Cobertura completa del enunciado del tutor (calidad / comparación / pipeline) | **Parcial** — ampliar en siguientes iteraciones |
| Verificación formal de cada visual vs VERIFY SQL | **Pendiente** |
| Archivo `.pbix` | Local; **no** se publica en GitHub |

---

## 12. Qué enviar al tutor en esta segunda entrega

Paquete mínimo recomendado:

1. Este informe: `docs/04_segundo_informe_avances.md`.
2. Metodología ya respondida: `docs/01_estudio_fuentes.md`, `docs/02_reglas_y_validacion_calidad.md`.
3. Tabla de revisión 40: `docs/02_reglas_y_validacion_calidad.md (sección tabla 40)` (valoraciones aún humanas pendientes).
4. README actualizado + (cuando exista) URL del repo GitHub.
5. Capturas opcionales del dashboard Power BI y de Neo4j Browser (VERIFY / identidades).

Mensaje de progreso (respuestas a primeras observaciones):

- Muestras USDA/OFF explicadas; **2** locales ⊂ **1.409**; procedimiento GTIN documentado; **87,1 %** solo de la muestra.
- Identidad: criterios, nombres/marcas, rol de Cursor vs código automático.
- Calidad: alertas ≠ errores; reglas documentadas; umbrales A/B (estándar vs experimental); muestra 40 lista para revisión humana.
- Persistencia: PostgreSQL + vistas verificadas; Neo4j cargado sin fusionar; Power BI conectado con dashboard inicial.

---

## Tabla final: implementado / verificado / pendiente

| Tema | Implementado | Verificado | Pendiente (esta entrega) |
|---|---|---|---|
| Extracción muestras | Sí | Sí (CSV) | — |
| Calidad 680/593 | Sí | Sí | — |
| Coincidencias 2 ⊂ 1409 | Sí | Sí | — |
| Identidad 1321/77/11 | Sí (código) | Sí (CSV/PG/Neo4j) | Revisión humana opcional |
| kcal/kJ 23/126/120 | Sí | Sí | Citas formales en memoria final |
| Validación manual | Tabla 40 | Método listo | Valorar filas (progreso humano) |
| PostgreSQL + vistas | Sí | LOAD/VERIFY | — |
| Power BI | Conexión + dashboard inicial | Conexión OK | Ampliar/verificar visuales |
| Neo4j (base) | Sí | LOAD/VERIFY | Ampliaciones = fase posterior |
| README + secretos | Sí | `.gitignore` / sin `.env` | Push GitHub + URL al tutor |

---

## Mensaje breve para el tutor

En esta fase el TFM ya dispone de: (1) muestras reproducibles USDA/OFF; (2) pipeline de calidad con reglas explícitas y 680 alertas; (3) estudio de coincidencias donde las **2** coincidencias locales forman parte de las **1.409** identidades (2 + 1.407); (4) persistencia verificada en PostgreSQL con vistas; (5) conexión Power BI con dashboard inicial; (6) grafo Neo4j que no fusiona fichas.  
Quedan como trabajo humano inmediato: valorar la muestra de 40 alertas y publicar el repositorio en GitHub. Streamlit, Neo4j analítico avanzado y benchmarks quedan para fases posteriores.

---

*Fin del segundo informe de avances. Fuentes: CSV en `data/`, scripts en `src/`, `sql/`, `cypher/`, documentación `docs/01`–`04`.*
