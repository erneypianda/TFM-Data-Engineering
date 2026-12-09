# Auditoría de limpieza — TFM-Data-Engineering

Fecha: 2026-11-18  
Copia de seguridad: `C:\Users\G6143\Desktop\TFM-Data-Engineering_BACKUP_2026-11-18`  
(Nota: el `.env` con secretos **no** se guardó en el backup.)

## Clasificación

### A. Esencial (conservar en sitio)

| Archivo | Motivo |
|---|---|
| `src/extraer_usda.py` | Extracción USDA |
| `src/extraer_openfoodfacts.py` | Extracción OFF |
| `src/analizar_calidad.py` | Pipeline de calidad |
| `src/estudiar_fuentes.py` | Estudio de coincidencias |
| `src/verificar_reglas.py` | Verificación mínima de reglas (sustituye pruebas sueltas) |
| `src/resumen_estudio.py` | Reproduce cifras del informe |
| `data/raw/usda_1000.csv` | Entrada original |
| `data/raw/openfoodfacts_1000.csv` | Entrada original |
| `requirements.txt`, `.env.example`, `.gitignore` | Entorno |
| `README.md`, `README_ESTUDIO_PRELIMINAR.md` | Documentación viva |

### B. Resultado importante (conservar)

| Archivo | Motivo |
|---|---|
| `data/processed/productos_normalizados.csv` | Salida calidad |
| `data/processed/incidencias_calidad.csv` | 680 incidencias |
| `data/processed/resumen_calidad.csv` | Resumen calidad |
| `data/processed/estudio_fuentes/campos_comunes.csv` | Informe tutor |
| `data/processed/estudio_fuentes/cobertura_datos.csv` | Informe tutor |
| `data/processed/estudio_fuentes/coincidencias_gtin.csv` | 2 cruces CSV |
| `data/processed/estudio_fuentes/resultados_consultas_gtin.csv` | 1617 consultas (costoso) |
| `data/processed/estudio_fuentes/comparacion_productos_coincidentes.csv` | 1409 identidades |
| `data/processed/estudio_fuentes/resumen_estudio_fuentes.csv` | Resumen estudio |
| `data/processed/estudio_fuentes/ejemplos_productos_comparados.csv` | 5 ejemplos |
| `data/processed/estudio_fuentes/en.openfoodfacts.org.products.csv.gz` | Export ~1,5 GB (costoso de recuperar) |
| `GUIA_ESTUDIO_CODIGO.md` | Guía de aprendizaje |
| `archive/**` | Histórico del trabajo preliminar |

### C. Duplicado (eliminar tras backup)

| Archivo | Motivo |
|---|---|
| `resultados_consultas_gtin.backup.csv` | Copia intermedia del progreso |
| `resultados_consultas_gtin.prev.csv` | Copia intermedia del progreso |

### D. Temporal (eliminar)

| Archivo | Motivo |
|---|---|
| `src/__pycache__/` | Bytecode regenerable |

### E. Obsoleto (ya en `archive/`, no tocar más allá)

Scripts exploratorios antiguos y muestras de 20/300 productos: permanecen en `archive/` como evidencia del proceso, fuera de la pipeline activa.

### F. Pendiente de revisar

| Archivo | Decisión |
|---|---|
| `.vscode/settings.json` | Conservar (intérprete local del proyecto) |
| `archive/codigo_devin/` | Conservar (backup de código pre-refactor) |
| `archive/resultados_antes/` | Conservar (línea base calidad) |

## Acciones realizadas

1. Backup completo fuera del proyecto (`TFM-Data-Engineering_BACKUP_2026-11-18`, sin `.env`).
2. Eliminación solo de C y D (`*.backup.csv`, `*.prev.csv`, `__pycache__`).
3. `probar_validaciones.py` → `verificar_reglas.py` (mismo propósito, nombre más claro).
4. Actualización de README / README_ESTUDIO / GUÍA a la estructura final.
5. Simplificación ligera de Python:
   - sin funciones anidadas en `estudiar_fuentes.py` (`contar_no_vacios`, `valor_celda`);
   - `anadir_estado` en `analizar_calidad.py` cuenta incidencias con un diccionario (más claro y más rápido).
6. Reverificación 2026-11-18 tras `analizar_calidad.py` + `verificar_reglas.py` + `resumen_estudio.py`:
   - 1680 / 1020 / 2700 / 680 incidencias / 593 afectados
   - 1617 consultas · 1409 encontrados · 208 no encontrados
   - 1321 compatibles · 77 dudosos · 11 incompatibles · 2 cruces CSV · 5 ejemplos
   - 17/17 reglas OK

## No tocado a propósito

- `data/raw/*.csv` (entradas originales)
- Export OFF `.csv.gz` (~1,5 GB) y `resultados_consultas_gtin.csv` (costosos de regenerar)
- `archive/` completo
- PostgreSQL / Neo4j / automatización (fase futura)
