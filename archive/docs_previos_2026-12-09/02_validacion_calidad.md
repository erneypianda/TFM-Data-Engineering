# Validación de calidad de datos (USDA y Open Food Facts)

Documento para responder a las observaciones del tutor sobre **calidad de datos**.

**Aviso importante**

- Las **680 incidencias** son **alertas automáticas** del script `analizar_calidad.py`.
- **No** se afirma aquí que las 680 sean errores reales confirmados.
- La muestra de 40 casos queda en estado **`pendiente`** hasta contrastarla con las fichas originales.
- Este documento **no inventa** revisiones humanas.

Archivos de evidencia:

| Archivo | Uso |
|---|---|
| `src/analizar_calidad.py` | Reglas y umbrales |
| `data/processed/incidencias_calidad.csv` | 680 alertas |
| `data/processed/productos_normalizados.csv` | Productos + estado |
| `data/processed/resumen_calidad.csv` | Resumen por regla |
| `data/processed/validacion_manual.csv` | Muestra de 40 para revisión humana |
| `src/preparar_validacion_manual.py` | Regenera la muestra de forma reproducible |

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

Script: `python src/preparar_validacion_manual.py`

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
- Generación reproducible de `validacion_manual.csv` (40 filas, todas `pendiente`).

### Debe comprobarse manualmente (pendiente)

- Contrastar cada una de las **40** filas con USDA FoodData Central u Open Food Facts.
- Decidir `correcta` / `falso_positivo` / `indeterminada`.
- Calcular la tasa de falsas alarmas **después** de esa revisión.
- Opcional: ampliar la muestra si el tutor pide más potencia estadística.

### Validaciones anteriores en `archive/` (qué se puede aprovechar)

| Archivo histórico | Qué es | ¿Sirve como valoración humana FP/correcta? |
|---|---|---|
| `archive/data/processed/validacion_nutrientes.csv` | Comparación **automática** USDA↔OFF (diferencias numéricas) | **No** — no hay columna de juicio humano |
| `archive/data/processed/productos_con_alertas.csv` | Listados de alertas previos | **No** — son salidas de reglas, no revisión manual |
| `archive/resultados_antes/*` | Snapshot antes del split kJ/kcal | Útil para trazabilidad de reglas; **no** sustituye las 40 |

Conclusión: **no hay valoraciones humanas previas reutilizables** (`correcta`/`falso_positivo`). Lo aprovechable es la **metodología** y la **muestra actual** (`validacion_manual.csv` + `docs/08_tabla_revision_manual_40.md`).

### Cómo completar las 40 (orden práctico para la entrega)

1. Abrir `docs/08_tabla_revision_manual_40.md` (ya ordenado por gravedad).
2. Empezar por lo más objetivo: `kj_kcal_conversion_imposible` (6) y códigos (`codigo_*`, 5).
3. Seguir con graves (8), moderadas (8), anomalías y faltantes.
4. En cada caso: abrir `url_ficha_original`, contrastar el campo, anotar en CSV:
   - `data/processed/tabla_revision_manual.csv` **o** `validacion_manual.csv`
   - `valoracion_humana` ∈ {`correcta`,`falso_positivo`,`indeterminada`}
   - `observaciones` + fecha
5. Calcular tasas FP solo sobre filas decididas (`docs/02` §5.3).

Para el **segundo informe de avances** es aceptable enviar la tabla con muchas filas aún `pendiente`, dejando explícito el método y el progreso.

### No hecho (a propósito)

- No se han marcado valoraciones humanas inventadas.
- No se han cambiado reglas ni CSV originales de incidencias/productos.
- No se afirma que las 680 alertas sean errores reales.
