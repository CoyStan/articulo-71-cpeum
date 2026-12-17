# AGENTS.md

Reglas de operación para agentes y asistentes de IA que redacten, revisen o auditen iniciativas ciudadanas en `articulo-71-cpeum`.

## 1. Conéctate siempre al servidor MCP vivo de Radar Normativo MX

Este repositorio incluye `.mcp.json` apuntando al endpoint público Streamable HTTP (sin clave API):

- **Endpoint MCP:** `https://mcp.radar-normativo.com.mx/mcp`
- **API REST base:** `https://mcp.radar-normativo.com.mx` (envía siempre un encabezado `User-Agent` descriptivo, por ejemplo `articulo-71-cpeum-ci/1.0`)

Nunca cites texto legal de memoria. Cada artículo, huella `norm_sha256`, fecha de edición, remisión y comparación histórica DEBE provenir de consultas en vivo a `https://mcp.radar-normativo.com.mx`.

## 2. Flujo obligatorio para redactar una iniciativa ciudadana verificada

1. **Ubica la ley federal y el artículo exacto:** llama a `search_laws` (filtrando `level: "federal"`), `search_text` o `resolve_urn` (`include_hashes: true`).
2. **Revisa historial y dependencias:**
   - Usa `list_editions` y `compare_units` para documentar el origen histórico de la reforma o el desplazamiento de párrafos.
   - Usa `citations_to` y `citations_from` (`limit: 20`) para mapear qué leyes citan o son citadas por el artículo reformado.
3. **Simula impactos estructurales:** si la iniciativa deroga artículos, deroga fracciones o inserta párrafos, ejecuta `check_reform_impact` (`/v1/impact`) e incluye exactamente esas operaciones en `operaciones_impacto` dentro de `iniciativa.json`.
   - Si `verdict != "clean"`, amplía el proyecto para armonizar cada artículo dependiente o justifica explícitamente cada hallazgo en `mitigaciones_aceptadas`.
4. **Crea la carpeta `iniciativas/<NNNN>-<slug>/`:**
   - `iniciativa.json`: debe cumplir estrictamente `schemas/iniciativa.schema.json`. Copia literalmente `body_text` en `texto_vigente_citado`, `norm_sha256` en `baseline_norm_sha256` y `sources[0].edition_published_at` en `baseline_edition_published_at`.
   - `README.md`: escrito en español claro para la ciudadanía mexicana, con los cuatro apartados obligatorios (`## Exposición de Motivos`, `## Cuadro Comparativo`, `## Artículos Transitorios` y `## Aviso legal`) y enlaces clicables `radar_url` para cada disposición citada.
5. **Ejecuta el verificador y las pruebas antes de abrir un Pull Request:**
   ```bash
   python scripts/verify_iniciativa.py iniciativas/<NNNN>-<slug>/
   pytest -v
   ```

## 3. Reglas estrictas (fallo cerrado)

- **Cero datos sintéticos o inventados:** nunca inventes huellas `norm_sha256`, fechas de edición ni artículos inexistentes, ni desactives las verificaciones de esquema, hash o `/v1/impact`.
- **Ámbito federal:** las iniciativas de este repositorio corresponden a ordenamientos federales conforme al `Art. 71, fr. IV CPEUM` (`ambito: "federal"`).
- **Límites legales:** incluye siempre el aviso de que la verificación automática opera sobre copias fechadas del registro de Radar Normativo MX y no constituye asesoría legal, dictamen de cumplimiento ni certificación de vigencia oficial.
- **Estilo e higiene:**
  - Prioriza el español claro, objetivo y apartidista pensado para ciudadanas y ciudadanos en México.
  - Para lectores humanos, cita `radar_url` como enlace Markdown clicable (reserva las huellas SHA-256 para los metadatos JSON y las tablas de verificación).
  - Mantén los mensajes de commit concisos y sin atribuciones automáticas.
  - No uses rayas largas (em-dash) en documentación ni commits; usa dos puntos, comas o paréntesis.
