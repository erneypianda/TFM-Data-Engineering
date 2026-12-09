# Guía de estudio del código (TFM Data Engineering)

Esta guía explica el proyecto con palabras sencillas, para que puedas defenderlo ante tu tutor o en una entrevista.

## Qué hace el proyecto (en una frase)

Descarga fichas de productos de **USDA** y de **Open Food Facts**, las pone en el mismo formato y busca **problemas de calidad**. No mezcla productos entre fuentes: cada una se analiza por separado.

Piensa en dos cestas de fruta:

- En una cesta tienes manzanas de USDA.
- En la otra, peras de Open Food Facts.
- Revisas cada cesta sola: ¿falta el nombre? ¿el peso es imposible? ¿la energía no cuadra?
- No intentas decir “esta manzana es la misma pera”.

---

## Estructura de carpetas

```
src/
  extraer_usda.py            -> descarga USDA
  extraer_openfoodfacts.py   -> descarga Open Food Facts
  analizar_calidad.py        -> normaliza y valida
  verificar_reglas.py        -> pruebas pequeñas con ejemplos

data/raw/                    -> datos tal como llegan de las APIs
data/processed/              -> resultados del análisis
archive/                     -> copias de seguridad y trabajo preliminar
```

---

## Script 1: `extraer_usda.py`

### Qué hace

Habla con la API de USDA FoodData Central, pide productos **Branded** (de marca) de varias categorías (yogur, pan, sopa…) y guarda un CSV.

### Funciones importantes

| Función | Qué hace (ejemplo) |
|---|---|
| `leer_api_key()` | Lee tu clave secreta del archivo `.env`, como una contraseña de la biblioteca |
| `pedir_pagina()` | Pide una página de resultados; si la API está ocupada (429), espera y reintenta |
| `extraer_nutrientes()` | Busca grasas, proteínas, azúcares y energía dentro de la respuesta |
| `convertir_producto()` | Traduce un alimento de la API a una fila de nuestro CSV |
| `descargar_termino()` | Para un término (por ejemplo “yogurt”), descarga varias páginas sin repetir productos |
| `main()` | Recorre todos los términos y guarda `data/raw/usda_1000.csv` |

### Ideas clave

- Los códigos de barras se guardan como **texto** para no perder ceros (`00311…`).
- Si un dato no viene, se guarda **vacío**. No se inventa.
- Se evitan duplicados por `fdcId` y por código de barras.

---

## Script 2: `extraer_openfoodfacts.py`

### Qué hace

Igual que el de USDA, pero con Open Food Facts: productos vendidos en Estados Unidos, varias categorías, User-Agent identificable y pausas entre peticiones.

### Funciones importantes

| Función | Qué hace |
|---|---|
| `pedir_pagina()` | Consulta la API; si responde 429 o 503, espera y reintenta un número limitado de veces |
| `extraer_nutrientes()` | Lee los valores `*_100g` y las unidades `*_unit` |
| `convertir_producto()` | Pasa un producto OFF a nuestras columnas |
| `descargar_categoria()` | Descarga una categoría sin códigos repetidos |
| `guardar_csv()` | Guarda el progreso después de cada categoría |
| `main()` | Recorre categorías; si alguna falla, la reintenta al final si aún faltan productos |

### Ideas clave

- Límite de la API de búsqueda: **10 peticiones por minuto**.
- El CSV se guarda por categoría para no perder lo descargado si se corta la ejecución.

---

## Script 3: `analizar_calidad.py`

### Qué hace (paso a paso)

1. **Lee** `usda_1000.csv` y `openfoodfacts_1000.csv` (todo como texto).
2. **Normaliza** cada producto a columnas comunes.
3. **Aplica reglas** de calidad a cada producto.
4. **Guarda** tres CSV en `data/processed/`.

### Normalización (ejemplo con una manzana)

La API puede decir:

- grasas = `"0.2"`, unidad = `"G"`
- energía = `"52"`, unidad = `"KCAL"`

Después de normalizar:

- `grasas = 0.2`, `grasas_unidad = "g"`
- `energia_kcal = 52`, `energia_kcal_unidad = "kcal"`
- `base_nutrientes = "100 g"`

Los números no se “corrigen”: solo se limpian las unidades y se interpreta el texto.

### Tipos de incidencia

| Tipo | Significado | Ejemplo |
|---|---|---|
| `error_verificable` | Incumple una regla objetiva | grasa negativa; dígito de control incorrecto; kJ imposible |
| `dato_faltante` | Falta información | sin nombre, sin ingredientes |
| `anomalia_revision` | Sospechoso; hay que mirarlo a mano | energía baja respecto a macros; kJ/kcal con diferencia grande |

### Reglas que debes saber explicar

1. **Código de barras**: vacío, no numérico, longitud rara, dígito GS1 incorrecto, repetido.
2. **Textos**: nombre o ingredientes vacíos.
3. **Números**: no numéricos o negativos.
4. **Unidades**: ausentes, desconocidas o incompatibles (`mg` donde se esperaba `g`).
5. **Máximos**: más de 100 g de grasa/proteína/azúcar por 100 g.
6. **Energía**:
   - más de 900 kcal/100 g (imposible),
   - energía demasiado baja frente a macros (Atwater),
   - coherencia kcal ↔ kJ.
7. **Información nutricional incompleta**.

### Mejora de kcal / kJ (importante para el tutor)

Antes había una sola regla: `kj_kcal_inconsistentes`.

Ahora los **mismos 269 casos** se clasifican así:

| Nueva regla | Tipo | Criterio |
|---|---|---|
| `kj_kcal_conversion_imposible` | error_verificable | ratio &lt; 1 o &gt; 10, o kJ = 0 con kcal &gt; 0 |
| `kj_kcal_inconsistencia_grave` | anomalia_revision | fuera de banda 3,9–4,5 y diferencia &gt; 15 % |
| `kj_kcal_diferencia_moderada` | anomalia_revision | fuera de banda, pero diferencia ≤ 15 % (posible redondeo) |

1 kcal = 4,184 kJ. Eso no cambia los valores originales: solo clasifica mejor.

---

## Script 4: `verificar_reglas.py`

Comprueba con ejemplos inventados (manzana válida, pera con grasa negativa, etc.) que:

1. Vacío ≠ cero.
2. Los ceros del código de barras se conservan.
3. Las unidades se reconocen.
4. Se detectan negativos y valores &gt; 100 g.
5. Se detecta una conversión kJ/kcal imposible.
6. Un producto válido no genera falsas alarmas.

Ejecutar:

```powershell
.\.venv\Scripts\Activate.ps1
python src/verificar_reglas.py
```

---

## Cómo ejecutar el proyecto en Cursor

1. Abre la carpeta del proyecto.
2. Terminal → New Terminal.
3. Activa el entorno:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. (Solo si hace falta extraer de nuevo; **no es necesario** si ya tienes los CSV):

```powershell
python src/extraer_usda.py
python src/extraer_openfoodfacts.py
```

5. Analiza calidad:

```powershell
python src/analizar_calidad.py
```

6. Prueba las reglas:

```powershell
python src/verificar_reglas.py
```

La API key de USDA va en `.env` (`USDA_API_KEY=...`). Ese archivo no se sube a GitHub.

---

## Resultados actuales (mismos datos raw)

| Métrica | Valor |
|---|---|
| Productos USDA | 1.680 |
| Productos Open Food Facts | 1.020 |
| Productos procesados | 2.700 |
| Incidencias | 680 |

Los CSV de `data/raw/` **no se han vuelto a descargar**.

---

## Qué debes poder explicar a tu tutor

1. **Objetivo**: pipeline ETL de calidad, no cruce de productos entre fuentes.
2. **Extracción**: dos APIs, límites, User-Agent / API key, sin inventar datos.
3. **Normalización**: columnas comunes, códigos como texto, unidades homogeneizadas.
4. **Validación**: errores vs faltantes vs anomalías.
5. **Energía kcal/kJ**: por qué se separó en moderada / grave / imposible.
6. **Salidas**: tres CSV en `data/processed/` y cómo leerlos.
7. **Pruebas**: `verificar_reglas.py` demuestra que las reglas básicas funcionan.
