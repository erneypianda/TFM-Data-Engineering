-- TFM Data Engineering: tablas PostgreSQL (primera versión)
-- USDA y Open Food Facts NO se fusionan: la ficha se identifica por (fuente, id_fuente).
-- Antes de definir unicidad se comprobó en los CSV:
--   productos_normalizados: 0 duplicados en (fuente, id_fuente)
--   usda/off raw: 0 duplicados en id_fuente
--   incidencias: 0 duplicados en clave natural
--   coincidencias/consultas/comparacion: 0 duplicados en gtin14

CREATE TABLE IF NOT EXISTS ejecuciones (
    id_ejecucion      SERIAL PRIMARY KEY,
    fecha_inicio      TIMESTAMP NOT NULL DEFAULT NOW(),
    fecha_fin         TIMESTAMP,
    script            TEXT NOT NULL,
    estado            TEXT NOT NULL,
    filas_productos   INTEGER,
    filas_incidencias INTEGER,
    filas_coincidencias INTEGER,
    filas_consultas   INTEGER,
    mensaje           TEXT
);

-- Datos originales USDA (no se sobrescriben con la versión normalizada)
CREATE TABLE IF NOT EXISTS productos_usda_raw (
    id_fuente              TEXT PRIMARY KEY,
    fuente                 TEXT NOT NULL DEFAULT 'USDA',
    codigo_barras          TEXT,
    nombre                 TEXT,
    marca                  TEXT,
    propietario_marca      TEXT,
    ingredientes           TEXT,
    categoria              TEXT,
    termino_busqueda       TEXT,
    proteinas              TEXT,
    proteinas_unidad       TEXT,
    grasas                 TEXT,
    grasas_unidad          TEXT,
    azucares               TEXT,
    azucares_unidad        TEXT,
    energia_kcal           TEXT,
    energia_kcal_unidad    TEXT,
    energia_kj             TEXT,
    energia_kj_unidad      TEXT,
    racion_tamano          TEXT,
    racion_unidad          TEXT,
    fecha_actualizacion    TEXT,
    fecha_publicacion      TEXT,
    fecha_descarga         TEXT
);

-- Datos originales Open Food Facts
CREATE TABLE IF NOT EXISTS productos_off_raw (
    id_fuente              TEXT PRIMARY KEY,
    fuente                 TEXT NOT NULL DEFAULT 'OpenFoodFacts',
    codigo_barras          TEXT,
    nombre                 TEXT,
    marca                  TEXT,
    propietario_marca      TEXT,
    ingredientes           TEXT,
    categoria              TEXT,
    categorias_todas       TEXT,
    termino_busqueda       TEXT,
    proteinas              TEXT,
    proteinas_unidad       TEXT,
    grasas                 TEXT,
    grasas_unidad          TEXT,
    azucares               TEXT,
    azucares_unidad        TEXT,
    energia_kcal           TEXT,
    energia_kcal_unidad    TEXT,
    energia_kj             TEXT,
    energia_kj_unidad      TEXT,
    base_declarada         TEXT,
    racion_texto           TEXT,
    cantidad_envase        TEXT,
    fecha_actualizacion    TEXT,
    fecha_creacion         TEXT,
    fecha_descarga         TEXT
);

-- Productos normalizados / calidad (una fila por fuente + id original)
CREATE TABLE IF NOT EXISTS productos (
    fuente                 TEXT NOT NULL,
    id_fuente              TEXT NOT NULL,
    codigo_barras          TEXT,
    codigo_gtin14          TEXT,
    nombre                 TEXT,
    marca                  TEXT,
    propietario_marca      TEXT,
    ingredientes           TEXT,
    categoria              TEXT,
    termino_busqueda       TEXT,
    grasas                 TEXT,
    grasas_unidad          TEXT,
    proteinas              TEXT,
    proteinas_unidad       TEXT,
    azucares               TEXT,
    azucares_unidad        TEXT,
    energia_kcal           TEXT,
    energia_kcal_unidad    TEXT,
    energia_kj             TEXT,
    energia_kj_unidad      TEXT,
    base_nutrientes        TEXT,
    racion_unidad_original TEXT,
    fecha_actualizacion    TEXT,
    fecha_descarga         TEXT,
    n_errores              TEXT,
    n_anomalias            TEXT,
    n_datos_faltantes      TEXT,
    estado_calidad         TEXT,
    id_ejecucion           INTEGER REFERENCES ejecuciones (id_ejecucion),
    PRIMARY KEY (fuente, id_fuente)
);

CREATE INDEX IF NOT EXISTS idx_productos_gtin14 ON productos (codigo_gtin14);
CREATE INDEX IF NOT EXISTS idx_productos_fuente ON productos (fuente);

-- Incidencias de calidad (varias por producto)
CREATE TABLE IF NOT EXISTS incidencias (
    incidencia_uid   TEXT PRIMARY KEY,
    fuente           TEXT NOT NULL,
    id_fuente        TEXT NOT NULL,
    codigo_barras    TEXT,
    nombre           TEXT,
    campo            TEXT,
    valor_observado  TEXT,
    regla            TEXT,
    tipo             TEXT,
    motivo           TEXT,
    id_ejecucion     INTEGER REFERENCES ejecuciones (id_ejecucion),
    CONSTRAINT fk_incidencia_producto
        FOREIGN KEY (fuente, id_fuente)
        REFERENCES productos (fuente, id_fuente)
);

CREATE INDEX IF NOT EXISTS idx_incidencias_regla ON incidencias (regla);
CREATE INDEX IF NOT EXISTS idx_incidencias_tipo ON incidencias (tipo);

-- Análisis A: intersección entre CSV locales
CREATE TABLE IF NOT EXISTS coincidencias_csv (
    gtin14                 TEXT PRIMARY KEY,
    en_csv_usda            TEXT,
    en_csv_openfoodfacts   TEXT,
    origen_coincidencia    TEXT,
    id_ejecucion           INTEGER REFERENCES ejecuciones (id_ejecucion)
);

-- Análisis B: resultado de consultar cada GTIN USDA en OFF
CREATE TABLE IF NOT EXISTS consultas_gtin (
    gtin14                   TEXT PRIMARY KEY,
    codigo_consultado        TEXT,
    resultado                TEXT,
    http_status              TEXT,
    nombre_off               TEXT,
    marca_off                TEXT,
    categoria_off            TEXT,
    cantidad_envase_off      TEXT,
    ingredientes_off         TEXT,
    grasas_off               TEXT,
    proteinas_off            TEXT,
    azucares_off             TEXT,
    energia_kcal_off         TEXT,
    energia_kj_off           TEXT,
    fecha_actualizacion_off  TEXT,
    origen_registro          TEXT,
    nota                     TEXT,
    id_ejecucion             INTEGER REFERENCES ejecuciones (id_ejecucion)
);

-- Comparación de identidad comercial (sin fusionar fichas)
CREATE TABLE IF NOT EXISTS comparacion_identidad (
    gtin14                         TEXT PRIMARY KEY,
    codigo_usda                    TEXT,
    origen_coincidencia            TEXT,
    nombre_usda                    TEXT,
    nombre_off                     TEXT,
    marca_usda                     TEXT,
    marca_off                      TEXT,
    categoria_usda                 TEXT,
    categoria_off                  TEXT,
    presentacion_usda              TEXT,
    presentacion_off               TEXT,
    ingredientes_usda              TEXT,
    ingredientes_off               TEXT,
    grasas_usda                    TEXT,
    grasas_off                     TEXT,
    proteinas_usda                 TEXT,
    proteinas_off                  TEXT,
    azucares_usda                  TEXT,
    azucares_off                   TEXT,
    energia_kcal_usda              TEXT,
    energia_kcal_off               TEXT,
    fecha_usda                     TEXT,
    fecha_off                      TEXT,
    nombres_solapan                TEXT,
    marcas_solapan                 TEXT,
    nutrientes_con_gran_diferencia TEXT,
    clase_identidad                TEXT,
    motivo                         TEXT,
    id_ejecucion                   INTEGER REFERENCES ejecuciones (id_ejecucion)
);

-- Conflictos al repetir una carga (no se pierden en silencio)
CREATE TABLE IF NOT EXISTS carga_conflictos (
    id_conflicto   SERIAL PRIMARY KEY,
    id_ejecucion   INTEGER REFERENCES ejecuciones (id_ejecucion),
    tabla_destino  TEXT NOT NULL,
    clave          TEXT NOT NULL,
    detalle        TEXT NOT NULL,
    fecha          TIMESTAMP NOT NULL DEFAULT NOW()
);
