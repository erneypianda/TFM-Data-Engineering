# Estudio de fuentes: metodología, coincidencias GTIN y criterios de identidad

Documento orientado a justificar ante el tutor:

1. Cómo se seleccionaron las muestras.
2. Por qué los CSV iniciales solo comparten **2 GTIN**.
3. Cómo se llegaron a **1.409** coincidencias a partir de **1.617** GTIN USDA válidos.
4. Qué significan las clases *compatible*, *dudosa* e *incompatible*.

**Principios de este documento**

- No se inventan cifras: se citan CSV y scripts del repositorio.
- Las muestras **no** representan el universo completo de USDA ni de Open Food Facts.
- El **87,1 %** (1.409 / 1.617) es un resultado **de esta muestra**, no de toda USDA.
- No se fusionan fichas de productos entre fuentes.

Archivos de evidencia principales:

| Archivo | Contenido |
|---|---|
| `data/raw/usda_1000.csv` | Muestra USDA Branded |
| `data/raw/openfoodfacts_1000.csv` | Muestra Open Food Facts (EE. UU.) |
| `data/processed/estudio_fuentes/coincidencias_gtin.csv` | Análisis A (2 GTIN) |
| `data/processed/estudio_fuentes/resultados_consultas_gtin.csv` | Análisis B (1.617 consultas) |
| `data/processed/estudio_fuentes/comparacion_productos_coincidentes.csv` | Clasificación de identidad (1.409) |
| `data/processed/estudio_fuentes/ejemplos_productos_comparados.csv` | 5 ejemplos detallados |
| `modo resumen de estudiar_fuentes.py` | Resumen de métricas |
| `src/extraer_datos.py (modo usda)`, `src/extraer_datos.py (modo off)` | Criterios de extracción |
| `src/estudiar_fuentes.py` | Análisis A/B y reglas de identidad |

---

## 1. Cómo se seleccionaron los productos

### 1.1 USDA Branded (`extraer_datos.py (modo usda)`)

Comprobable en el código:

| Criterio | Valor en el script |
|---|---|
| API | `GET /fdc/v1/foods/search` |
| Filtro de tipo | Solo `dataType=Branded` |
| Objetivo mínimo | 1.000 productos únicos |
| Tope por término | 60 |
| Página | 50 resultados; máximo 4 páginas por término |
| Deduplicación | Por `fdcId` y por `gtinUpc` |
| Fecha de descarga en el CSV | `2026-11-17` |

Términos de búsqueda (28 categorías alimentarias): yogurt, cheese, milk, bread, breakfast cereal, cookies, chocolate, potato chips, pasta, rice, soup, tomato sauce, fruit juice, soda, coffee, tea, frozen pizza, ice cream, peanut butter, jam, canned beans, canned tuna, chicken, sausage, granola bar, crackers, salad dressing, olive oil.

**Resultado medido en el CSV:** 1.680 filas = **28 términos × 60 productos**.  
El nombre del archivo (`usda_1000.csv`) refleja el objetivo mínimo del script (≥ 1.000), no el tamaño final.

### 1.2 Open Food Facts (`extraer_datos.py (modo off)`)

Comprobable en el código:

| Criterio | Valor en el script |
|---|---|
| API | `GET /api/v2/search` |
| País | `countries_tags_en=united-states` (alineado con USDA) |
| Orden | `sort_by=unique_scans_n` (más escaneados primero) |
| Objetivo / tope | 1.000 / 60 por categoría |
| Pausa | ~7 s entre peticiones (límite ~10/min) |
| Deduplicación | Por código de barras |
| Fecha de descarga en el CSV | `2026-11-17` |

El script define **28** categorías (`yogurts`, `cheeses`, `milks`, …).

**Resultado medido en el CSV:** 1.020 filas = **17 categorías × 60 productos**.

Categorías configuradas en el código que **no aparecen** en `openfoodfacts_1000.csv`:

`beans`, `canned-fishes`, `cereal-bars`, `cheeses`, `chicken-meats`, `crackers`, `jams`, `olive-oils`, `salad-dressings`, `sausages`, `teas`.

**Qué se puede afirmar y qué no**

- **Sí:** el script, tras reintentos fallidos (p. ej. HTTP 429/503), pasa a la siguiente categoría y **no inventa filas**.
- **No documentado en un log persistente del repo:** el motivo exacto categoría a categoría (error concreto de cada una). Solo se observa el resultado final: 11 de las 28 no están en el CSV.

### 1.3 Por qué se eligió este diseño de muestra

Justificación metodológica coherente con el código:

1. **Diversidad temática:** varias categorías alimentarias, no un único tipo de producto.
2. **Comparabilidad geográfica:** OFF filtrado a Estados Unidos frente a USDA Branded.
3. **Tamaño manejable** para calidad de datos y estudio de coincidencias, sin pretender cobertura poblacional.
4. **Reproducibilidad:** parámetros fijos en los scripts; CSV raw conservados sin regenerar.

---

## 2. Análisis A: por qué solo 2 GTIN entre los CSV iniciales

### 2.1 Qué es el análisis A

En `estudiar_fuentes.py`:

1. Se normaliza cada código a GTIN-14 **solo si** es válido (longitud 8/12/13/14 y dígito de control GS1 correcto).
2. Se toman los conjuntos de GTIN válidos únicos de cada CSV.
3. Se calcula la **intersección**.

No se consulta ninguna API externa en este paso.

### 2.2 Resultado verificado

| Métrica | Valor | Fuente |
|---|---:|---|
| GTIN válidos únicos USDA | 1.617 | modo resumen de estudiar_fuentes.py |
| GTIN válidos únicos OFF (muestra) | 1.000 | idem |
| GTIN en ambos CSV | **2** | `coincidencias_gtin.csv` |
| % sobre USDA válidos | 0,12 % | resumen |
| % sobre OFF válidos | 0,20 % | resumen |

Los 2 GTIN:

| GTIN-14 | Producto (referencia) |
|---|---|
| `00074570034000` | Häagen-Dazs Coffee Ice Cream |
| `09421901881160` | Peanut Butter (Pic's) |

### 2.3 Por qué el solape es tan bajo (explicación, no fallo)

Los dos CSV son **muestras independientes**:

- USDA se construye con búsquedas de texto (`query`) sobre Branded.
- OFF se construye con `categories_tags_en` + país EE. UU. + orden por escaneos.
- Tope de 60 por categoría → cada fuente ve un “recorte” distinto del catálogo.
- No hay muestreo emparejado por GTIN: **no se diseñó** para maximizar la intersección entre CSV.

Por tanto, **2 coincidencias entre CSV no significa** que USDA y Open Food Facts apenas compartan productos en general. Solo significa que **estas dos muestras concretas** casi no se solapan.

Eso motiva el análisis B.

---

## 3. Análisis B: de 1.617 GTIN USDA a 1.409 coincidencias

### 3.1 Pregunta del análisis B

> De los GTIN válidos de **nuestra muestra USDA**, ¿cuántos existen en Open Food Facts (base amplia), aunque no estén en nuestro CSV OFF de 1.020 productos?

### 3.2 Método usado (comprobable)

Script: `estudiar_fuentes.py`.

1. Lista los 1.617 GTIN USDA válidos únicos.
2. Reanuda desde `resultados_consultas_gtin.csv` si ya hay resultados (no repite códigos ya resueltos).
3. Completa **pendientes** cruzando con la **exportación CSV oficial** de Open Food Facts (`en.openfoodfacts.org.products.csv.gz`, ~1,5 GB).
4. Marca cada GTIN como `encontrado` o `no_encontrado` (en el CSV final no quedan `error_consulta` ni `pendiente_detalle`).

Importante: el CSV de progreso **mezcla fases**. No todas las 1.617 filas salieron de la exportación; una parte se resolvió antes por API de producto y se conservó al reanudar.

**Canal con el que se resolvió cada una de las 1.617 consultas**  
Campo: `origen_registro` en `resultados_consultas_gtin.csv` (medido; cruce `origen_registro` × `resultado`):

| `origen_registro` | encontrado | no_encontrado | Total | Qué significa |
|---|---:|---:|---:|---|
| `exportacion_csv` | **800** | 123 | **923** | Cruce con el volcado oficial CSV.gz |
| `api_producto` | **609** | 79 | **688** | Fase previa: API de producto OFF (`http_status=200`) |
| `archive_previo` | 0 | 6 | **6** | Semilla desde experimento archivado |
| **Total** | **1.409** | **208** | **1.617** | |

Comprobación auxiliar en encontrados: `http_status=export_csv` → 800; `http_status=200` → 609. Cuadra con la tabla.

Por tanto, de las **1.409 coincidencias (encontrados)**:

- **800** vienen de la **exportación CSV oficial**
- **609** vienen de **consultas API anteriores**
- **0** de `archive_previo` (esas 6 filas son solo `no_encontrado`)

No se ha vuelto a descargar la exportación para redactar este documento: se leen los CSV ya guardados.

### 3.3 Resultado verificado (totales, sin cambiar el desglose)

| Resultado | n |
|---|---:|
| `encontrado` | **1.409** (= 800 export + 609 API) |
| `no_encontrado` | **208** (= 123 export + 79 API + 6 archive) |
| Total consultas | **1.617** |

Cálculo de la muestra:

\[
\frac{1409}{1617} \approx 87{,}1\%
\]

**Interpretación correcta:** entre los GTIN válidos de **esta muestra USDA**, el 87,1 % aparece en Open Food Facts (según el cruce realizado por API previa y/o exportación).  
**Interpretación incorrecta:** “el 87,1 % de todos los productos USDA está en OFF”.  
**Tampoco es correcto** decir que las 1.409 salieron “solo” de la exportación o “solo” de la API.

### 3.4 Relación con el análisis A (otro campo: no confundir)

En `comparacion_productos_coincidentes.csv` existe **otro** campo, `origen_coincidencia`, distinto de `origen_registro`:

| Concepto | Campo / archivo | n |
|---|---|---:|
| Coincidencias solo entre nuestros CSV (A) | `coincidencias_gtin.csv` | 2 |
| Coincidencias USDA ↔ OFF amplio (B, encontrados) | `resultado=encontrado` | 1.409 |
| De esas 1.409, etiquetadas `interseccion_csv` | `origen_coincidencia` | 2 |
| De esas 1.409, etiquetadas `consulta_api_off` | `origen_coincidencia` | 1.407 |

**Matiz de nomenclatura (evidencia en código):**  
`origen_coincidencia=consulta_api_off` **no** significa “solo API”. En `comparar_coincidencias()` se usa esa etiqueta para casi todos los encontrados del análisis B que no están en la intersección de CSV locales. Esos 1.407 incluyen tanto hallazgos `api_producto` como `exportacion_csv`. El desglose real API vs exportación es el de la sección 3.2 (`origen_registro`).

Las 2 del análisis A están incluidas en las 1.409; el resto proviene del cruce con OFF más allá de la muestra OFF local.

---

## 4. Criterios exactos de clasificación de identidad

Tras localizar un mismo GTIN en ambas fuentes, el script **no fusiona** fichas. Aplica `clasificar_identidad()` en `estudiar_fuentes.py`.

### 4.1 Preparación de textos (nombres y marcas)

1. Minúsculas, `&` → `and`, se quitan signos; se colapsan espacios.
2. Se parten en tokens.
3. Se descartan tokens de longitud &lt; 3 y palabras genéricas:  
   `the`, `and`, `with`, `de`, `la`, `el`, `los`, `las`, `y`.
4. `solapan(a, b) = True` si la intersección de tokens útiles no es vacía.  
   Si alguno no tiene tokens útiles → `False`.

Si falta el nombre (o la marca) en una de las dos fuentes, el solape correspondiente queda como `None` (no se puede decidir).

### 4.2 Señales nutricionales

Se marca “gran diferencia” si ambos valores existen y:

| Campo | Margen absoluto |
|---|---:|
| grasas | &gt; 5 |
| proteínas | &gt; 5 |
| azúcares | &gt; 5 |
| energía kcal | &gt; 50 |

Si falta un valor, esa pareja **no** cuenta como diferencia.

`diffs` = lista de campos con gran diferencia. Se usa sobre todo el umbral **`len(diffs) >= 3`**.

### 4.3 Árbol de decisión (orden exacto del código)

| Orden | Condición | Clase | Motivo (texto del script) |
|---|---|---|---|
| 1 | nombres no solapan **y** marcas no solapan | `identidad_incompatible` | Nombre y marca no compatibles pese a compartir GTIN |
| 2 | nombres no solapan **y** ambas marcas informadas **y** marcas no solapan | `identidad_incompatible` | Marcas distintas y nombres sin solape |
| 3 | ≥ 3 nutrientes con gran diferencia **y** nombres no solapan | `identidad_incompatible` | Varios nutrientes muy distintos y nombres sin solape |
| 4a | (nombres solapan **o** marcas solapan) **y** ≥ 3 diffs | `identidad_dudosa` | Hay solape comercial, pero varios nutrientes discrepan mucho |
| 4b | (nombres solapan **o** marcas solapan) **y** &lt; 3 diffs | `identidad_compatible` | Mismo GTIN e información comercial compatible |
| 5 | falta nombre en USDA o en OFF | `identidad_dudosa` | Faltan nombres para confirmar la identidad comercial |
| 6 | resto | `identidad_dudosa` | Datos insuficientes o parcialmente contradictorios |

### 4.4 Qué significa cada clase

| Clase | Significado operativo |
|---|---|
| **identidad_compatible** | Mismo GTIN y, según las reglas automáticas, nombre y/o marca compatibles, sin un bloque grande de discrepancias nutricionales (≥ 3). **No** implica que las fichas sean idénticas ni que deban fusionarse. |
| **identidad_dudosa** | Mismo GTIN, pero hay solape comercial con muchas discrepancias nutricionales, o faltan datos (p. ej. nombres), o la evidencia es contradictoria/insuficiente. Requiere revisión humana si se usara en producción. |
| **identidad_incompatible** | Mismo GTIN, pero las reglas detectan fuerte evidencia de fichas comerciales distintas (nombres/marcas sin solape y/o nutrientes muy distintos sin solape de nombre). Sugiere posible reutilización errónea del código, versiones distintas mal etiquetadas, o datos cruzados. |

### 4.5 Resultado verificado de la clasificación

| Clase | n | % sobre 1.409 |
|---|---:|---:|
| `identidad_compatible` | **1.321** | 93,8 % |
| `identidad_dudosa` | **77** | 5,5 % |
| `identidad_incompatible` | **11** | 0,8 % |
| **Total** | **1.409** | 100 % |

Desglose de motivos en dudosas (medido en el CSV):

| Motivo | n |
|---|---:|
| Hay solape comercial, pero varios nutrientes discrepan mucho | 51 |
| Datos insuficientes o parcialmente contradictorios | 20 |
| Faltan nombres para confirmar la identidad comercial | 6 |

---

## 5. ¿Quién clasificó: Cursor o el código?

**La clasificación de las 1.409 coincidencias es automática:** la ejecuta `clasificar_identidad()` al correr `python src/estudiar_fuentes.py`. El resultado queda en `comparacion_productos_coincidentes.csv`.

Cursor (y herramientas de asistencia al desarrollo) **ayudaron a escribir y depurar** ese código y las reglas. **No** sustituyen una revisión humana producto a producto de las 1.409 filas.

Sobre los **5 ejemplos** de `ejemplos_productos_comparados.csv`:

- Su `clase_identidad` coincide con la salida automática de las reglas.
- Las columnas de notas (`nota_seleccion`, `observacion`, etc.) documentan **cómo se eligieron esos ejemplos para el informe** (p. ej. incluir los 2 del análisis A; sustituir un Hershey con 2880 kcal imposibles en OFF por el GTIN `00034000069972`).
- Eso **no** equivale a afirmar que un humano revalidó manualmente las 1.409 clasificaciones.

**No inventado en este documento:** ninguna auditoría humana exhaustiva adicional que no esté evidenciada en los archivos del repo.

---

## 6. Ejemplos reales extraídos de los datos

### 6.1 Compatibles (de `ejemplos_productos_comparados.csv`)

| # | GTIN-14 | USDA (nombre / marca) | OFF (nombre / marca) | kcal USDA → OFF | Nota breve |
|---|---|---|---|---|---|
| 1 | `00074570034000` | COFFEE ICE CREAM / HAAGEN-DAZS | Coffee Ice Cream / Häagen-Dazs | 234 → 248,06 | También en análisis A |
| 2 | `09421901881160` | PEANUT BUTTER / (marca vacía) | Peanut Butter - Smooth / Pic's | 567 → 603,89 | También en análisis A; marca solo en OFF |
| 3 | `00000000558617` | SOUP / (vacía) | Butternut Squash Soup / Trader Joe's | 38 → 37,5 | Nombre USDA genérico |
| 4 | `00012000811630` | SODA / MTN DEW | Mtn dew soda / Mountain Dew | 47 → 47,22 | Muy alineado nutricionalmente |
| 5 | `00034000069972` | MILK CHOCOLATE / HERSHEY'S | Hershey snack size / Hershey's | 500 → 500 | Elegido frente a otro GTIN Hershey con kcal OFF incoherentes |

### 6.2 Incompatibles (todas las 11 del CSV de comparación)

Ejemplos ilustrativos:

| GTIN-14 | USDA | OFF | Motivo automático |
|---|---|---|---|
| `00016000224650` | Cheerios Breakfast Cereal / Cheerios | Protein Wheaties / Wheaties | Nombre y marca sin solape |
| `00000020004316` | ICE CREAM / (vacía) | Hot & Spicy Chicken Chunks / fresh & easy | ≥ 3 nutrientes distintos y nombres sin solape |
| `00040000422082` | CHOCOLATE-ON-CHOCOLATE… / 3 MUSKETEERS | 3 Musketeers / Mars | Nombre y marca sin solape (según tokens del script) |
| `00857755004728` | SODA / ORIGINAL NEW YORK SELTZER | Black cherry / La Bottleworks Inc. | Nombre y marca sin solape |

Estas filas muestran que **compartir GTIN no garantiza** la misma ficha comercial en ambas fuentes.

### 6.3 Dudosas (ejemplos)

| GTIN-14 | Situación | Motivo automático |
|---|---|---|
| `00008982000216` | Nombres/marcas solapan, pero ≥ 3 nutrientes discrepan | Solape comercial con fuerte discrepancia nutricional |
| `00000020004200` | ICE CREAM vs Celery Fingers; marca USDA vacía | Datos insuficientes o parcialmente contradictorios |
| `00008346048953` | Peanut Butter con solape de nombre y 4 diffs nutricionales | Solape comercial + nutrientes muy distintos |

---

## 7. Limitaciones (explícitas)

1. **Muestras, no población.** Ni USDA ni OFF completos.
2. **El 87,1 % no se generaliza** fuera de los 1.617 GTIN de esta muestra USDA.
3. **Análisis A ≠ cobertura real entre bases:** solo mide solape entre dos CSV locales.
4. **Reglas heurísticas:** el solape por tokens puede fallar (sinónimos, marcas matrices vs submarcas, nombres genéricos tipo `SODA` / `SOUP`).
5. **Márgenes nutricionales fijos** (5 g / 50 kcal): no modelan incertidumbre de etiqueta ni bases 100 g vs 100 ml de forma exhaustiva en esta clasificación.
6. **OFF muestra incompleta respecto al plan:** 17/28 categorías en el CSV final.
7. **Exportación OFF:** el cruce B depende de la versión del volcado guardada en el proyecto; no se regenera aquí.
8. **Sin fusión:** incluso las identidades compatibles se conservan como fichas separadas.
9. **Sin revisión humana masiva** de las 1.409 clases: la evidencia es el código + los CSV de salida.

---

## 8. Resumen ejecutivo para el tutor

| Pregunta | Respuesta breve basada en evidencia |
|---|---|
| ¿Cómo se eligieron los productos? | Búsquedas por categorías (USDA texto / OFF tags), EE. UU. en OFF, tope 60/categoría, solo Branded en USDA, sin inventar datos. |
| ¿Por qué solo 2 GTIN entre CSV? | Muestras independientes y pequeñas; el muestreo no estaba emparejado por código. |
| ¿De dónde salen las 1.409? | Análisis B sobre OFF amplio (no solo el CSV OFF de 1.020): **800** por exportación CSV oficial + **609** por API de producto previa (`origen_registro`). |
| ¿Qué es compatible / dudosa / incompatible? | Reglas automáticas de solape de tokens + umbrales nutricionales (§4). |
| ¿Lo clasificó una persona o Cursor “a mano”? | **No.** Lo clasifica el script. Cursor ayudó a desarrollar el código. |

---

## 9. Cómo reproducir las cifras (sin redescarga masiva)

```powershell
cd ruta\al\proyecto   # carpeta TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
python src/estudiar_fuentes.py resumen
# Opcional (usa el progreso ya guardado; no debe repetir las 1.617 si ya están resueltas):
python src/estudiar_fuentes.py
```

Comprobación realizada al preparar este documento (lectura de CSV existentes, sin redescargar el `.csv.gz`):

- USDA 1.680 · OFF 1.020  
- Análisis A: 2  
- Consultas: 1.617 = 1.409 encontrados + 208 no encontrados  
- Identidades: 1.321 / 77 / 11  
