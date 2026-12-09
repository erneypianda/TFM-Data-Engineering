# Vistas PostgreSQL para consulta y dashboards

Archivo SQL: `sql/02_crear_vistas.sql`  
Aplicación: `python src/aplicar_vistas.py`

Las vistas **no modifican** tablas ni reglas de calidad.  
**No fusionan** productos USDA y OFF.  
Las alertas de `validacion_manual` siguen **pendientes**; estas vistas no las marcan como confirmadas.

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

## Power BI (más adelante)

1. Conectar a `tfm_alimentos`.
2. Importar las vistas (no hace falta modelar todo el esquema).
3. Usar `v_resumen_calidad_general` y `v_calidad_por_fuente` en la portada.
4. Usar `v_incidencias_detalle` / `v_alertas_energia` en páginas de detalle con filtros.

## Streamlit (más adelante)

Consultas `SELECT * FROM v_...` con `psycopg2` + `pandas` para KPIs y tablas interactivas.

## Neo4j (más adelante)

Estas vistas no construyen el grafo. Sirven para **seleccionar** nodos/relaciones a exportar (p. ej. identidades incompatibles) sin tocar el modelo relacional.
