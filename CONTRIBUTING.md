# Guía para contribuir a `articulo-71-cpeum`

Este repositorio permite a cualquier ciudadana, ciudadano, abogada, abogado, colectivo, organización civil o agente conectado al MCP de **Radar Normativo MX** proponer, auditar, debatir y perfeccionar proyectos de reforma a leyes federales mexicanas como **Pull Requests verificados automáticamente**.

## 1. Dos caminos para participar

### A. Sin usar Git (para cualquier persona)
1. Abre un [Issue de propuesta ciudadana](https://github.com/CoyStan/articulo-71-cpeum/issues/new?template=propuesta-ciudadana.yml).
2. Indica qué ley federal deseas reformar, el problema público que detectas y el cambio concreto que propones (por ejemplo: auditoría de programas públicos, transparencia presupuestal, armonización de referencias o protección de derechos).
3. Colaboradores de la comunidad (o agentes conectados a `.mcp.json`) tomarán tu propuesta, consultarán el texto vigente en Radar Normativo MX y abrirán un Pull Request verificado citando tu Issue.

### B. Abriendo un Pull Request verificado (personas técnicas, juristas o agentes)
1. **Haz fork y clona el repositorio** (o crea una rama desde `main`):
   ```bash
   git clone https://github.com/CoyStan/articulo-71-cpeum.git
   cd articulo-71-cpeum
   python3 -m venv .venv
   .venv/bin/pip install -r requirements-ci.txt
   ```
2. **Consulta el texto vigente exacto en Radar Normativo MX:**
   - Desde un cliente MCP compatible (Claude Code, Cursor, VS Code, etc.), el archivo `.mcp.json` ya apunta a `https://mcp.radar-normativo.com.mx/mcp` (sin clave API).
   - O consulta directamente por HTTP con `User-Agent` explícito:
     ```bash
     curl -sS -X POST -H 'User-Agent: articulo-71-cpeum-dev/1.0' \
       -H 'Content-Type: application/json' \
       -d '{"law_id":"ley-federal-de-responsabilidad-ambiental","unit_id":"article:47","include_hashes":true}' \
       https://mcp.radar-normativo.com.mx/v1/resolve
     ```
3. **Crea el directorio de tu iniciativa:** `iniciativas/<NNNN>-<slug>/` usando el siguiente número consecutivo de 4 dígitos (por ejemplo `iniciativas/0002-mi-reforma/`).
   - `iniciativa.json`: debe cumplir estrictamente [`schemas/iniciativa.schema.json`](schemas/iniciativa.schema.json), incluyendo `baseline_edition_published_at`, `baseline_norm_sha256` y `texto_vigente_citado` exactos de `/v1/resolve`.
   - `README.md`: debe contener los apartados obligatorios:
     - `## Exposición de Motivos`
     - `## Cuadro Comparativo`
     - `## Artículos Transitorios`
     - `## Aviso legal`
4. **Si tu reforma deroga artículos, deroga fracciones o inserta párrafos:**
   - Declara esas operaciones en `operaciones_impacto` dentro de `iniciativa.json`.
   - El verificador ejecutará `/v1/impact` contra el grafo nacional de citas y rechazará el PR en modo fallo cerrado si alguna ley o artículo dependiente queda roto sin atención.
   - Para resolver un hallazgo, agrega en `cambios` la actualización de los artículos dependientes o documenta la justificación explícita en `mitigaciones_aceptadas`.
5. **Verifica localmente antes de enviar tu Pull Request:**
   ```bash
   .venv/bin/python scripts/verify_iniciativa.py iniciativas/<NNNN>-<slug>/
   .venv/bin/pytest -v
   ```
6. **Abre el Pull Request:** GitHub Actions ejecutará automáticamente el Reform CI de Radar Normativo MX y publicará el reporte de verificación (huellas criptográficas, radio de dependencias y `receipt_id` si aplica) como comentario en tu PR.

## 2. Revisión comunitaria y votación

- **Votación rápida en Pull Requests:** usa la reacción **👍** para respaldar la iniciativa o **👎** para manifestar desacuerdo, acompañado de comentarios constructivos sobre constitucionalidad, técnica legislativa o impacto presupuestal.
- **Debate abierto:** utiliza [GitHub Discussions](https://github.com/CoyStan/articulo-71-cpeum/discussions) para discutir prioridades, formar grupos de trabajo o coordinar campañas ciudadanas antes y después de la revisión técnica.

## 3. Del Pull Request al Congreso de la Unión (ruta constitucional real)

Aprobar un Pull Request en GitHub significa que el proyecto superó la verificación técnica y el escrutinio abierto de esta comunidad, pero **no** lo convierte en ley ni lo presenta automáticamente ante el Congreso.

El camino constitucional formal para una **Iniciativa Ciudadana federal** está regulado en:

1. **[Art. 71, fr. IV CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71)** (edición `2026-10-07`): otorga el derecho de iniciar leyes o decretos federales a las y los ciudadanos en un número equivalente, por lo menos, al **0.13% de la lista nominal de electores**.
2. **[Art. 130 de la Ley Orgánica del Congreso General de los Estados Unidos Mexicanos (LOCGEUM)](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A130)** (edición `2025-07-07`): las iniciativas ciudadanas pueden versar sobre materias de competencia del Congreso de la Unión y siguen el procedimiento legislativo una vez verificadas por la autoridad electoral.
3. **[Art. 131 LOCGEUM](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A131)**: requisitos de presentación escrita ante la Presidencia de la Cámara de Diputados o de Senadores (si trata de empréstitos, contribuciones, impuestos o reclutamiento de tropas, la Cámara de origen es siempre la de Diputados), representante designado para notificaciones, identificación del proyecto en cada hoja y firmas con nombre completo y clave de elector o número OCR de la credencial para votar vigente.
4. **[Art. 132 LOCGEUM](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A132)**: la Mesa Directiva remite el expediente al **Instituto Nacional Electoral (INE)**, que verifica el umbral del **0.13% de la lista nominal** (incluyendo un ejercicio muestral de autenticidad de firmas) en un plazo máximo de **30 días naturales**. Verificado el umbral, la iniciativa se turna a comisión para dictamen conforme al proceso legislativo del artículo 72 constitucional.
5. **[Art. 133 LOCGEUM](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A133)**: el representante ciudadano designado debe ser convocado por la comisión dictaminadora para exponer la propuesta y puede asistir con derecho a voz a las sesiones públicas previas a la deliberación y votación.

Todas las iniciativas bajo `iniciativas/` se publican en dominio público (**CC0 1.0**) para que cualquier colectivo ciudadano o legislador pueda descargarlas, recabar firmas y presentarlas formalmente.

## 4. Código de conducta y rigor técnico

- Argumenta sobre el texto normativo, la evidencia y los efectos jurídicos, nunca con ataques personales.
- No inventes artículos, citas ni textos vigentes: todo dato normativo debe ser verificable contra el registro de Radar Normativo MX y el Diario Oficial de la Federación.
