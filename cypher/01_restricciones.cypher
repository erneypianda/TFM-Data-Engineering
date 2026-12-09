CREATE CONSTRAINT fuente_nombre IF NOT EXISTS FOR (f:Fuente) REQUIRE f.nombre IS UNIQUE;
CREATE CONSTRAINT producto_clave IF NOT EXISTS FOR (p:Producto) REQUIRE (p.fuente, p.id_fuente) IS UNIQUE;
CREATE CONSTRAINT gtin_codigo IF NOT EXISTS FOR (g:Gtin) REQUIRE g.gtin14 IS UNIQUE;
CREATE CONSTRAINT marca_nombre IF NOT EXISTS FOR (m:Marca) REQUIRE m.nombre IS UNIQUE;
CREATE CONSTRAINT ingrediente_id IF NOT EXISTS FOR (i:IngredienteTexto) REQUIRE i.texto_id IS UNIQUE;
CREATE CONSTRAINT incidencia_uid IF NOT EXISTS FOR (i:Incidencia) REQUIRE i.incidencia_uid IS UNIQUE;
CREATE CONSTRAINT evidencia_gtin IF NOT EXISTS FOR (e:EvidenciaOff) REQUIRE e.gtin14 IS UNIQUE;
CREATE INDEX producto_gtin IF NOT EXISTS FOR (p:Producto) ON (p.codigo_gtin14);
CREATE INDEX incidencia_regla IF NOT EXISTS FOR (i:Incidencia) ON (i.regla);
