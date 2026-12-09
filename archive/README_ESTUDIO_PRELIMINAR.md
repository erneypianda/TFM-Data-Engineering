# Estudio preliminar del TFM — datos reales

Documento generado a partir de los CSV y scripts del repositorio.  
**No se inventan cifras.** Donde no hay evidencia reproducible se indica `NO DISPONIBLE`.

Las cifras de las muestras **no** representan las bases completas de USDA ni de Open Food Facts.

Script auxiliar de recuentos (no modifica datos): `src/resumen_estudio.py`.

---

## 1. Inventario del proyecto

### 1.1 Árbol relevante

```
TFM-Data-Engineering/
├── src/
│   ├── extraer_usda.py
│   ├── extraer_openfoodfacts.py
│   ├── analizar_calidad.py
│   ├── verificar_reglas.py
│   ├── estudiar_fuentes.py
│   └── resumen_estudio.py
├── data/
│   ├── raw/
│   │   ├── usda_1000.csv
│   │   └── openfoodfacts_1000.csv
│   └── processed/
│       ├── productos_normalizados.csv
│       ├── incidencias_calidad.csv
│       ├── resumen_calidad.csv
│       └── estudio_fuentes/
│           ├── campos_comunes.csv
│           ├── cobertura_datos.csv
│           ├── coincidencias_gtin.csv
│           ├── resultados_consultas_gtin.csv
│           ├── comparacion_productos_coincidentes.csv
│           ├── resumen_estudio_fuentes.csv
│           ├── ejemplos_productos_comparados.csv
│           └── en.openfoodfacts.org.products.csv.gz
├── archive/                      # trabajo preliminar y copias de seguridad
├── requirements.txt
├── README.md
└── GUIA_ESTUDIO_CODIGO.md
```

### 1.2 Qué hace cada script de `src/`

| Script | Función |
|---|---|
| `extraer_usda.py` | Extrae productos **Branded** de USDA FoodData Central → `data/raw/usda_1000.csv` |
| `extraer_openfoodfacts.py` | Extrae productos OFF (EE. UU., varias categorías) → `data/raw/openfoodfacts_1000.csv` |
| `analizar_calidad.py` | Normaliza y valida cada fuente por separado → `data/processed/*.csv` |
| `verificar_reglas.py` | Comprobación sencilla de reglas (no usa frameworks) |
| `estudiar_fuentes.py` | Estudio de campos, cobertura y coincidencias GTIN (sin fusionar) |
| `resumen_estudio.py` | Imprime recuentos clave leyendo CSV existentes |

### 1.3 Archivos de entrada/salida (filas × columnas)

Medido el 2026-11-18 con Pandas (`dtype=str`):

| Archivo | Filas | Columnas |
|---|---:|---:|
| `data/raw/usda_1000.csv` | 1680 | 24 |
| `data/raw/openfoodfacts_1000.csv` | 1020 | 26 |
| `data/processed/productos_normalizados.csv` | 2700 | 28 |
| `data/processed/incidencias_calidad.csv` | 680 | 9 |
| `data/processed/resumen_calidad.csv` | 20 | 7 |
| `data/processed/estudio_fuentes/campos_comunes.csv` | 25 | 5 |
| `data/processed/estudio_fuentes/cobertura_datos.csv` | 2 | 25 |
| `data/processed/estudio_fuentes/coincidencias_gtin.csv` | 2 | 4 |
| `data/processed/estudio_fuentes/resultados_consultas_gtin.csv` | 1617 | 17 |
| `data/processed/estudio_fuentes/comparacion_productos_coincidentes.csv` | 1409 | 28 |
| `data/processed/estudio_fuentes/resumen_estudio_fuentes.csv` | 22 | 3 |
| `data/processed/estudio_fuentes/ejemplos_productos_comparados.csv` | 5 | 33 |

### 1.4 Versiones

| Componente | Versión medida |
|---|---|
| Python | 3.15.0 (`sys.version`) |
| pandas | 3.1.1 |
| requests | 2.34.2 |
| numpy | 2.5.4 |
| python-dateutil | 4.0.0 |
| tzdata | 2026.6 |
| certifi | 2026.10.23 |
| idna | 3.20 |
| urllib3 | 2.8.0 |

Comando:

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.version)"
.\.venv\Scripts\python.exe -m pip freeze
```

### 1.5 Cómo ejecutar de principio a fin

```powershell
cd C:\Users\G6143\Desktop\TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Solo si hay que volver a descargar (los CSV raw actuales ya existen):
# Configurar USDA_API_KEY en .env
python src/extraer_usda.py
python src/extraer_openfoodfacts.py

python src/analizar_calidad.py
python src/verificar_reglas.py
python src/estudiar_fuentes.py
python src/resumen_estudio.py
```

---

## 2. Datos extraídos

### 2.1 Registros por fuente (confirmado)

| Fuente | Registros | Archivo |
|---|---:|---|
| USDA | **1680** | `data/raw/usda_1000.csv` |
| Open Food Facts | **1020** | `data/raw/openfoodfacts_1000.csv` |

### 2.2 Cómo se seleccionó cada muestra

**USDA** (`src/extraer_usda.py`):

- Endpoint: `GET https://api.nal.usda.gov/fdc/v1/foods/search`
- Filtro: `dataType=Branded` (solo productos de marca)
- 28 términos de búsqueda fijos (`yogurt`, `cheese`, `bread`, …); **no es una muestra aleatoria**
- Hasta 60 productos nuevos por término (`MAXIMO_POR_TERMINO = 60`), páginas de 50, máx. 4 páginas/término
- Deduplicación por `fdcId` y por código de barras
- Objetivo mínimo 1000; la descarga actual llegó a 1680
- Semilla aleatoria: **NO DISPONIBLE** (no hay muestreo aleatorio ni `random.seed`)

**Open Food Facts** (`src/extraer_openfoodfacts.py`):

- Endpoint: `GET https://world.openfoodfacts.org/api/v2/search`
- Filtros: `countries_tags_en=united-states` + `categories_tags_en` (28 categorías)
- Orden: `sort_by=unique_scans_n` (más escaneados primero); **no aleatorio**
- Hasta 60 por categoría; páginas de 100; pausa 7 s; reintentos ante 429/503
- Semilla: **NO DISPONIBLE**

### 2.3 Fechas de extracción

| Fuente | `fecha_descarga` en el CSV |
|---|---|
| USDA | **2026-11-17** (único valor en las 1680 filas) |
| Open Food Facts | **2026-11-17** (único valor en las 1020 filas) |

Versión/release del dataset USDA FoodData Central en el CSV: **NO DISPONIBLE** como campo explícito de versión; solo hay `fecha_actualizacion` / `fecha_publicacion` por producto.

### 2.4 Exportación oficial OFF usada en el estudio de coincidencias

| Campo | Valor medido |
|---|---|
| URL | `https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz` |
| Ruta local | `data/processed/estudio_fuentes/en.openfoodfacts.org.products.csv.gz` |
| Tamaño | **1 540 715 029 bytes** (~1,54 GB) |
| Filas de datos leídas en un barrido | **4 921 304** (más 1 cabecera) |

Fecha de generación del dump en el servidor OFF: **NO DISPONIBLE** en nuestros archivos (no se guardó cabecera HTTP `Last-Modified` ni metadato de fecha del dump).

---

## 3. Campos extraídos por cada fuente

### 3.1 Columnas USDA (`usda_1000.csv`) y origen API

| Columna CSV | Origen API FoodData Central |
|---|---|
| `fuente` | Constante `"USDA"` |
| `id_fuente` | `fdcId` |
| `codigo_barras` | `gtinUpc` |
| `nombre` | `description` |
| `marca` | `brandName` |
| `propietario_marca` | `brandOwner` |
| `ingredientes` | `ingredients` |
| `categoria` | `foodCategory` |
| `termino_busqueda` | Término usado en la query |
| `proteinas` / `_unidad` | NutrientNumber `203` |
| `grasas` / `_unidad` | `204` |
| `azucares` / `_unidad` | `269` |
| `energia_kcal` / `_unidad` | `208` |
| `energia_kj` / `_unidad` | `268` (**solicitado** en el script) |
| `racion_tamano` / `racion_unidad` | `servingSize` / `servingSizeUnit` |
| `fecha_actualizacion` | `modifiedDate` |
| `fecha_publicacion` | `publishedDate` |
| `fecha_descarga` | Fecha local al ejecutar |

### 3.2 Columnas OFF (`openfoodfacts_1000.csv`) y origen API

| Columna CSV | Origen API v2 |
|---|---|
| `id_fuente` / `codigo_barras` | `code` |
| `nombre` | `product_name` |
| `marca` | `brands` |
| `propietario_marca` | `brand_owner` |
| `ingredientes` | `ingredients_text` |
| `categoria` | `compared_to_category` |
| `categorias_todas` | `categories` |
| `termino_busqueda` | Categoría buscada |
| nutrientes `*_100g` + `*_unit` | `nutriments` (`fat`, `proteins`, `sugars`, `energy-kcal`, `energy-kj`) |
| `base_declarada` | `nutrition_data_per` |
| `racion_texto` | `serving_size` |
| `cantidad_envase` | `quantity` |
| `fecha_actualizacion` | `last_modified_t` |
| `fecha_creacion` | `created_t` |

### 3.3 ¿Extraemos alérgenos, categorías, kJ, fechas, presentación?

| Campo | ¿Lo extraemos? | ¿La fuente lo ofrece? | Evidencia |
|---|---|---|---|
| Alérgenos | **NO** | OFF sí (`allergens`, `allergens_tags`). USDA Branded: no forma parte de nuestros campos solicitados | `CAMPOS` en `extraer_openfoodfacts.py` no incluye alérgenos |
| Categorías | **SÍ** (USDA `categoria`; OFF `categoria` + `categorias_todas`) | Sí | Cobertura USDA categoría 100 %; OFF `categoria` 0 % en el CSV actual (columna pedida pero vacía en la muestra descargada; ver §3.4) |
| Energía kJ | **SÍ se solicita** en ambos scripts | OFF sí (90,1 % no vacío). USDA: el script pide nutrient `268`, pero **0/1680** valores no vacíos | Ver §3.5 |
| Fechas de modificación | **SÍ** | Sí | `fecha_actualizacion` en ambos CSV |
| Presentación / ración | **SÍ** | Sí | USDA `racion_tamano`+`racion_unidad`; OFF `racion_texto`+`cantidad_envase`+`base_declarada` |

### 3.4 Cobertura (% no vacío) — confirmada

Fuente: `data/processed/estudio_fuentes/cobertura_datos.csv` (generado por `estudiar_fuentes.py`).

| Campo | USDA | Open Food Facts |
|---|---:|---:|
| nombre | **100,00 %** | **98,53 %** |
| marca | **91,31 %** | **97,94 %** |
| ingredientes | **98,69 %** | **96,27 %** |
| alguna info nutricional | **99,82 %** | **96,27 %** |
| energia_kj | **0,00 %** | **90,10 %** |
| categoria | 100,00 % | **0,00 %** |
| grasas | 99,35 % | 96,08 % |
| proteinas | 99,35 % | 96,18 % |
| azucares | 94,52 % | 93,73 % |
| energia_kcal | 98,57 % | 96,18 % |

Distinción para OFF `categoria` = 0 %:

- El campo **sí se solicitó** (`compared_to_category` → columna `categoria`).
- En esta muestra está **vacío en las 1020 filas** (dato solicitado pero vacío / no rellenado en la respuesta usada).
- `categorias_todas` sí existe como columna alternativa en el CSV.

### 3.5 Por qué USDA tiene kJ = 0 %

Evidencia:

1. El script **sí solicita** el nutriente `268` → `energia_kj` (`src/extraer_usda.py`, dict `NUTRIENTES`).
2. En `usda_1000.csv`, `energia_kj` y `energia_kj_unidad` están vacíos en **1680/1680** filas.
3. Conclusión: no es un olvido del script; en esta muestra Branded la API **no devolvió valores** para ese nutriente (campo solicitado pero vacío en la respuesta). No disponemos en el repo de un volcado crudo JSON de una respuesta individual etiquetado como “versión FDC X” para citar la documentación de ausencia sistemática; por tanto, la afirmación operativa es: **solicitado, pero vacío en todos los registros descargados**.

---

## 4. Calidad de datos (pipeline)

Fuente: `data/processed/incidencias_calidad.csv` + `productos_normalizados.csv` tras `analizar_calidad.py`.

### 4.1 Totales confirmados

| Métrica | Valor |
|---|---:|
| Incidencias | **680** |
| Productos afectados (pares `fuente`+`id_fuente` únicos) | **593** |

### 4.2 Por tipo y fuente

| Fuente | error_verificable | dato_faltante | anomalia_revision | Total |
|---|---:|---:|---:|---:|
| Open Food Facts | 46 | 117 | 254 | 417 |
| USDA | 80 | 138 | 45 | 263 |
| **Total** | **126** | **255** | **299** | **680** |

### 4.3 Por regla (todas las 680)

| Regla | n | Tipo habitual | Umbral / criterio (código) |
|---|---:|---|---|
| `informacion_nutricional_incompleta` | 139 | dato_faltante | Falta alguno de grasas/proteínas/azúcares/energía |
| `kj_kcal_inconsistencia_grave` | 126 | anomalia_revision | Ver §4.4 |
| `kj_kcal_diferencia_moderada` | 120 | anomalia_revision | Ver §4.4 |
| `ingredientes_vacios` | 60 | dato_faltante | Texto vacío |
| `codigo_longitud_invalida` | 50 | error_verificable | Longitud ∉ {8,12,13,14} |
| `base_referencia_desconocida` | 41 | anomalia_revision | No se sabe si es 100 g o 100 ml |
| `sin_informacion_nutricional` | 41 | dato_faltante | Faltan los 4 bloques nutricionales |
| `codigo_digito_control` | 33 | error_verificable | Dígito GS1 incorrecto |
| `kj_kcal_conversion_imposible` | 23 | error_verificable | Ver §4.4 |
| `nombre_vacio` | 15 | dato_faltante | Nombre vacío |
| `energia_baja_vs_macros` | 12 | anomalia_revision | kcal < 70 % de (9G+4P+4A) y (mínima−kcal) > 20 |
| `macronutriente_mayor_100` | 9 | error/anomalía según base | Valor > 100 g |
| `energia_mayor_900_kcal` | 6 | error/anomalía según base | kcal > 900 |
| `suma_macronutrientes_mayor_100` | 5 | error/anomalía según base | G+P+A > 100 |

Constantes en `src/analizar_calidad.py`:

- `TOLERANCIA_ENERGIA = 0.7`
- `MARGEN_ENERGIA_KCAL = 20`
- `FACTOR_KJ_POR_KCAL = 4.184`
- `RATIO_KJ_KCAL_MIN = 3.9`
- `RATIO_KJ_KCAL_MAX = 4.5`
- `DIFF_GRAVE_PCT = 15`

### 4.4 Desglose kcal/kJ — confirmado 269 = 23 + 126 + 120

| Regla | n | Criterio exacto |
|---|---:|---|
| `kj_kcal_conversion_imposible` | **23** | Fuera de banda 3,9–4,5 **y** (ratio &lt; 1 **o** ratio &gt; 10 **o** kJ = 0) |
| `kj_kcal_inconsistencia_grave` | **126** | Fuera de banda **y** diferencia % respecto a kcal×4,184 **&gt; 15 %** |
| `kj_kcal_diferencia_moderada` | **120** | Fuera de banda **y** diferencia % **≤ 15 %** |
| **Total** | **269** | |

### 4.5 Productos según número de incidencias

| Nº incidencias | Nº productos |
|---:|---:|
| 1 | 521 |
| 2 | 63 |
| 3 | 6 |
| 4 o más | 3 |
| **Suma** | **593** |

Máximo observado en un producto: **6** incidencias.

### 4.6 Modelo de datos de incidencias

Columnas de `incidencias_calidad.csv`:

`fuente`, `id_fuente`, `codigo_barras`, `nombre`, `campo`, `valor_observado`, `regla`, `tipo`, `motivo`

### 4.7 Cinco casos contrastados (valores en nuestros CSV)

| Caso | Identificador | Valores en `data/raw` | Incidencias registradas |
|---|---|---|---|
| 1 | FDC **2157209** | BREAD OLD MISSION MULTIGRAIN; grasas 150; proteínas 270; azúcares 250; kcal 8600; kJ vacío | 3× `macronutriente_mayor_100`, `suma_macronutrientes_mayor_100`, `energia_mayor_900_kcal` |
| 2 | FDC **2512161** | Hart Low Sodium Vegetarian Beans…; grasas 100; proteínas 1400; azúcares 1400; kcal 26000 | `macronutriente_mayor_100` (prot/azúc), `suma_…`, `energia_mayor_900_kcal` |
| 3 | FDC **779364** | ELDERBERRY JAM; grasas 0; proteínas 0; azúcares 118; kcal 247 | `macronutriente_mayor_100`, `suma_…`, `energia_baja_vs_macros` |
| 4 | GTIN **6111242102002** | غلال القمح / Jaouda; grasas 3; prot 3,5; azúc 7,5; kcal 106; **kJ 4** | `kj_kcal_conversion_imposible` (ratio 0,04) |
| 5 | GTIN **3073781141429** | Kiri…; grasas 18; prot 7,5; azúc 4; kcal 208; **kJ 0** | `kj_kcal_conversion_imposible` (ratio 0,00) |

---

## 5. Estudio de coincidencias por GTIN

Código: `src/estudiar_fuentes.py`. Salidas en `data/processed/estudio_fuentes/`.

### 5.1 Validación y normalización de GTIN

Regla (`analizar_codigo` / misma lógica GS1 que calidad):

1. No vacío
2. Solo dígitos
3. Longitud ∈ {8, 12, 13, 14}
4. Dígito de control GS1 correcto
5. Normalización comparativa: `zfill(14)` → `gtin14` (**sin alterar** el código original guardado)

### 5.2 USDA: de 1680 a 1617 válidos únicos

| Estado | Filas |
|---|---:|
| válido | **1617** |
| longitud_invalida | 50 |
| digito_control_invalido | 13 |
| vacío | **0** |
| **Total** | **1680** |

- GTIN válidos únicos: **1617**
- Duplicados de `gtin14` entre válidos: **0**

### 5.3 Open Food Facts (muestra CSV)

| Estado | Filas |
|---|---:|
| válido | **1000** |
| digito_control_invalido | 20 |
| vacío | **0** |
| Duplicados `gtin14` entre válidos | **0** |

### 5.4 Cruce directo entre los dos CSV (análisis A) — confirmado

**2** GTIN en ambos:

- `00074570034000`
- `09421901881160`

Archivo: `coincidencias_gtin.csv` (2 filas).

### 5.5 Búsqueda dirigida USDA → OFF (análisis B) — confirmado

| Resultado | n |
|---|---:|
| Consultados / resueltos | **1617** |
| Encontrados | **1409** |
| No encontrados | **208** |
| Pendientes | **0** |
| Errores contados como ausencia | **0** |

Archivo: `resultados_consultas_gtin.csv`.

Método final de completado: exportación CSV oficial por bloques (`METODO_CONSULTA = "exportacion_csv"`). Parte previa vino de API producto / archive.

### 5.6 Clasificación de los 1409 encontrados — confirmado

| Clase | n |
|---|---:|
| `identidad_compatible` | **1321** |
| `identidad_dudosa` | **77** |
| `identidad_incompatible` | **11** |

Reglas exactas en `clasificar_identidad` (`src/estudiar_fuentes.py`):

1. Tokens de nombre/marca (palabras ≥3 letras, sin stopwords) → `solapan`
2. Diferencias nutricionales si \|USDA−OFF\| &gt; margen: grasas 5, proteínas 5, azúcares 5, kcal 50
3. **Incompatible** si: nombres y marcas no solapan; o marcas no solapan (ambas presentes) y nombres no; o ≥3 nutrientes distintos **y** nombres no solapan
4. **Compatible** si nombre o marca solapan **y** &lt;3 nutrientes con gran diferencia
5. **Dudosa** si hay solape pero ≥3 nutrientes discrepan; o faltan nombres; o datos insuficientes/contradictorios

### 5.7 Los 11 incompatibles (GTIN, nombres, marcas)

| GTIN-14 | USDA | OFF |
|---|---|---|
| 00000001229707 | SODA / MTN DEW | mountain dew / Pepsi |
| 00000020004316 | ICE CREAM / (sin marca) | Hot & Spicy Chicken Chunks / fresh & easy |
| 00016000224650 | Cheerios… / Cheerios | Protein Wheaties / Wheaties |
| 00040000422082 | CHOCOLATE-ON-CHOCOLATE… / 3 MUSKETEERS | 3 Musketeers / Mars |
| 00040000505310 | CHOCOLATE-ON-CHOCOLATE… / 3 MUSKETEERS | 3 Musketeers / Mars |
| 00040000522089 | CHOCOLATE-ON-CHOCOLATE… / 3 MUSKETEERS | Candy Bar / 3musketeers |
| 00044000063719 | COOKIES / CHIPS AHOY! | chips ahoy / mondelez |
| 00078742429465 | SODA / DR THUNDER | Dr. Thunder / Walmart Inc |
| 00078742429540 | SODA / DR THUNDER | Dr. Thunder / Wal-Mart Stores Inc. |
| 00602652433344 | PEANUT BUTTER CLUSTERS… / KIND | Healthy grain granola / Kind |
| 00857755004728 | SODA / ORIGINAL NEW YORK SELTZER | Black cherry / La Bottleworks Inc. |

### 5.8 Cinco ejemplos dudosos

| GTIN-14 | USDA | OFF | Motivo (CSV) |
|---|---|---|---|
| 00000020004200 | ICE CREAM / — | Celery Fingers / Farming for the Future | Datos insuficientes o parcialmente contradictorios |
| 00000020042967 | SOUP / — | Schweine Minutensteaks / Fresh & Easy… | Datos insuficientes o parcialmente contradictorios |
| 00008346048953 | PEANUT BUTTER / SLIMFAST | Peanut Butter / Ksf Acquisition… | Solape comercial, pero varios nutrientes discrepan mucho |
| 00008982000216 | SESAME MINI CRACKERS… / BEIGEL & BEIGEL | Cracker Crisps… / Beigel Beigel | Solape comercial, pero varios nutrientes discrepan mucho |
| 00011110502919 | ICE CREAM, COOKIES'N CREAM / COUNTRY CLUB | Ice Cream / The Kroger Co. | Solape comercial, pero varios nutrientes discrepan mucho |

---

## 6. Rendimiento y eficiencia

### 6.1 Consulta API uno a uno

- Pausa configurada: **4,5 s** (`PAUSA_SEGUNDOS` en la versión 1x1 histórica; el script actual prioriza exportación).
- Tiempo medio por consulta con log estructurado por request: **NO DISPONIBLE** (no hay CSV de timings).
- Evidencia parcial de una ejecución antigua en terminal del agente: 474 consultas en **3 813 694 ms** ≈ **8,05 s/consulta** de media (incluye red, pausa y posibles reintentos). No debe tomarse como benchmark controlado de laboratorio.

### 6.2 Procesamiento del CSV OFF por bloques

Medición ejecutada el 2026-11-18 en este equipo:

| Métrica | Valor |
|---|---|
| Equipo | Windows 11 10.0.26200, procesador Intel Family 6 Model 183 |
| Archivo | `en.openfoodfacts.org.products.csv.gz` (1 540 715 029 bytes) |
| Modo de lectura | **Línea a línea** con `gzip.open` (no hay `chunksize` de Pandas) |
| Filas de datos leídas | 4 921 304 |
| Tiempo del barrido medido | **44,69 s** |
| Memoria pico | **NO DISPONIBLE** (no se instrumentó `tracemalloc`/PSUtil) |

### 6.3 Errores, reintentos y claves

| Fuente | Manejo |
|---|---|
| USDA | Reintentos ante red/429/5xx; 401/403 abortan; API key desde `.env` / `USDA_API_KEY` (**no** se publica en el repo) |
| OFF API | User-Agent identificativo; reintentos ante 429/503; pausas; no se confunde error con “no encontrado” |
| OFF exportación | Descarga con User-Agent; progreso de coincidencias en CSV; no requiere API key |

---

## 7. Cinco productos comparados (valores exactos)

Fuente principal: `comparacion_productos_coincidentes.csv` + `usda_1000.csv` +, si existe, `openfoodfacts_1000.csv` / `resultados_consultas_gtin.csv`.  
Las fichas **no se fusionan**.

### 7.1 GTIN `00074570034000` — Häagen-Dazs Coffee Ice Cream

| Campo | USDA | Open Food Facts |
|---|---|---|
| Nombre | COFFEE ICE CREAM, COFFEE | Coffee Ice Cream |
| Marca | HAAGEN-DAZS | Häagen-Dazs |
| Ingredientes | CREAM, SKIM MILK, CANE SUGAR, EGG YOLKS, COFFEE. | CREAM, SKIM MILK, CANE SUGAR, EGG YOLKS, COFFEE |
| Energía kcal | 234.0 | 248.062015503876 |
| Energía kJ | vacío (solicitado, vacío en respuesta) | vacío en muestra OFF / consulta exportación también vacío aquí |
| Grasas | 16.4 | 16.2790697674419 |
| Proteínas | 3.91 | 4.65116279069767 |
| Azúcares | 18.8 | 19.3798449612403 |
| Base / presentación | ración 128.0 GRM; nutrientes Branded por 100 g/ml según unidad | `base_declarada=100ml`; cantidad 14 fl oz (414 mL); ración texto 0.67 cup (129 g) |

### 7.2 GTIN `09421901881160` — Peanut Butter (Pic’s)

| Campo | USDA | Open Food Facts |
|---|---|---|
| Nombre | PEANUT BUTTER | Peanut Butter - Smooth |
| Marca | vacío | Pic's |
| Ingredientes | PEANUTS & SALT (LESS THAN 1%). | peanuts, salt (less than 1%), |
| Energía kcal | 567.0 | 603.887826641172 |
| Energía kJ | vacío | 2506.66666666667 |
| Grasas | 46.7 | 49.0 |
| Proteínas | 23.3 | 26.3333333333333 |
| Azúcares | 3.33 | 3.66666666666667 |
| Base / presentación | ración 15.0 g | `base_declarada=100g`; ración texto 1 serving (30 g); cantidad vacía |

### 7.3 GTIN `00000000558617` — Butternut Squash Soup (Trader Joe’s)

| Campo | USDA | Open Food Facts |
|---|---|---|
| Nombre | SOUP | Butternut Squash Soup |
| Marca | vacío | Trader Joe's |
| Ingredientes | BUTTERNUT PUREE, WATER, ORGANIC SOYMILK (WATER, ORGANIC SOYBEANS), CANE SUGAR, SEA SALT, EXPELLER PRESSED CANOLA OIL, RICE FLOUR, NATURAL FLAVOR, ONION POWDER, GARLIC POWDER, GINGER POWDER. | Butternut puree, water, organic soymilk (water, organic soybeans), cane sugar, sea salt, expeller pressed canola oil, rice flour, natural flavor, onion powder, garlic powder, ginger powder. |
| Energía kcal | 38.0 | 37.5 |
| Energía kJ | vacío | vacío en la consulta guardada |
| Grasas | 0.83 | 0.625 |
| Proteínas | 0.83 | 0.833333333333333 |
| Azúcares | 1.67 | 3.75 |
| Base / presentación | ración 240.0 ml | presentación OFF vacía en comparación; **no está** en `openfoodfacts_1000.csv` (vino por consulta API) |

### 7.4 GTIN `00012000811630` — Mountain Dew

| Campo | USDA | Open Food Facts |
|---|---|---|
| Nombre | SODA | Mtn dew soda |
| Marca | MTN DEW | Mountain Dew |
| Ingredientes | CARBONATED WATER, HIGH FRUCTOSE CORN SYRUP, CONCENTRATED ORANGE JUICE, CITRIC ACID, NATURAL FLAVOR, SODIUM BENZOATE (PRESERVES FRESHNESS), CAFFEINE, SODIUM CITRATE, GUM ARABIC, ERYTHORBIC ACID (PRESERVES FRESHNESS), CALCIUM DISODIUM EDTA (TO PROTECT FLAVOR), YELLOW 5. | **vacío en nuestros datos guardados** |
| Energía kcal | 47.0 | 47.222222222222 |
| Energía kJ | vacío | vacío en consulta |
| Grasas | 0.0 | 0 |
| Proteínas | 0.0 | 0 |
| Azúcares | 12.8 | 12.777777777778 |
| Base / presentación | ración 360.0 MLT | presentación OFF vacía |

**Sobre ingredientes OFF vacíos:** el producto **no** está en `openfoodfacts_1000.csv`. En `resultados_consultas_gtin.csv` (`origen_registro=api_producto`) el campo `ingredientes_off` está vacío. No podemos afirmar desde el repo si OFF no tenía el dato o si la respuesta API no lo trajo en ese momento; lo riguroso es: **solicitado en la consulta de estudio, vacío en el registro guardado**.

### 7.5 GTIN `00034000069972` — Hershey’s Milk Chocolate (sustituto)

| Campo | USDA | Open Food Facts |
|---|---|---|
| Nombre | MILK CHOCOLATE, MILK | Hershey snack size |
| Marca | HERSHEY'S | Hershey's |
| Ingredientes | MILK CHOCOLATE (SUGAR, MILK, CHOCOLATE, COCOA BUTTER, MILK FAT, LEGITHIN (SOY), PGPR, NATURAL FLAVOR). | **vacío en consulta guardada** |
| Energía kcal | 500.0 | 500 |
| Energía kJ | vacío | 2203.84615384616 (en consulta) |
| Grasas | 26.9 | 26.923076923077 |
| Proteínas | 7.69 | 7.6923076923077 |
| Azúcares | 57.7 | 57.692307692308 |
| Base / presentación | ración 26.0 GRM | presentación OFF vacía |

Nota de selección: sustituye al GTIN `00000003422007`, donde OFF tenía 2880 kcal (error confirmado &gt;900). Documentado en `ejemplos_productos_comparados.csv`.

---

## 8. Limitaciones y trabajo pendiente

### 8.1 Qué NO hace todavía el prototipo

- PostgreSQL / Neo4j
- Streamlit / Power BI
- Programación automática de ejecuciones (cron/Airflow)
- Historial de cambios de fichas
- Registro formal de ejecuciones (run log con timestamps, duración, git commit)

### 8.2 Sesgos y problemas técnicos a documentar

- Muestras **dirigidas por términos/categorías**, no aleatorias ni estratificadas sobre toda la base.
- OFF ordenado por popularidad de escaneos → sesgo hacia productos más escaneados.
- Límite 60 ítems/término → no cubre el catálogo completo de cada categoría.
- Casi nulo solape entre las dos muestras CSV (2 GTIN) pese a alto solape al buscar USDA en OFF global.
- `categoria` OFF vacía en la muestra API pese a solicitarse.
- USDA kJ vacío al 100 % en la muestra pese a solicitar nutrient 268.
- La API OFF se saturó (429/503) con consultas 1x1; el completado fiable fue por exportación.
- Varios procesos concurrentes pueden corromper el CSV de progreso si se lanzan a la vez.

---

## Cómo reproducir cada cifra

```powershell
cd C:\Users\G6143\Desktop\TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1

# Inventario filas/columnas y resumen rápido
python src/resumen_estudio.py

# Cobertura y estudio
# (ya materializado; regenerar con:)
# python src/estudiar_fuentes.py

# Calidad
# python src/analizar_calidad.py
python -c "import pandas as pd; inc=pd.read_csv('data/processed/incidencias_calidad.csv', dtype=str); print(len(inc)); print(inc['regla'].value_counts().to_string()); print(inc.groupby(['fuente','id_fuente']).ngroups)"

# Cruce CSV = 2
python -c "import pandas as pd; print(pd.read_csv('data/processed/estudio_fuentes/coincidencias_gtin.csv', dtype=str))"

# Búsqueda dirigida
python -c "import pandas as pd; c=pd.read_csv('data/processed/estudio_fuentes/resultados_consultas_gtin.csv', dtype=str); print(c['resultado'].value_counts())"

# Identidades
python -c "import pandas as pd; c=pd.read_csv('data/processed/estudio_fuentes/comparacion_productos_coincidentes.csv', dtype=str); print(c['clase_identidad'].value_counts())"

# Tamaño exportación
python -c "from pathlib import Path; p=Path('data/processed/estudio_fuentes/en.openfoodfacts.org.products.csv.gz'); print(p.stat().st_size)"

# Versiones
python -c "import sys; print(sys.version)"
python -m pip freeze
```

---

## Cierre: qué coincidió con lo esperado y qué no

1. USDA 1680 y OFF 1020: **confirmado**.  
2. Incidencias 680 y productos afectados 593: **confirmado**.  
3. kcal/kJ 269 = 23+126+120: **confirmado**.  
4. Coberturas nombre/marca/ingredientes/nutrición/kJ citadas: **confirmadas**.  
5. Cruce CSV = 2 GTIN: **confirmado**.  
6. 1617 válidos USDA, 1409 encontrados, 208 no, 0 pendientes: **confirmado**.  
7. 1321 / 77 / 11 identidades: **confirmado**.  
8. Fecha/versión exacta del dump OFF en origen: **NO DISPONIBLE** (sí hay tamaño y filas locales).  
9. Tiempo medio API 1x1 con log formal: **NO DISPONIBLE** (solo evidencia parcial de terminal).  
10. Memoria pico del barrido CSV: **NO DISPONIBLE**; tiempo de barrido medido: **44,69 s**.
