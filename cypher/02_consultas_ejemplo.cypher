// Consultas de ejemplo — TFM alimentos (Neo4j Desktop)
// Abrir Neo4j Browser de la instancia tfm_alimentos y pegar cada bloque.

// ---------------------------------------------------------------------------
// 1) Productos con su fuente y marca
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:PERTENECE_A]->(f:Fuente)
OPTIONAL MATCH (p)-[:TIENE_MARCA]->(m:Marca)
RETURN f.nombre AS fuente, p.id_fuente, p.nombre, p.codigo_barras, m.nombre AS marca
ORDER BY fuente, p.nombre
LIMIT 25;

// ---------------------------------------------------------------------------
// 2) Productos con incidencias de calidad
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:TIENE_INCIDENCIA]->(i:Incidencia)
RETURN p.fuente, p.id_fuente, p.nombre, i.regla, i.tipo, i.campo, i.valor_observado
ORDER BY i.regla
LIMIT 25;

// ---------------------------------------------------------------------------
// 3) Productos que comparten el mismo GTIN (sin fusionar fichas)
// ---------------------------------------------------------------------------
MATCH (p1:Producto)-[:IDENTIFICADO_POR]->(g:Gtin)<-[:IDENTIFICADO_POR]-(p2:Producto)
WHERE p1.fuente < p2.fuente
   OR (p1.fuente = p2.fuente AND p1.id_fuente < p2.id_fuente)
RETURN g.gtin14,
       p1.fuente AS fuente_1, p1.nombre AS nombre_1,
       p2.fuente AS fuente_2, p2.nombre AS nombre_2;

// ---------------------------------------------------------------------------
// 4) Identidades compatibles / dudosas / incompatibles (resumen)
// ---------------------------------------------------------------------------
MATCH ()-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]->()
RETURN type(r) AS relacion, count(r) AS n
ORDER BY n DESC;

// ---------------------------------------------------------------------------
// 5) Comparaciones locales Producto USDA -> Producto OFF (deben ser 2)
// ---------------------------------------------------------------------------
MATCH (u:Producto {fuente:'USDA'})-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]
      ->(o:Producto {fuente:'OpenFoodFacts'})
RETURN type(r) AS clase, r.gtin14, u.nombre AS usda, o.nombre AS off, r.motivo;

// ---------------------------------------------------------------------------
// 6) Productos USDA relacionados con evidencias OFF del estudio
// ---------------------------------------------------------------------------
MATCH (u:Producto {fuente:'USDA'})-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]
      ->(e:EvidenciaOff)
RETURN type(r) AS clase,
       r.origen_registro AS canal,
       u.nombre AS usda,
       e.nombre_off AS off,
       e.origen_registro,
       r.gtin14
ORDER BY clase
LIMIT 25;

// ---------------------------------------------------------------------------
// 7) Incompatibles (todas)
// ---------------------------------------------------------------------------
MATCH (u:Producto {fuente:'USDA'})-[r:IDENTIDAD_INCOMPATIBLE]->(x)
RETURN u.nombre AS usda,
       labels(x) AS destino_labels,
       coalesce(x.nombre, x.nombre_off) AS destino_nombre,
       r.gtin14, r.motivo;

// ---------------------------------------------------------------------------
// 8) Conteos rápidos VERIFY
// ---------------------------------------------------------------------------
MATCH (p:Producto) WITH count(p) AS productos
MATCH (f:Fuente) WITH productos, count(f) AS fuentes
MATCH (i:Incidencia) WITH productos, fuentes, count(i) AS incidencias
MATCH ()-[r:IDENTIDAD_COMPATIBLE|IDENTIDAD_DUDOSA|IDENTIDAD_INCOMPATIBLE]->()
RETURN productos, fuentes, incidencias, count(r) AS identidades;
