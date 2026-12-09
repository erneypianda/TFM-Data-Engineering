-- Vistas de consulta para el TFM (Power BI / Streamlit / Neo4j futuro)
-- No modifican datos. No fusionan USDA y OFF.
-- JOIN de incidencias con productos solo por (fuente, id_fuente).

-- ---------------------------------------------------------------------------
-- 1) Resumen general de calidad
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_resumen_calidad_general AS
SELECT
    (SELECT COUNT(*) FROM productos) AS productos_totales,
    (SELECT COUNT(*) FROM productos WHERE fuente = 'USDA') AS productos_usda,
    (SELECT COUNT(*) FROM productos WHERE fuente = 'OpenFoodFacts') AS productos_off,
    (SELECT COUNT(*) FROM incidencias) AS incidencias_totales,
    (
        SELECT COUNT(*)
        FROM (
            SELECT 1
            FROM incidencias
            GROUP BY fuente, id_fuente
        ) t
    ) AS productos_afectados,
    (
        SELECT COUNT(*)
        FROM incidencias
        WHERE tipo = 'error_verificable'
    ) AS incidencias_error,
    (
        SELECT COUNT(*)
        FROM incidencias
        WHERE tipo = 'dato_faltante'
    ) AS incidencias_dato_faltante,
    (
        SELECT COUNT(*)
        FROM incidencias
        WHERE tipo = 'anomalia_revision'
    ) AS incidencias_anomalia,
    (
        SELECT COUNT(*)
        FROM incidencias
        WHERE regla LIKE 'kj_kcal_%'
    ) AS alertas_kj_kcal,
    (
        SELECT COUNT(*)
        FROM coincidencias_csv
    ) AS coincidencias_entre_csv,
    (
        SELECT COUNT(*)
        FROM consultas_gtin
        WHERE resultado = 'encontrado'
    ) AS gtin_encontrados_off,
    (
        SELECT COUNT(*)
        FROM consultas_gtin
        WHERE resultado = 'no_encontrado'
    ) AS gtin_no_encontrados_off,
    (
        SELECT COUNT(*)
        FROM comparacion_identidad
        WHERE clase_identidad = 'identidad_compatible'
    ) AS identidades_compatibles,
    (
        SELECT COUNT(*)
        FROM comparacion_identidad
        WHERE clase_identidad = 'identidad_dudosa'
    ) AS identidades_dudosas,
    (
        SELECT COUNT(*)
        FROM comparacion_identidad
        WHERE clase_identidad = 'identidad_incompatible'
    ) AS identidades_incompatibles;


-- ---------------------------------------------------------------------------
-- 2) Calidad por fuente (una fila por fuente; sin duplicar productos)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_calidad_por_fuente AS
SELECT
    p.fuente,
    COUNT(*) AS productos,
    SUM(CASE WHEN p.estado_calidad = 'sin_incidencias' THEN 1 ELSE 0 END)
        AS sin_incidencias,
    SUM(CASE WHEN p.estado_calidad = 'datos_incompletos' THEN 1 ELSE 0 END)
        AS datos_incompletos,
    SUM(CASE WHEN p.estado_calidad = 'requiere_revision' THEN 1 ELSE 0 END)
        AS requiere_revision,
    SUM(CASE WHEN p.estado_calidad = 'con_errores' THEN 1 ELSE 0 END)
        AS con_errores,
    (
        SELECT COUNT(*)
        FROM incidencias i
        WHERE i.fuente = p.fuente
    ) AS incidencias,
    (
        SELECT COUNT(*)
        FROM (
            SELECT 1
            FROM incidencias i2
            WHERE i2.fuente = p.fuente
            GROUP BY i2.id_fuente
        ) a
    ) AS productos_afectados
FROM productos p
GROUP BY p.fuente;


-- ---------------------------------------------------------------------------
-- 3) Incidencias detalladas + datos del producto
--    1 incidencia = 1 fila (JOIN 1:1 por fuente+id_fuente)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_incidencias_detalle AS
SELECT
    i.incidencia_uid,
    i.fuente,
    i.id_fuente,
    i.codigo_barras AS codigo_barras_incidencia,
    i.nombre AS nombre_incidencia,
    i.campo,
    i.valor_observado,
    i.regla,
    i.tipo,
    i.motivo,
    p.codigo_barras AS codigo_barras_producto,
    p.codigo_gtin14,
    p.nombre AS nombre_producto,
    p.marca,
    p.categoria,
    p.estado_calidad,
    p.energia_kcal,
    p.energia_kj,
    p.grasas,
    p.proteinas,
    p.azucares,
    p.base_nutrientes
FROM incidencias i
INNER JOIN productos p
    ON i.fuente = p.fuente
   AND i.id_fuente = p.id_fuente;


-- ---------------------------------------------------------------------------
-- 4) Alertas energéticas y gravedad
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_alertas_energia AS
SELECT
    i.incidencia_uid,
    i.fuente,
    i.id_fuente,
    i.codigo_barras,
    i.nombre,
    i.regla,
    i.tipo,
    i.campo,
    i.valor_observado,
    i.motivo,
    CASE
        WHEN i.regla = 'kj_kcal_conversion_imposible' THEN 'imposible'
        WHEN i.regla = 'kj_kcal_inconsistencia_grave' THEN 'grave'
        WHEN i.regla = 'kj_kcal_diferencia_moderada' THEN 'moderada'
        WHEN i.regla = 'energia_mayor_900_kcal' THEN 'maximo_energia'
        WHEN i.regla = 'energia_baja_vs_macros' THEN 'baja_vs_macros'
        ELSE 'otra'
    END AS gravedad,
    p.energia_kcal,
    p.energia_kj,
    p.grasas,
    p.proteinas,
    p.azucares,
    p.base_nutrientes,
    p.estado_calidad
FROM incidencias i
INNER JOIN productos p
    ON i.fuente = p.fuente
   AND i.id_fuente = p.id_fuente
WHERE i.regla IN (
    'kj_kcal_conversion_imposible',
    'kj_kcal_inconsistencia_grave',
    'kj_kcal_diferencia_moderada',
    'energia_mayor_900_kcal',
    'energia_baja_vs_macros'
);


-- ---------------------------------------------------------------------------
-- 5) Clasificación de identidad comercial (sin fusionar fichas)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_identidad_comercial AS
SELECT
    gtin14,
    codigo_usda,
    origen_coincidencia,
    clase_identidad,
    motivo,
    nombre_usda,
    nombre_off,
    marca_usda,
    marca_off,
    categoria_usda,
    categoria_off,
    presentacion_usda,
    presentacion_off,
    grasas_usda,
    grasas_off,
    proteinas_usda,
    proteinas_off,
    azucares_usda,
    azucares_off,
    energia_kcal_usda,
    energia_kcal_off,
    nombres_solapan,
    marcas_solapan,
    nutrientes_con_gran_diferencia
FROM comparacion_identidad;


-- Resumen compacto de identidad (útil para dashboards)
CREATE OR REPLACE VIEW v_identidad_resumen AS
SELECT
    clase_identidad,
    COUNT(*) AS n_productos,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS porcentaje
FROM comparacion_identidad
GROUP BY clase_identidad;


-- ---------------------------------------------------------------------------
-- 6) Cobertura de consultas GTIN (análisis B)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_cobertura_consultas_gtin AS
SELECT
    resultado,
    origen_registro,
    COUNT(*) AS n_gtin
FROM consultas_gtin
GROUP BY resultado, origen_registro;


CREATE OR REPLACE VIEW v_cobertura_consultas_resumen AS
SELECT
    COUNT(*) AS gtin_consultados,
    SUM(CASE WHEN resultado = 'encontrado' THEN 1 ELSE 0 END) AS encontrados,
    SUM(CASE WHEN resultado = 'no_encontrado' THEN 1 ELSE 0 END) AS no_encontrados,
    SUM(CASE WHEN resultado = 'error_consulta' THEN 1 ELSE 0 END) AS errores,
    ROUND(
        100.0 * SUM(CASE WHEN resultado = 'encontrado' THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS pct_encontrados_sobre_muestra,
    (SELECT COUNT(*) FROM coincidencias_csv) AS coincidencias_solo_entre_csv
FROM consultas_gtin;


-- ---------------------------------------------------------------------------
-- 7) Historial de ejecuciones de carga
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW v_historial_ejecuciones AS
SELECT
    id_ejecucion,
    fecha_inicio,
    fecha_fin,
    script,
    estado,
    filas_productos,
    filas_incidencias,
    filas_coincidencias,
    filas_consultas,
    mensaje,
    (
        SELECT COUNT(*)
        FROM carga_conflictos c
        WHERE c.id_ejecucion = e.id_ejecucion
    ) AS conflictos_en_ejecucion
FROM ejecuciones e;
