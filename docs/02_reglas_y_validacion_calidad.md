# Reglas y validación de calidad de datos

Documento para responder a las observaciones del tutor sobre **calidad de datos**.

**Aviso importante**

- Las **680 incidencias** son **alertas automáticas** del script `analizar_calidad.py`.
- **No** se afirma aquí que las 680 sean errores reales confirmados.
- La muestra de 40 casos ya está revisada. El resultado y la procedencia de cada decisión están en la sección «Resultados de la revisión (18/12/2026)».
- Este documento **no inventa** revisiones humanas. Donde no hubo captura suficiente, la valoración es `indeterminada`.
- Una alerta `correcta` puede confirmar una incoherencia o una anomalía justificada. Los umbrales experimentales siguen documentados como limitación.

Archivos de evidencia:

| Archivo | Uso |
|---|---|
| `src/analizar_calidad.py` | Reglas y umbrales |
| `data/processed/incidencias_calidad.csv` | 680 alertas |
| `data/processed/productos_normalizados.csv` | Productos + estado |
| `data/processed/resumen_calidad.csv` | Resumen por regla |
| `data/processed/validacion_manual.csv` | Muestra revisada de 40 alertas: 30 correcta, 10 indeterminada, 0 falso positivo |
| `src/validacion_manual.py (modo preparar)` | Regenera la muestra de forma reproducible |

---

## 1. Recuentos comprobados automáticamente

Leídos de los CSV actuales (sin cambiar reglas ni regenerar con datos distintos):

| Métrica | Valor esperado (informe) | Valor medido | ¿Coincide? |
|---|---:|---:|---|
| Incidencias totales | 680 | **680** | Sí |
| Productos afectados (`fuente` + `id_fuente` únicos) | 593 | **593** | Sí |
| Alertas `kj_kcal_*` | 269 | **269** | Sí |
| `kj_kcal_conversion_imposible` | 23 | **23** | Sí |
| `kj_kcal_inconsistencia_grave` | 126 | **126** | Sí |
| `kj_kcal_diferencia_moderada` | 120 | **120** | Sí |

Desglose adicional medido:

| Tipo | n |
|---|---:|
| `anomalia_revision` | 299 |
| `dato_faltante` | 255 |
| `error_verificable` | 126 |

| Fuente | n incidencias |
|---|---:|
| Open Food Facts | 417 |
| USDA | 263 |

**Nota:** las 269 alertas `kj_kcal_*` están **todas en Open Food Facts**. En esta muestra USDA Branded, `energia_kj` llega vacía → no se puede formar el ratio kJ/kcal.

---

## 2. Inventario de reglas implementadas

Tipos usados por el script:

- `error_verificable` — incumple un criterio objetivo comprobables en la ficha.
- `dato_faltante` — falta información.
- `anomalia_revision` — sospechoso; conviene revisión humana (no implica error seguro).

### 2.1 Código de barras (`regla_codigo` + `regla_codigos_repetidos`)

| Regla | Tipo | Qué comprueba | Por qué genera incidencia | En la muestra actual |
|---|---|---|---|---|
| `codigo_vacio` | dato_faltante | Código vacío | Sin identificador comercial | 0 |
| `codigo_no_numerico` | error_verificable | Contiene no dígitos | Un GTIN solo admite dígitos | 0 |
| `codigo_longitud_invalida` | error_verificable | Longitud ∉ {8,12,13,14} | Formato GTIN inválido | 50 |
| `codigo_digito_control` | error_verificable | Dígito GS1 incorrecto | Fallo del algoritmo de control | 33 |
| `codigo_repetido` | anomalia_revision | Mismo GTIN-14 > 1 vez en la fuente | Posible duplicado o variantes | 0 |

### 2.2 Textos (`regla_textos`)

| Regla | Tipo | Qué comprueba | En muestra |
|---|---|---|---:|
| `nombre_vacio` | dato_faltante | Nombre vacío | 15 |
| `ingredientes_vacios` | dato_faltante | Ingredientes vacíos | 60 |

### 2.3 Valores y unidades (`regla_valores_numericos`, `regla_unidades`)

| Regla | Tipo | Qué comprueba | En muestra |
|---|---|---|---:|
| `valor_no_numerico` | error_verificable | Texto no convertible a número | 0 |
| `valor_negativo` | error_verificable | Nutriente &lt; 0 | 0 |
| `unidad_no_informada` | anomalia_revision | Hay valor sin unidad | 0 |
| `unidad_desconocida` | anomalia_revision | Unidad no está en el diccionario | 0 |
| `unidad_incompatible` | anomalia_revision | Unidad ≠ la esperada del campo | 0 |
| `base_referencia_desconocida` | anomalia_revision | No se sabe si es por 100 g o 100 ml | 41 |

Unidades esperadas: grasas/proteínas/azúcares → `g`; energía → `kcal` / `kj`.

### 2.4 Máximos nutricionales (`regla_maximos`)

Solo si el valor es **comparable** (unidad correcta y base conocida):

| Regla | Tipo | Umbral | En muestra |
|---|---|---|---:|
| `macronutriente_mayor_100` | error si base 100 g; anomalía si 100 ml | valor &gt; 100 | 9 |
| `suma_macronutrientes_mayor_100` | igual | grasas+proteínas+azúcares &gt; 100 | 5 |

**Por qué:** por 100 g, superar 100 g de un macro (o de la suma de esos tres) es físicamente imposible. Por 100 ml puede haber densidades &gt; 1 g/ml → se marca como anomalía, no como error duro.

### 2.5 Energía vs macros y vs kJ (`regla_energia`)

Constantes en el código:

| Constante | Valor | Uso |
|---|---:|---|
| `TOLERANCIA_ENERGIA` | 0,7 | kcal muy por debajo de la mínima Atwater |
| `MARGEN_ENERGIA_KCAL` | 20 | Exige también un hueco absoluto &gt; 20 kcal |
| `FACTOR_KJ_POR_KCAL` | 4,184 | Conversión teórica |
| `RATIO_KJ_KCAL_MIN` | 3,9 | Límite inferior de banda |
| `RATIO_KJ_KCAL_MAX` | 4,5 | Límite superior de banda |
| `DIFF_GRAVE_PCT` | 15 | Separa grave vs moderada |

| Regla | Tipo | Condición | En muestra |
|---|---|---|---:|
| `energia_mayor_900_kcal` | error (100 g) / anomalía (100 ml) | kcal &gt; 900 | 6 |
| `energia_baja_vs_macros` | anomalia_revision | ver §3.1 | 12 |
| `kj_kcal_conversion_imposible` | error_verificable | ver §3.2 | 23 |
| `kj_kcal_inconsistencia_grave` | anomalia_revision | ver §3.2 | 126 |
| `kj_kcal_diferencia_moderada` | anomalia_revision | ver §3.2 | 120 |

### 2.6 Completitud nutricional (`regla_informacion_nutricional`)

| Regla | Tipo | Condición | En muestra |
|---|---|---|---:|
| `sin_informacion_nutricional` | dato_faltante | Faltan grasas, proteínas, azúcares y energía | 41 |
| `informacion_nutricional_incompleta` | dato_faltante | Falta alguno de esos bloques, pero no todos | 139 |

---

## 3. Detalle de las alertas kcal / kJ

### 3.1 Energía baja frente a macronutrientes

Fórmula de cota mínima (Atwater parcial; **no** usa carbohidratos totales):

\[
E_{min} = 9\cdot grasas + 4\cdot proteinas + 4\cdot azucares
\]

Se genera `energia_baja_vs_macros` si:

1. Existen kcal, grasas, proteínas y azúcares comparables, y  
2. `kcal < 0,7 · E_min`, y  
3. `(E_min - kcal) > 20`.

**Por qué:** la energía declarada no debería quedar muy por debajo de lo que ya aportan grasa + proteína + azúcar. Es una **anomalía** (puede haber errores de etiqueta, bases distintas, o azúcares vs carbohidratos), no un error matemático puro del tipo kJ/kcal.

### 3.2 Coherencia kcal ↔ kJ (las 269 alertas)

Solo si hay **kcal y kJ comparables** y `kcal > 0`:

\[
ratio = \frac{kJ}{kcal},\quad
esperado = kcal \times 4{,}184,\quad
diff\% = \frac{|kJ - esperado|}{esperado}\times 100
\]

**Paso 1 — ¿Fuera de banda?**

\[
fuera = (ratio < 3{,}9)\ \text{o}\ (ratio > 4{,}5)
\]

Si está dentro de la banda → **no** se genera incidencia kJ/kcal.

**Paso 2 — Si está fuera, ¿qué gravedad?**

| Clase | Regla | Condición adicional | Tipo |
|---|---|---|---|
| Imposible | `kj_kcal_conversion_imposible` | `ratio < 1` **o** `ratio > 10` **o** `kJ = 0` | error_verificable |
| Grave | `kj_kcal_inconsistencia_grave` | no imposible **y** `diff% > 15` | anomalia_revision |
| Moderada | `kj_kcal_diferencia_moderada` | no imposible **y** `diff% ≤ 15` | anomalia_revision |

**Lectura para el tutor**

- **Imposible:** el par kcal/kJ no puede ser una conversión razonable (p. ej. kJ≈kcal, kJ=0, o ratio absurdo).
- **Grave:** fuera de banda y lejos del valor esperado (&gt; 15 %).
- **Moderada:** fuera de banda pero la desviación porcentual es ≤ 15 % (posible redondeo, métodos distintos, o error menor).

**Limitación:** la regla no decide sola si el error está en kcal, en kJ o en ambos. Solo marca **inconsistencia entre los dos campos**.

Comprobación: \(23 + 126 + 120 = 269\).

---

## 4. Limitaciones de las reglas (no son “verdad absoluta”)

1. **Alerta ≠ error confirmado.** Especialmente `anomalia_revision`.
2. **USDA sin kJ en esta muestra:** las 269 alertas kJ/kcal no se pueden contrastar en USDA aquí.
3. **Base 100 g vs 100 ml:** si la base es desconocida, varios chequeos nutricionales no se aplican o se degradan a anomalía.
4. **Atwater parcial:** usa azúcares, no carbohidratos totales → puede haber falsas alarmas o no detectar otros problemas.
5. **No se corrigen valores:** el pipeline solo detecta; no reescribe nutrientes.
6. **Reglas con 0 incidencias ahora** siguen implementadas (`codigo_vacio`, `valor_negativo`, unidades, etc.): útiles si cambian los datos.

---

## 4bis. Qué necesita bibliografía y qué es umbral experimental

Clasificación **honesta** para el tutor (sin inventar citas que aún no están en el repo):

### A) Fundamento normativo / físico / estándar (citable; conviene citar en memoria)

| Regla o constante | Base | Notas |
|---|---|---|
| Longitudes GTIN 8/12/13/14 | Estándar GS1 | Formato de código de barras |
| `codigo_digito_control` | Algoritmo de control GS1 | Comprobable matemáticamente |
| `macronutriente_mayor_100` / `suma_…` (base 100 g) | Imposible físico por 100 g | Por 100 ml se degrada a anomalía |
| `energia_mayor_900_kcal` (base 100 g) | Cota ≈ grasa pura (~9 kcal/g × 100 g) | Lógica nutricional habitual |
| Factor `4,184` kJ/kcal | Conversión termodinámica estándar | 1 kcal ≈ 4,184 kJ |
| Factores 9 / 4 / 4 en Atwater | Sistema Atwater clásico (grasa/proteína/carbohidrato) | Ver matiz abajo |

### B) Adaptación experimental del prototipo (hay que declararlo así)

| Parámetro / regla | Valor | Por qué es experimental |
|---|---|---|
| Atwater con **azúcares** (no carbohidratos totales) | 9G+4P+4A | Cota mínima parcial; puede FP/FN |
| `TOLERANCIA_ENERGIA` | 0,7 | Heurística del pipeline |
| `MARGEN_ENERGIA_KCAL` | 20 | Heurística del pipeline |
| Banda `RATIO` kJ/kcal | 3,9 – 4,5 | Tolerancia operativa (~±7 % alrededor de 4,184), **no** norma legal citada |
| `DIFF_GRAVE_PCT` | 15 % | Separa grave vs moderada; umbral de diseño |
| Ratio “imposible” | &lt; 1 o &gt; 10, o kJ = 0 | Corte operativo para errores absurdos |
| Identidad: márgenes nutrientes | 5 g / 50 kcal; ≥ 3 diffs | Heurística comercial del estudio |
| Identidad: solape de tokens | longitud ≥ 3, stopwords | Heurística textual |

**Para esta segunda entrega:** basta con **declarar** A vs B con claridad. Citar Atwater/FAO/GS1 de forma formal puede hacerse en la memoria final; no bloquea el informe de avances si se reconoce el carácter experimental de B.

---

## 5. Muestra de 40 incidencias para revisión manual

### 5.1 Cómo se eligió (reproducible)

Script: `python src/validacion_manual.py (modo preparar)`

- Orden estable por `id_fuente`, `codigo_barras`, `campo`, `motivo`.
- Cupos fijos por (`fuente`, `regla`) documentados en el script.
- **No** usa azar → la misma entrada produce la misma muestra.

Distribución generada:

| Fuente | n |
|---|---:|
| Open Food Facts | 26 (22 energéticas kJ/kcal + 4 otras) |
| USDA | 14 |
| **Total** | **40** |

Energéticas en la muestra: 6 imposibles + 8 graves + 8 moderadas = **22**.

Todas las filas nacen con:

- `valoracion_humana = pendiente`
- `observaciones` y `fecha_revision` vacías
- `url_sugerida` rellenada como punto de partida (FDC o página OFF)
- `url_o_referencia` vacía para que el revisor anote la URL/ficha realmente usada

### 5.2 Cómo revisar cada incidencia

1. Abrir `url_sugerida` (o buscar el producto por código / `fdcId`).
2. Localizar el campo señalado (`campo`, `valor_observado`, `motivo`).
3. En casos kJ/kcal, anotar kcal y kJ de la ficha original y, si se quiere, recalcular  
   `ratio = kJ/kcal` y `diff%` frente a `kcal×4,184`.
4. Marcar `valoracion_humana`:
   - `correcta` — la alerta está justificada (hay un problema real en la ficha).
   - `falso_positivo` — la ficha es coherente / el caso no debería contarse como problema.
   - `indeterminada` — no se puede decidir (ficha ausente, ambigüedad, base poco clara).
   - `pendiente` — aún no revisada.
5. Completar `observaciones`, `url_o_referencia` y `fecha_revision` (AAAA-MM-DD).

### 5.3 Cómo calcular después la proporción de falsas alarmas

Cuando la muestra de 40 esté revisada (o el subconjunto ya valorado):

Sea:

- \(N\) = incidencias con valoración `correcta` o `falso_positivo` (excluir `pendiente` e `indeterminada` del denominador de tasa de FP, o reportarlas aparte).
- \(FP\) = número con `falso_positivo`.
- \(C\) = número con `correcta`.

Propuesta sencilla:

\[
\text{tasa de falsos positivos} = \frac{FP}{FP + C}
\]

\[
\text{tasa de acierto de la alerta} = \frac{C}{FP + C}
\]

Reportar también:

- % `indeterminada` sobre las 40 (limitación de la validación).
- Tasas **por regla** y **por tipo** (sobre todo separar `kj_kcal_*`).

**No extrapolación automática a las 680** sin justificar el diseño muestral; esta muestra es **orientativa** para el tutor, no un audit probabilístico completo.

Ejemplo de conteo en Pandas (cuando haya valoraciones):

```python
import pandas as pd

v = pd.read_csv("data/processed/validacion_manual.csv", dtype=str)
hechas = v[v["valoracion_humana"].isin(["correcta", "falso_positivo"])]
fp = (hechas["valoracion_humana"] == "falso_positivo").sum()
ok = (hechas["valoracion_humana"] == "correcta").sum()
print("Tasa FP:", fp / (fp + ok) if (fp + ok) else "sin casos decididos")
print(hechas.groupby("regla")["valoracion_humana"].value_counts())
```

---

## 6. Qué está comprobado automáticamente y qué falta a mano

### Comprobado automáticamente (este trabajo)

- Existencia y lógica de cada regla en `analizar_calidad.py`.
- Recuentos 680 / 593 / 269 = 23 + 126 + 120.
- Que las alertas kJ/kcal son solo OFF en esta muestra.
- Generación reproducible de `validacion_manual.csv`. Al crear la muestra, las 40 filas nacieron `pendiente`.

### Revisión manual de las 40 (hecha)

Las 40 filas ya tienen valoración. El recuento actual es **30 correcta**, **10 indeterminada** y **0 falso_positivo**. El detalle está en «Resultados de la revisión (18/12/2026)».

Sigue abierto:

- Las **10** filas `indeterminada` no están cerradas como error confirmado ni como falso positivo.
- La muestra de **20** productos sin alertas está revisada, pero ningún caso queda cerrado como falso negativo confirmado.
- La tasa de falsas alarmas solo puede calcularse sobre filas decididas (`correcta` o `falso_positivo`). Con 0 falsos positivos confirmados, esa tasa es 0 sobre 30 casos decididos; las 10 indeterminadas se reportan aparte.
- Opcional: ampliar la muestra si el tutor pide más potencia estadística.

### Validaciones anteriores en `archive/` (qué se puede aprovechar)

| Archivo histórico | Qué es | ¿Sirve como valoración humana FP/correcta? |
|---|---|---|
| `archive/data/processed/validacion_nutrientes.csv` | Comparación **automática** USDA↔OFF (diferencias numéricas) | **No** — no hay columna de juicio humano |
| `archive/data/processed/productos_con_alertas.csv` | Listados de alertas previos | **No** — son salidas de reglas, no revisión manual |
| `archive/resultados_antes/*` | Snapshot antes del split kJ/kcal | Útil para trazabilidad de reglas; **no** sustituye las 40 |

Conclusión: **no hay valoraciones humanas previas reutilizables** (`correcta`/`falso_positivo`). Lo aprovechable es la **metodología** y la **muestra actual** (`data/processed/validacion_manual.csv` + sección «Tabla de revisión» más abajo).

### Cómo se completaron las 40 (orden práctico usado)

1. Abrir la sección «Tabla de revisión (40 alertas)» más abajo o el CSV `data/processed/validacion_manual.csv` (ordenado por gravedad).
2. Empezar por lo más objetivo: `kj_kcal_conversion_imposible` (6) y códigos (`codigo_*`, 5).
3. Seguir con graves (8), moderadas (8), anomalías y faltantes.
4. En cada caso: abrir `url_ficha_original`, contrastar el campo y anotar en `validacion_manual.csv`:
   - `valoracion_humana` ∈ {`correcta`,`falso_positivo`,`indeterminada`}
   - `observaciones` + fecha
5. Calcular tasas FP solo sobre filas decididas (`docs/02` §5.3).

En el **segundo informe** (09/12/2026) la tabla todavía tenía filas `pendiente`. Ese estado ya no es el actual.

### No hecho (a propósito)

- No se han marcado valoraciones humanas inventadas.
- No se han cambiado reglas ni CSV originales de incidencias/productos.
- No se afirma que las 680 alertas sean errores reales.

---

## Resultados de la revisión (18/12/2026)

Hay **40** filas en `data/processed/validacion_manual.csv`. No hay falsos positivos confirmados. Si la evidencia no bastaba para confirmar una incoherencia ni para descartar la alerta, la valoración es `indeterminada`.

| Valoración | Filas | Quién decide |
|---|---:|---|
| correcta | 30 | 17 humanas (captura del 18/12/2026) y 13 automáticas con evidencia suficiente de la API |
| indeterminada | 10 | 1 humana (arroz `0054800423644`, captura) y 9 automáticas |
| falso_positivo | 0 | — |
| pendiente | 0 | — |

Las **10 decisiones humanas iniciales** se conservan: 9 `correcta` (cinco kJ/kcal imposibles, el pan BREAD en sus tres alertas y el ketchup grave `0013000052528`) y 1 `indeterminada`.

El 18/12/2026 se confirmaron con captura otras **ocho** alertas, ahora `correcta` porque la regla detectó una incoherencia o una anomalía justificada:

| id_fuente | Regla | Qué confirma la captura | Limitación que se conserva |
|---|---|---|---|
| `00014878` | `kj_kcal_diferencia_moderada` | 593,75 kcal y 2722 kJ; cociente 4,58 | El corte 3,9–4,5 es experimental |
| `00014885` | `kj_kcal_diferencia_moderada` | mismos 593,75 kcal y 2722 kJ | El corte 3,9–4,5 es experimental |
| `0009542425999` | `kj_kcal_diferencia_moderada` | 560 kcal y 2664 kJ; cociente 4,76 | El corte 3,9–4,5 es experimental |
| `0012000002304` | `kj_kcal_diferencia_moderada` | 41,67 kcal y 194 kJ por 100 ml; cociente 4,65 | El corte 3,9–4,5 es experimental |
| `0013764027220` | `kj_kcal_diferencia_moderada` | 275 kcal y 1245 kJ; cociente 4,53 | El corte 3,9–4,5 es experimental |
| `0013764028074` | `kj_kcal_diferencia_moderada` | 250 kcal y 1150 kJ; cociente 4,60 | El corte 3,9–4,5 es experimental |
| `0013000626057` | `kj_kcal_inconsistencia_grave` | 183 kcal y 902,2 kJ; diferencia 17,8 % | El corte del 15 % es experimental |
| USDA `2009474` | `energia_baja_vs_macros` | 70 kcal, 9 g de grasa y 5 g de proteína por ración; 250 kcal/100 g | Los factores 9, 4 y 0,7 son experimentales |

`correcta` aquí significa que la alerta estaba justificada como detección. No convierte el umbral experimental en una norma, ni confirma por sí sola un error del envase físico.

Los **cuatro** casos en los que `energy` cuadra con las kcal y `energy-kj` no, siguen `indeterminada`: la API no dice cuál de los dos muestra la tabla.

Cierres automáticos con evidencia suficiente (`correcta`): cinco GTIN que no cumplen GS1, dos raciones en MG o IU, y cuatro pares kcal/kJ en los que ambos campos coinciden y el cociente se aleja de 4,184 (3,40 o más de 5).

Azúcar ausente (dos aceites y el café nitro) e ingredientes vacíos del descafeinado y de un aceite siguen `indeterminada`. El nombre vacío `0016229901172` y el yogur `0015000047757` siguen `correcta`: la API trae nutrientes y, respectivamente, el nombre o la lista de ingredientes vacíos.

## Productos sin alerta

La muestra está en `data/processed/muestra_sin_alertas.csv` (10 USDA y 10 Open Food Facts, orden `sha256(fuente|id_fuente)`). Los 20 siguen con `estado_calidad = sin_incidencias`. Esta revisión no vuelve a ejecutar las mismas reglas.

Hay que separar dos comprobaciones:

- **CSV original.** USDA y Open Food Facts se contrastaron con `data/raw/` descargado el 17/11/2026 y con `productos_normalizados.csv`.
- **Ficha actual.** Las 10 fichas de Open Food Facts se consultaron el 20/12/2026. Las fichas USDA no se pudieron abrir ese día: FoodData Central respondió «Error loading food ID 2021679» y la API devolvió 404, también para un alimento de control. En USDA no hay contraste con la ficha viva.

Ningún caso queda cerrado como falso negativo confirmado. Un problema fuera del alcance de las reglas actuales no se cuenta como fallo de esas reglas.

Casos con la evidencia más clara de un posible problema no detectado:

| Producto | Dónde se vio | Qué se observó | Relación con las reglas |
|---|---|---|---|
| USDA `2658032` HERSHEY'S KISSES | CSV original | 469 kcal; grasa, proteína y azúcar ya equivalen a unas 503 kcal | Cerca de `energia_baja_vs_macros`, que exige bajar del 70 % de ese mínimo. No es un falso negativo confirmado: falta la ficha USDA viva y el umbral es experimental. |
| USDA `1913921` CHEESE, Kool Tart | CSV original | El nombre dice CHEESE; la categoría es bollería y los ingredientes son un relleno | Fuera del alcance: las reglas no comparan nombre, categoría e ingredientes. |
| OFF `0687456221045` Organic Granola Bites | Ficha actual 20/12/2026 | Lista rota: «DATS"», «COCDA», «NSHROOMS». La energía de la ración sí cuadra | Fuera del alcance: la regla solo mira si la lista está vacía. |
| OFF `00001526` sourdough | Ficha actual 20/12/2026 | La página avisa de que la nutrición está estimada; grasa, azúcar y almidón figuran a 0 | Fuera del alcance: un 0 cuenta como valor presente. No confirma un error de etiqueta. |
| OFF `0054800423309` Ready Rice | CSV original y ficha actual | El CSV guarda 673,2 kJ. La ficha del 20/12 muestra 668 kJ, coherente con 160 kcal. La API da 399 kcal por bolsa y la página, 390 | La regla kJ/kcal no saltó porque 673,2 / 159,72 ≈ 4,22 sigue dentro de 3,9–4,5. |
| OFF `4099100057904` ketchup | CSV original y ficha actual | El CSV no tiene kJ. La ficha actual muestra 492 kJ y 118 kcal, coherentes entre sí | La regla no se ejecutó por falta de kJ en el CSV. La ficha viva no muestra esa incoherencia. |
| OFF `5900749610339` Crunchy muesli | Ficha actual 20/12/2026 | Lista con erratas y frutas, verduras y legumbres al 129,9 % | Fuera del alcance de las reglas actuales. |
| OFF `0075706151011` pepperoni pizza | Ficha actual 20/12/2026 | La API da 330 kcal por ración de 126 g, coherente con 262 kcal/100 g. La página muestra 340 kcal | Discrepancia entre la página y la API. No es un falso negativo confirmado de nuestras reglas. |

Los otros productos de la muestra no aportaron una evidencia igual de clara. En USDA esa conclusión se limita al CSV original mientras FoodData Central no cargue las fichas.

## Tabla de revisión (40 alertas)

Regenerable con `python src/validacion_manual.py enriquecer` (sustituye el bloque entre marcadores; no inventa valoraciones humanas).

<!-- INICIO_TABLA_REVISION_40 -->

Fuente de verdad: `data/processed/validacion_manual.csv`.

**Importante:** las valoraciones humanas no se inventan en este script.

### 1_imposible — `kj_kcal_conversion_imposible` (error_verificable)

#### Caso 1: Tomato Ketchup NO SUGAR ADDED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000007993`
- **Código de barras:** `0013000007993`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000007993
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=17.0; energia_kcal=62.5; energia_kj=17.0; grasas=0.0; proteinas=0.0; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=62.5; kJ=17; ratio=0.2720; esperado=261.50 kJ; diff%=93.50%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 0.27; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 17 kJ y 62 kcal por 100 g, coinciden con el CSV. Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

#### Caso 2: CHICKEN & HOMESTYLE NOODLES

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0041196914016`
- **Código de barras:** `0041196914016`
- **URL ficha original:** https://world.openfoodfacts.org/product/0041196914016
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=983.0; energia_kcal=42.7509293680297; energia_kj=983.0; grasas=5.0; proteinas=15.0; azucares=3.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=42.7509; kJ=983; ratio=22.9937; esperado=178.87 kJ; diff%=449.56%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 22.99; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 983 kJ y 43 kcal por 100 g (el CSV guarda 42,75 kcal). Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

#### Caso 3: Ready Rice Spanish Style

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0054800423323`
- **Código de barras:** `0054800423323`
- **URL ficha original:** https://world.openfoodfacts.org/product/0054800423323
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1535.0; energia_kcal=84.0; energia_kj=1535.0; grasas=5.0; proteinas=7.0; azucares=4.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=84; kJ=1535; ratio=18.2738; esperado=351.46 kJ; diff%=336.75%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 18.27; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 1535 kJ y 84 kcal por 100 g, coinciden con el CSV. Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

#### Caso 4: Long Grain & Wild Rice Original Recipe

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0054800423644`
- **Código de barras:** `0054800423644`
- **URL ficha original:** https://world.openfoodfacts.org/product/0054800423644
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1478.0701754386; energia_kcal=142.857142857143; energia_kj=1478.0701754386; grasas=0.87719298245614; proteinas=8.7719298245614; azucares=1.75438596491228; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=142.857; kJ=1478.07; ratio=10.3465; esperado=597.71 kJ; diff%=147.29%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 10.35; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** indeterminada
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 597 kJ y 143 kcal por 100 g. El CSV contiene 1478,07 kJ y 142,86 kcal. Los datos detallados muestran 200 kcal por ración de 57 g. Posible incoherencia entre campos o bases nutricionales; queda pendiente contrastar la API y el etiquetado original. No se cierra como error publicado ni como falso positivo.

#### Caso 5: Mini Ravioli Beef Ravioli in Tomato & Meat Sauce

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0064144043064`
- **Código de barras:** `0064144043064`
- **URL ficha original:** https://world.openfoodfacts.org/product/0064144043064
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1349.0; energia_kcal=75.2941176470588; energia_kj=1349.0; grasas=8.0; proteinas=9.0; azucares=5.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=75.2941; kJ=1349; ratio=17.9164; esperado=315.03 kJ; diff%=328.21%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 17.92; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 1349 kJ y 75 kcal por 100 g (el CSV guarda 75,29 kcal). Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

#### Caso 6: Rising Crust Original Four Cheese

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0071921214579`
- **Código de barras:** `0071921214579`
- **URL ficha original:** https://world.openfoodfacts.org/product/0071921214579
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=989.208633093525; energia_kcal=94.3952802359882; energia_kj=989.208633093525; grasas=7.9136690647482; proteinas=11.5107913669065; azucares=4.31654676258993; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=94.3953; kJ=989.209; ratio=10.4794; esperado=394.95 kJ; diff%=150.46%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 10.48; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 94,40 kcal y 989,21 kJ por 100 g (ración 139 g: 131 kcal y 1370 kJ), coinciden con el CSV. Ratio 10,48. Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

### 2_error_verificable — `energia_mayor_900_kcal` (error_verificable)

#### Caso 39: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `energia_mayor_900_kcal`
- **Valores originales:** campo=energia_kcal; valor_observado=8600.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si energia_kcal > 900 (error si base 100 g; anomalía si 100 ml)
- **Cálculo realizado:** energia_kcal=8600; base=100 g; umbral=900
- **Motivo de la alerta:** Ningún alimento supera 900 kcal por 100 g (grasa pura)
- **Valoración humana:** correcta
- **Observaciones:** Ficha FoodData Central consultada el 2026-12-18, pestaña Nutrients, Portion 100 g: Energy 8600 kcal. La misma ficha ofrece Portion 0,95 ONZ (1 g) y la etiqueta por ración es 86 kcal. 86 x (100/1) = 8600. Se confirma que el valor publicado por 100 g supera 900 kcal. Las tres alertas de BREAD (2157209) pueden proceder del mismo problema de escala al pasar de la ración al valor por 100 g. No se confirma que el envase declare 8600 kcal.

#### Caso 37: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `macronutriente_mayor_100`
- **Valores originales:** campo=azucares; valor_observado=250.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si un macro comparable > 100 g por base declarada
- **Cálculo realizado:** campo=azucares; valor=250.0; base=100 g
- **Motivo de la alerta:** Más de 100 g por 100 g
- **Valoración humana:** correcta
- **Observaciones:** Misma ficha FoodData Central del 2026-12-18, Portion 100 g: azúcares 250 g. Etiqueta por ración: 2,5 g de azúcar; 2,5 x 100 = 250. Se confirma el macronutriente publicado por 100 g. Misma causa de escala que la energía de 8600 kcal y la suma de 670 g de este producto. No se confirma el etiquetado físico del envase.

#### Caso 40: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `suma_macronutrientes_mayor_100`
- **Valores originales:** campo=grasas+proteinas+azucares; valor_observado=670.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si grasas+proteinas+azucares > 100
- **Cálculo realizado:** suma=670.00; base=100 g; valor_observado=670.0
- **Motivo de la alerta:** La suma supera 100 g por 100 g
- **Valoración humana:** correcta
- **Observaciones:** Misma ficha FoodData Central del 2026-12-18, Portion 100 g: grasa 150 g + proteína 270 g + azúcares 250 g = 670 g. Etiqueta por ración: 1,5 + 2,7 + 2,5 = 6,7 g; 6,7 x 100 = 670. Se confirma la suma publicada por 100 g. Misma causa de escala que las otras dos alertas de BREAD (2157209). No se confirma el etiquetado físico del envase.

#### Caso 30: ICED TEA& LEMONADE TEA BAGS, ICED TEA & LEMONADE

- **Fuente:** USDA
- **id_fuente:** `1041449`
- **Código de barras:** `0723100023571`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1041449/nutrients
- **Regla:** `codigo_digito_control`
- **Valores originales:** campo=codigo_barras; valor_observado=0723100023571; energia_kcal=6.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.0; azucares=1.25; base=100 ml
- **Fórmula del pipeline:** Algoritmo GS1 del dígito de control sobre el código
- **Cálculo realizado:** codigo_barras=0723100023571
- **Motivo de la alerta:** El dígito de control GS1 no coincide
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. GTIN 0723100023571. Dígito GS1 esperado 0; el código termina en 1. Error comprobable del identificador.

#### Caso 31: COOKIES

- **Fuente:** USDA
- **id_fuente:** `1137727`
- **Código de barras:** `0217880161317`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1137727/nutrients
- **Regla:** `codigo_digito_control`
- **Valores originales:** campo=codigo_barras; valor_observado=0217880161317; energia_kcal=480.0; energia_kj=NO DISPONIBLE; grasas=20.0; proteinas=4.0; azucares=40.0; base=100 g
- **Fórmula del pipeline:** Algoritmo GS1 del dígito de control sobre el código
- **Cálculo realizado:** codigo_barras=0217880161317
- **Motivo de la alerta:** El dígito de control GS1 no coincide
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. GTIN 0217880161317. Dígito GS1 esperado 2; el código termina en 7. Error comprobable del identificador.

#### Caso 27: SODA

- **Fuente:** USDA
- **id_fuente:** `1871958`
- **Código de barras:** `01115016442`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1871958/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=01115016442; energia_kcal=42.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.0; azucares=11.3; base=100 ml
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=01115016442; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. GTIN 01115016442, 11 dígitos. Un cero a la izquierda tampoco cumple el dígito de control. Error comprobable de longitud.

#### Caso 28: CHICKEN BROTH, CHICKEN

- **Fuente:** USDA
- **id_fuente:** `1961217`
- **Código de barras:** `84279810309`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1961217/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=84279810309; energia_kcal=4.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.41; azucares=0.41; base=100 g
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=84279810309; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. GTIN 84279810309, 11 dígitos. Un cero a la izquierda tampoco cumple el dígito de control. Error comprobable de longitud.

#### Caso 29: SOUP & OYSTER CRACKERS, SOUP & OYSTER

- **Fuente:** USDA
- **id_fuente:** `1970779`
- **Código de barras:** `07203698297`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1970779/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=07203698297; energia_kcal=400.0; energia_kj=NO DISPONIBLE; grasas=10.0; proteinas=6.67; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=07203698297; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. GTIN 07203698297, 11 dígitos. Un cero a la izquierda tampoco cumple el dígito de control. Error comprobable de longitud.

### 3_grave — `kj_kcal_inconsistencia_grave` (anomalia_revision)

#### Caso 10: Tomato Ketchup

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000052528`
- **Código de barras:** `0013000052528`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000052528
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** correcta
- **Observaciones:** Tabla nutricional de Open Food Facts consultada el 2026-12-18: 117,65 kcal y 400 kJ por 100 g (ración 17 g: 20 kcal y 68 kJ), coinciden con el CSV. Ratio 3,40; diferencia 18,7 %. Se confirma la incoherencia en los datos publicados. No se confirma un error del etiquetado físico del envase.

#### Caso 11: Tomato ketchup, tomato

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000626057`
- **Código de barras:** `0013000626057`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000626057
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=902.2; energia_kcal=183.0; energia_kj=902.2; grasas=3.1; proteinas=3.5; azucares=29.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=183; kJ=902.2; ratio=4.9301; esperado=765.67 kJ; diff%=17.83%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 17.8% frente a 766 kJ esperados (ratio 4.93)
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 183 kcal y 902,2 kJ; cociente 4,93, diferencia 17,8 %. La alerta es correcta como detección de una incoherencia matemática. El corte del 15 % que la clasifica como grave sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 12: Organic Bread 21 Whole Grains and Seeds

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027053`
- **Código de barras:** `0013764027053`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027053
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1252.09888888889; energia_kcal=244.0; energia_kj=1252.09888888889; grasas=3.33; proteinas=13.3333333333333; azucares=8.88888888888889; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=244; kJ=1252.1; ratio=5.1316; esperado=1020.90 kJ; diff%=22.65%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 22.6% frente a 1021 kJ esperados (ratio 5.13)
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 244 kcal y 1252 kJ. energy y energy-kj coinciden. Cociente 5,13, diferencia 22,7 %. Incoherencia en la fuente.

#### Caso 13: ORGANIC BREAD GOOD SEED THIN-SLICED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027121`
- **Código de barras:** `0013764027121`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027121
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1316.07142857143; energia_kcal=250.0; energia_kj=1316.07142857143; grasas=5.35714285714286; proteinas=14.2857142857143; azucares=7.14285714285714; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=250; kJ=1316.07; ratio=5.2643; esperado=1046.00 kJ; diff%=25.82%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 25.8% frente a 1046 kJ esperados (ratio 5.26)
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. energy-kj vale 1316 y energy vale 1046, que sí cuadra con 250 kcal. No hay evidencia suficiente para confirmar el error ni un falso positivo.

#### Caso 14: THIN-SLICED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027138`
- **Código de barras:** `0013764027138`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027138
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1250.7; energia_kcal=214.3; energia_kj=1250.7; grasas=3.6; proteinas=10.7; azucares=10.7; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=214.3; kJ=1250.7; ratio=5.8362; esperado=896.63 kJ; diff%=39.49%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 39.5% frente a 897 kJ esperados (ratio 5.84)
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 214,3 kcal y 1250,7 kJ. energy y energy-kj coinciden. Cociente 5,84, diferencia 39,5 %. Incoherencia en la fuente.

#### Caso 7: Tomato Ketchup Simply

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000004640`
- **Código de barras:** `0013000004640`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000004640
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 117,65 kcal y 400 kJ. energy y energy-kj coinciden. Cociente 3,40, diferencia 18,7 %. Incoherencia en la fuente, no solo el corte del 15 %.

#### Caso 8: Tomato Ketchup Zero Sugar Added

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000011105`
- **Código de barras:** `0013000011105`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000011105
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=106.25; energia_kcal=62.5; energia_kj=106.25; grasas=0.0; proteinas=0.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=62.5; kJ=106.25; ratio=1.7000; esperado=261.50 kJ; diff%=59.37%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 59.4% frente a 262 kJ esperados (ratio 1.70)
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. energy-kj vale 106,25 y energy vale 261, que sí cuadra con 62,5 kcal. No hay evidencia suficiente para confirmar el error ni un falso positivo.

#### Caso 9: Heinz ketchup

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000014458`
- **Código de barras:** `0013000014458`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000014458
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 117,65 kcal y 400 kJ. energy y energy-kj coinciden. Cociente 3,40, diferencia 18,7 %. Incoherencia en la fuente.

### 4_moderada — `kj_kcal_diferencia_moderada` (anomalia_revision)

#### Caso 15: PEANUT BUTTER from unblanched peanuts UNSALTED STIR

- **Fuente:** OpenFoodFacts
- **id_fuente:** `00014878`
- **Código de barras:** `00014878`
- **URL ficha original:** https://world.openfoodfacts.org/product/00014878
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2721.875; energia_kcal=593.75; energia_kj=2721.875; grasas=50.0; proteinas=25.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=593.75; kJ=2721.88; ratio=4.5842; esperado=2484.25 kJ; diff%=9.57%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.6% frente a 2484 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 593,75 kcal y 2722 kJ; cociente 4,58, diferencia 9,6 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 16: Crunchy Peanut Butter from unblanched peanuts Salted Stir

- **Fuente:** OpenFoodFacts
- **id_fuente:** `00014885`
- **Código de barras:** `00014885`
- **URL ficha original:** https://world.openfoodfacts.org/product/00014885
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2721.875; energia_kcal=593.75; energia_kj=2721.875; grasas=50.0; proteinas=25.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=593.75; kJ=2721.88; ratio=4.5842; esperado=2484.25 kJ; diff%=9.57%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.6% frente a 2484 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra los mismos 593,75 kcal y 2722 kJ; cociente 4,58, diferencia 9,6 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 17: 100% Cocoa Unsweetened Chocolate

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0009542425999`
- **Código de barras:** `0009542425999`
- **URL ficha original:** https://world.openfoodfacts.org/product/0009542425999
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2664.0; energia_kcal=560.0; energia_kj=2664.0; grasas=52.0; proteinas=12.0; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=560; kJ=2664; ratio=4.7571; esperado=2343.04 kJ; diff%=13.70%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 13.7% frente a 2343 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 560 kcal y 2664 kJ; cociente 4,76, diferencia 13,7 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 18: Pepsi Cola

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0012000002304`
- **Código de barras:** `0012000002304`
- **URL ficha original:** https://world.openfoodfacts.org/product/0012000002304
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=193.611111111111; energia_kcal=41.6666666666667; energia_kj=193.611111111111; grasas=0.0; proteinas=0.0; azucares=11.3888888888889; base=100 ml
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=41.6667; kJ=193.611; ratio=4.6467; esperado=174.33 kJ; diff%=11.06%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 11.1% frente a 174 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 41,67 kcal y 194 kJ por 100 ml; cociente 4,65, diferencia 11,1 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 19: Organic Bread Good Seed

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027039`
- **Código de barras:** `0013764027039`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027039
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1316.66666666667; energia_kcal=279.06976744186; energia_kj=1316.66666666667; grasas=5.55555555555556; proteinas=11.1111111111111; azucares=11.1111111111111; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=279.07; kJ=1316.67; ratio=4.7181; esperado=1167.63 kJ; diff%=12.76%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 12.8% frente a 1168 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. energy-kj vale 1317 y energy vale 1167, que sí cuadra con 279 kcal. No hay evidencia suficiente para confirmar el error ni un falso positivo.

#### Caso 20: Organic Bread

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027220`
- **Código de barras:** `0013764027220`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027220
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1245.0; energia_kcal=275.0; energia_kj=1245.0; grasas=5.0; proteinas=10.0; azucares=5.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=275; kJ=1245; ratio=4.5273; esperado=1150.60 kJ; diff%=8.20%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 8.2% frente a 1151 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 275 kcal y 1245 kJ; cociente 4,53, diferencia 8,2 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

#### Caso 21: Organic Bagels Epic Everything

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764028036`
- **Código de barras:** `0013764028036`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764028036
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1393.68421052632; energia_kcal=294.736842105263; energia_kj=1393.68421052632; grasas=6.31578947368421; proteinas=13.6842105263158; azucares=6.31578947368421; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=294.737; kJ=1393.68; ratio=4.7286; esperado=1233.18 kJ; diff%=13.02%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 13.0% frente a 1233 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. energy-kj vale 1394 y energy vale 1233, que sí cuadra con 295 kcal. No hay evidencia suficiente para confirmar el error ni un falso positivo.

#### Caso 22: Thin-Sliced Organic Bread Sprouted Whole Grains

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764028074`
- **Código de barras:** `0013764028074`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764028074
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1150.0; energia_kcal=250.0; energia_kj=1150.0; grasas=0.0; proteinas=10.7142857142857; azucares=10.7142857142857; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=250; kJ=1150; ratio=4.6000; esperado=1046.00 kJ; diff%=9.94%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.9% frente a 1046 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La ficha publicada muestra 250 kcal y 1150 kJ; cociente 4,60, diferencia 9,9 %. La alerta es correcta como detección de una incoherencia matemática frente a 4,184. El corte 3,9-4,5 sigue siendo experimental y no confirma por sí solo un error del etiquetado físico.

### 5_anomalia — `energia_baja_vs_macros` (anomalia_revision)

#### Caso 38: CHEESE

- **Fuente:** USDA
- **id_fuente:** `2009474`
- **Código de barras:** `819753000683`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2009474/nutrients
- **Regla:** `energia_baja_vs_macros`
- **Valores originales:** campo=energia_kcal; valor_observado=250.0; energia_kcal=250.0; energia_kj=NO DISPONIBLE; grasas=32.1; proteinas=17.9; azucares=0.0; base=100 g
- **Fórmula del pipeline:** E_min=9·grasas+4·proteinas+4·azucares; alerta si kcal < 0,7·E_min y (E_min-kcal) > 20
- **Cálculo realizado:** G=32.1; P=17.9; A=0; E_min=360.50; 0,7·E_min=252.35; kcal=250; hueco=110.50
- **Motivo de la alerta:** Energía declarada 250 kcal; solo grasas, proteínas y azúcares ya suman 360 kcal
- **Valoración humana:** correcta
- **Observaciones:** Captura humana del 2026-12-18. La etiqueta publicada declara 70 kcal, 9 g de grasa y 5 g de proteína por ración; el valor por 100 g es 250 kcal frente a un mínimo de unas 360 kcal con grasa, proteína y azúcar. La alerta es correcta como detección de una anomalía justificada. Los coeficientes 9 y 4 y el factor 0,7 siguen siendo experimentales y no confirman por sí solos un error del etiquetado físico.

#### Caso 32: ANIMAL CRACKERS

- **Fuente:** USDA
- **id_fuente:** `2493574`
- **Código de barras:** `011822584876`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2493574/nutrients
- **Regla:** `base_referencia_desconocida`
- **Valores originales:** campo=racion_unidad; valor_observado=MG; energia_kcal=400.0; energia_kj=NO DISPONIBLE; grasas=6.67; proteinas=6.67; azucares=20.0; base=NO DISPONIBLE
- **Fórmula del pipeline:** No se pudo inferir si los nutrientes son por 100 g o 100 ml
- **Cálculo realizado:** base_nutrientes=NO DISPONIBLE; valor_observado=MG
- **Motivo de la alerta:** No se puede saber si los nutrientes son por 100 g o por 100 ml
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. La ración llega como 30 MG, no como g ni ml. La base 100 g no se puede asignar. Error comprobable de unidad.

#### Caso 33: MILK CHOCOLATE, MILK

- **Fuente:** USDA
- **id_fuente:** `2494802`
- **Código de barras:** `012937703183`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2494802/nutrients
- **Regla:** `base_referencia_desconocida`
- **Valores originales:** campo=racion_unidad; valor_observado=IU; energia_kcal=563.0; energia_kj=NO DISPONIBLE; grasas=35.8; proteinas=5.12; azucares=51.2; base=NO DISPONIBLE
- **Fórmula del pipeline:** No se pudo inferir si los nutrientes son por 100 g o 100 ml
- **Cálculo realizado:** base_nutrientes=NO DISPONIBLE; valor_observado=IU
- **Motivo de la alerta:** No se puede saber si los nutrientes son por 100 g o por 100 ml
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. La ración llega como IU, sin tamaño en g o ml. La base 100 g no se puede asignar. Error comprobable de unidad.

### 6_dato_faltante — `informacion_nutricional_incompleta` (dato_faltante)

#### Caso 26: NITRO COLD BREW

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0012000192869`
- **Código de barras:** `0012000192869`
- **URL ficha original:** https://world.openfoodfacts.org/product/0012000192869
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=3.52229258980085; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.352229258980085; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=0; P=0.3522; A=NO DISPONIBLE; kcal=3.522; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 3,52 kcal/100 ml y azúcar ausente. Puede ser un café sin azúcar. No basta para confirmar un error ni un falso positivo.

#### Caso 34: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1514502`
- **Código de barras:** `071072001035`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1514502/nutrients
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. 800 kcal y 93,33 g de grasa por 100 ml, coherentes con 120 kcal y 14 g por 15 ml. El azúcar no viene. En un aceite puede ser una ausencia esperable.

#### Caso 35: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1582039`
- **Código de barras:** `070404003754`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1582039/nutrients
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. Mismos 800 kcal y 93,33 g de grasa por 100 ml. El azúcar no viene. En un aceite puede ser una ausencia esperable.

#### Caso 23: Yogurt blends snack

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0015000047757`
- **Código de barras:** `0015000047757`
- **URL ficha original:** https://world.openfoodfacts.org/product/0015000047757
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=235.0; energia_kj=986.0; grasas=10.7; proteinas=4.9; azucares=4.0; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=10.7; P=4.9; A=4; kcal=235; kJ=986
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. ingredients_text vacío y la ficha sí trae nutrientes (235 kcal y 986 kJ). Dato incompleto confirmado en un snack compuesto.

#### Caso 24: Classic Decaf

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0025500000886`
- **Código de barras:** `0025500000886`
- **URL ficha original:** https://world.openfoodfacts.org/product/0025500000886
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=NO DISPONIBLE; energia_kj=NO DISPONIBLE; grasas=NO DISPONIBLE; proteinas=NO DISPONIBLE; azucares=NO DISPONIBLE; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=NO DISPONIBLE; P=NO DISPONIBLE; A=NO DISPONIBLE; kcal=NO DISPONIBLE; kJ=NO DISPONIBLE
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. Sin ingredientes y también sin kcal ni kJ. No se distingue una ficha vacía de un café de un solo ingrediente.

#### Caso 36: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1514502`
- **Código de barras:** `071072001035`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1514502/nutrients
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** indeterminada
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. Lista de ingredientes vacía. En un aceite de un solo ingrediente puede ser una ausencia esperable. La grasa y las kcal sí cuadran.

#### Caso 25: NO DISPONIBLE

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0016229901172`
- **Código de barras:** `0016229901172`
- **URL ficha original:** https://world.openfoodfacts.org/product/0016229901172
- **Regla:** `nombre_vacio`
- **Valores originales:** campo=nombre; valor_observado=NO DISPONIBLE; energia_kcal=48.0; energia_kj=204.0; grasas=0.0; proteinas=0.0; azucares=12.0; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=nombre; valor_observado=NO DISPONIBLE; G=0; P=0; A=12; kcal=48; kJ=204
- **Motivo de la alerta:** El producto no tiene nombre
- **Valoración humana:** correcta
- **Observaciones:** Propuesta automática con evidencia de la API ya consultada, no de una captura. product_name vacío y la ficha sí trae nutrientes (48 kcal y 204 kJ). Dato incompleto confirmado.

<!-- FIN_TABLA_REVISION_40 -->
