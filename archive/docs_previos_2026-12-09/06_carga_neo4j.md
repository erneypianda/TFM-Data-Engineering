# Carga PostgreSQL → Neo4j

## Ejecutar la carga

```powershell
cd C:\Users\G6143\Desktop\TFM-Data-Engineering
.\.venv\Scripts\Activate.ps1
python src/cargar_neo4j.py
# Segunda vez (idempotencia):
python src/cargar_neo4j.py
```

No modifica PostgreSQL ni los CSV. No imprime contraseñas.

## Archivos

| Archivo | Uso |
|---|---|
| `src/cargar_neo4j.py` | Carga + VERIFY |
| `cypher/01_restricciones.cypher` | Constraints / índices |
| `cypher/02_consultas_ejemplo.cypher` | Consultas para Neo4j Browser |
| `docs/05_modelo_neo4j.md` | Modelo conceptual |

## Cómo usar las consultas en Neo4j Desktop

1. Abre la instancia `tfm_alimentos` → Open Neo4j Browser.
2. Abre `cypher/02_consultas_ejemplo.cypher`.
3. Copia **un bloque** cada vez (desde el comentario hasta el `;`) y ejecútalo.

## Identidades

- **2** relaciones `Producto(USDA) → Producto(OFF)` (`interseccion_csv`)
- **1.407** relaciones `Producto(USDA) → EvidenciaOff` (`consulta_api_off`)
- Tipos: `IDENTIDAD_COMPATIBLE` / `DUDOSA` / `INCOMPATIBLE` (1321 / 77 / 11)
