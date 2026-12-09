# Modelo Neo4j del TFM

Estado tras la carga (`src/cargar_neo4j.py`):

- Conexión OK
- Base `neo4j` en instancia local `tfm_alimentos`
- Carga verificada: 2700 Producto, 2 Fuente, 680 Incidencia, 1409 identidades
- Detalle de ejecución: `docs/06_carga_neo4j.md`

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
| `IngredienteTexto` | hash o texto | solo si `ingredientes` no vacío (texto completo, sin parsear listas inventadas) |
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
- No parsear ingredientes en tokens de marca inventados.
- No marcar incidencias como confirmadas automáticamente.
- No borrar el grafo de producción sin backup.

---

## Orden sugerido de carga (fase siguiente)

1. `Fuente`, `Gtin`, `Producto` (desde PostgreSQL `productos`).
2. `Marca` / `IngredienteTexto` solo con valores no vacíos.
3. `Incidencia` + `TIENE_INCIDENCIA`.
4. `EvidenciaOff` desde consultas/comparación para GTIN sin OFF local.
5. Relaciones de identidad según `clase_identidad` y disponibilidad de ficha OFF.

Script previsto (aún no creado): `src/cargar_neo4j.py`.
