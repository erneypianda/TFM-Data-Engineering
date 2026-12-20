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

// ---------------------------------------------------------------------------
// 9) Conteos de la ampliación: ingredientes, categorías y relaciones
// Resultado releído el 20/12/2026:
// Producto 2700, Incidencia 680, Ingrediente 8351, Categoria 618,
// CONTIENE 44158, CLASIFICADO_EN 3511
// ---------------------------------------------------------------------------
MATCH (p:Producto) WITH count(p) AS productos
MATCH (i:Incidencia) WITH productos, count(i) AS incidencias
MATCH (ing:Ingrediente) WITH productos, incidencias, count(ing) AS ingredientes
MATCH (c:Categoria) WITH productos, incidencias, ingredientes, count(c) AS categorias
MATCH ()-[r:CONTIENE]->() WITH productos, incidencias, ingredientes, categorias, count(r) AS contiene
MATCH ()-[s:CLASIFICADO_EN]->()
RETURN productos, incidencias, ingredientes, categorias, contiene, count(s) AS clasificado_en;

// ---------------------------------------------------------------------------
// 10) Ingredientes compartidos por más productos
// Ejemplo real: SALT 1227, SUGAR 1130, WATER 917
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
RETURN i.texto AS ingrediente, count(DISTINCT p) AS productos
ORDER BY productos DESC
LIMIT 8;

// ---------------------------------------------------------------------------
// 11) Ingredientes presentes en USDA y en Open Food Facts
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
WITH i, collect(DISTINCT p.fuente) AS fuentes, count(DISTINCT p) AS productos
WHERE size(fuentes) = 2
RETURN i.texto AS ingrediente, productos
ORDER BY productos DESC
LIMIT 8;

// ---------------------------------------------------------------------------
// 12) Categorías con más productos y cuántos tienen alguna incidencia
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:CLASIFICADO_EN]->(c:Categoria)
OPTIONAL MATCH (p)-[:TIENE_INCIDENCIA]->(inc:Incidencia)
WITH c, p, count(inc) AS n_inc
RETURN c.texto AS categoria,
       count(p) AS productos,
       sum(CASE WHEN n_inc > 0 THEN 1 ELSE 0 END) AS con_alerta
ORDER BY productos DESC
LIMIT 8;

// ---------------------------------------------------------------------------
// 13) El ingrediente compartido más frecuente, por fuente
// Ejemplo real: SALT | OpenFoodFacts 315 productos y 112 incidencias;
// USDA 912 productos y 105 incidencias
// ---------------------------------------------------------------------------
MATCH (p:Producto)-[:CONTIENE]->(i:Ingrediente)
WITH i, collect(DISTINCT p.fuente) AS fuentes, count(DISTINCT p) AS productos
WHERE size(fuentes) = 2
WITH i, productos
ORDER BY productos DESC
LIMIT 1
MATCH (q:Producto)-[:CONTIENE]->(i)
OPTIONAL MATCH (q)-[:TIENE_INCIDENCIA]->(inc:Incidencia)
RETURN i.texto AS ingrediente, q.fuente AS fuente,
       count(DISTINCT q) AS productos, count(DISTINCT inc) AS incidencias
ORDER BY fuente;

// ---------------------------------------------------------------------------
// 14) Ingredientes sueltos de un producto con lista compuesta
// Ejemplo real: USDA 1996127, YOGURT RAISINS, 10 ingredientes
// ---------------------------------------------------------------------------
MATCH (p:Producto {fuente:'USDA', id_fuente:'1996127'})-[r:CONTIENE]->(i:Ingrediente)
RETURN r.orden AS orden, i.texto AS ingrediente
ORDER BY r.orden;
