# articulo-71-cpeum

[![Verificar Iniciativas (Radar Normativo MX)](https://github.com/CoyStan/articulo-71-cpeum/actions/workflows/verify-iniciativas.yml/badge.svg)](https://github.com/CoyStan/articulo-71-cpeum/actions/workflows/verify-iniciativas.yml)

**Iniciativas ciudadanas de reforma a las leyes federales de México en formato abierto, verificadas automáticamente contra el servidor MCP oficial de [Radar Normativo MX](https://radar-normativo.com.mx/).**

> **Fundamento constitucional ([Art. 71, fr. IV de la CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71), edición `2026-10-07`):**
> *"El derecho de iniciar leyes o decretos compete: [...] IV. A los ciudadanos en un número equivalente, por lo menos, al cero punto trece por ciento de la lista nominal de electores, en los términos que señalen las leyes."*

Este repositorio está hecho **para las y los ciudadanos de México** (abogadas, abogados, estudiantes, colectivos, organizaciones civiles y cualquier persona interesada en mejorar nuestras leyes). Aquí cualquiera puede proponer, auditar, debatir y votar proyectos de reforma a leyes federales mexicanas con una regla de oro: **toda propuesta debe conectarse y validarse contra el MCP de Radar Normativo MX (`https://mcp.radar-normativo.com.mx/mcp`)**.

Ningún Pull Request pasa la verificación automática si inventa un artículo, altera una sola coma del texto vigente oficial o rompe citas en otras leyes mexicanas sin atenderlas.

---

## Cómo proponer y enviar tu reforma paso a paso

### Opción 1: Sin usar Git ni programar (para cualquier ciudadana o ciudadano)
1. Entra a [Propuesta Ciudadana (nuevo Issue)](https://github.com/CoyStan/articulo-71-cpeum/issues/new?template=propuesta-ciudadana.yml).
2. Explica con tus palabras qué problema público detectaste, qué ley federal crees que debe corregirse y qué cambio propones.
3. La comunidad y quienes usan el MCP de Radar Normativo MX te ayudarán a revisar el texto vigente y convertir tu idea en un Pull Request verificado.
4. También puedes abrir o sumarte a debates en [GitHub Discussions](https://github.com/CoyStan/articulo-71-cpeum/discussions).

### Opción 2: Redacta tu iniciativa en minutos conectando el MCP de Radar Normativo MX (recomendado)
Para que tu propuesta cumpla las reglas del repositorio, **conecta tu asistente de IA** (ChatGPT, Claude, Cursor, Codex, Antigravity o cualquier cliente compatible con MCP) al servidor público y gratuito de Radar Normativo MX (sin cuenta ni clave API):

- **URL del servidor MCP:** `https://mcp.radar-normativo.com.mx/mcp`
- Si clonas este repositorio en Cursor, Claude Code, Codex o Antigravity, el archivo [`.mcp.json`](.mcp.json) ya viene preconfigurado automáticamente:

```json
{
  "mcpServers": {
    "radar-normativo-mx": {
      "type": "http",
      "url": "https://mcp.radar-normativo.com.mx/mcp"
    }
  }
}
```

Una vez conectado al MCP, puedes copiar y pegar este prompt en tu asistente:

```text
Usa el servidor MCP de Radar Normativo MX (https://mcp.radar-normativo.com.mx/mcp) para preparar una iniciativa ciudadana federal para el repositorio articulo-71-cpeum.

1. Busca con search_laws y resolve_urn (con include_hashes=true) el texto vigente exacto de [ESCRIBE AQUÍ LA LEY Y ARTÍCULO O TEMA QUE QUIERES REFORMAR].
2. Revisa con citations_to y citations_from qué otras leyes mexicanas dependen de ese artículo.
3. Si la reforma deroga artículos, deroga fracciones o inserta párrafos, ejecuta check_reform_impact para verificar que no rompa citas en otras leyes.
4. Genera los archivos iniciativas/NNNN-slug/iniciativa.json (cumpliendo schemas/iniciativa.schema.json con baseline_edition_published_at, baseline_norm_sha256 y texto_vigente_citado exactos) e iniciativas/NNNN-slug/README.md (con Exposición de Motivos, Cuadro Comparativo, Artículos Transitorios y Aviso legal).
```

### Opción 3: Enviar tu Pull Request verificado
1. Haz **fork** de este repositorio y clónalo en tu computadora:
   ```bash
   git clone https://github.com/CoyStan/articulo-71-cpeum.git
   cd articulo-71-cpeum
   python3 -m venv .venv
   .venv/bin/pip install -r requirements-ci.txt
   ```
2. Agrega tu carpeta `iniciativas/NNNN-slug/` con `iniciativa.json` y `README.md` (puedes usar la [Iniciativa 0001](iniciativas/0001-lfra-art47-remision-cpeum-art17/) como plantilla).
3. Corre el verificador oficial contra Radar Normativo MX antes de subir tu cambio:
   ```bash
   .venv/bin/python scripts/verify_iniciativa.py iniciativas/NNNN-slug/
   .venv/bin/pytest -v
   ```
4. Abre tu **Pull Request**. GitHub Actions ejecutará la verificación automática y publicará un comentario con el dictamen técnico (huellas SHA-256, enlaces directos a cada artículo, citas impactadas y recibo determinista `receipt_id`).

### Cómo revisar y votar reformas de otras personas
- En cada Pull Request abierto, lee el **Cuadro Comparativo** y el **dictamen automático de Radar Normativo MX**.
- Reacciona con **👍** si respaldas la reforma o **👎** si estás en contra, y deja comentarios concretos sobre constitucionalidad, redacción o efectos jurídicos.
- Si el borrador supera la verificación técnica y el debate comunitario, cualquier colectivo ciudadano puede descargarlo (licencia de dominio público **CC0 1.0**) para recabar las firmas del **0.13% de la lista nominal** y presentarlo ante el Congreso de la Unión conforme a los [artículos 130 a 133 de la Ley Orgánica del Congreso General de los Estados Unidos Mexicanos](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A130).

---

## Qué revisa la verificación automática (Reform CI)

```mermaid
flowchart LR
    A["Ciudadanía / Juristas / Agente MCP"] -->|"Propuesta o Pull Request<br/>iniciativas/NNNN-slug/"| B["GitHub Actions<br/>verify-iniciativas.yml"]
    B --> C["scripts/verify_iniciativa.py<br/>Esquema JSON + README"]
    C -->|"POST /v1/resolve y /v1/verify"| D["Radar Normativo MX<br/>mcp.radar-normativo.com.mx"]
    C -->|"POST /v1/citations y /v1/citations-from"| D
    C -->|"POST /v1/impact (si hay cambio estructural)"| D
    D -->|"Huellas SHA-256 + Citas afectadas + receipt_id"| E["Dictamen automático en el PR<br/>+ Resumen de verificación"]
    E -->|"Votación ciudadana 👍 / 👎<br/>+ Discussions"| F["Borrador CC0 listo para<br/>firmas ante el INE (0.13%)"]
```

Cada Pull Request pasa cinco controles obligatorios contra el registro vivo de **824 leyes** y **304,129 unidades** de Radar Normativo MX:

1. **Estructura legislativa obligatoria:** valida `iniciativa.json` contra [`schemas/iniciativa.schema.json`](schemas/iniciativa.schema.json) y exige `Exposición de Motivos`, `Cuadro Comparativo`, `Artículos Transitorios` y `Aviso legal` en `README.md`.
2. **Existencia real de cada artículo (`/v1/resolve`):** comprueba que cada `(law_id, unit_id)` existe y parte de la edición y huella `norm_sha256` vigentes.
3. **Verificación criptográfica del texto vigente (`/v1/verify`):** garantiza que el texto vigente citado coincide exactamente con la copia oficial fechada del registro.
4. **Mapa de dependencias (`/v1/citations` y `/v1/citations-from`):** muestra qué artículos citan a la norma reformada y a qué otras normas remite, con enlaces clicables a `radar-normativo.com.mx`.
5. **Simulación de impacto estructural (`/v1/impact`):** si la propuesta deroga artículos, deroga fracciones o inserta párrafos, calcula un `receipt_id` verificable y bloquea el PR si rompe citas en otras leyes sin mitigación explícita.

---

## Iniciativa inaugural (#0001)

| ID | Iniciativa | Norma modificada | Estado CI |
| --- | --- | --- | --- |
| [`0001`](iniciativas/0001-lfra-art47-remision-cpeum-art17/) | Corrección de remisión constitucional desfasada (`párrafo cuarto` -> `párrafo quinto`) | [Ley Federal de Responsabilidad Ambiental, Art. 47](https://radar-normativo.com.mx/?view=leyes&law=ley-federal-de-responsabilidad-ambiental&article=article%3A47) (edición `2025-11-14`) | PASS |

**¿Qué corrige?** Desde la reforma constitucional del **15 de septiembre de 2017** al [artículo 17 de la CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A17&fecha=2017-09-15), el mandato sobre mecanismos alternativos de solución de controversias pasó del párrafo cuarto al **párrafo quinto** (mientras el párrafo cuarto regula las acciones colectivas). El párrafo segundo del artículo 47 de la LFRA (incluso después de la reforma del `2025-11-14` a su tercer párrafo) sigue citando el párrafo cuarto. La [Iniciativa 0001](iniciativas/0001-lfra-art47-remision-cpeum-art17/README.md) propone esa corrección puntual verificada de extremo a extremo.

### Ejemplo del dictamen que publica el bot en cada Pull Request

```markdown
## ✅ Radar Normativo MX: Verificación de Iniciativas (PASS)

| Registro vivo | Fecha de corte | Cobertura | Snapshot SHA-256 |
| --- | --- | --- | --- |
| `v2026.12.17-registry` | `2026-12-13` | 824 leyes / 304129 unidades | `052257162ff79e75...` |

### ✅ Iniciativa `0001` (lfra-art47-remision-cpeum-art17) [PASS]

| Artículo | Cambio | Edición | Huella SHA-256 | Texto vigente (`/v1/verify`) | Citas entrantes | Citas salientes |
| --- | --- | --- | --- | --- | ---: | ---: |
| ley-federal-de-responsabilidad-ambiental article:47 | `reforma` | `2025-11-14` ✅ | `ab4c6b042323...` ✅ | ✅ Coincidencia exacta | 1 | 4 |
```

Consulta [`CONTRIBUTING.md`](CONTRIBUTING.md) para la guía detallada paso a paso y la ruta constitucional completa ante el INE y el Congreso de la Unión, y [`AGENTS.md`](AGENTS.md) para reglas de uso con agentes MCP.

---

## Aviso legal

> La verificación automatizada de este repositorio opera sobre copias fechadas del registro de Radar Normativo MX (`https://mcp.radar-normativo.com.mx`). **No constituye asesoría legal, no determina cumplimiento normativo ni certifica vigencia oficial.** La aprobación o respaldo comunitario de un Pull Request no sustituye la recolección de firmas ciudadanas ni la verificación ante el Instituto Nacional Electoral prevista en el [Art. 71, fr. IV de la CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71) y la Ley Orgánica del Congreso General de los Estados Unidos Mexicanos. Consulte siempre el Diario Oficial de la Federación.

<details>
<summary>English summary</summary>

`articulo-71-cpeum` is a Spanish-first civic repository enabling Mexican citizens, lawyers, NGOs, and MCP-connected AI assistants to draft, verify, debate, and vote on federal legislative reform proposals under **Article 71, Section IV of Mexico's Constitution (CPEUM)** (citizen initiative requiring signatures from 0.13% of the voter roll verified by INE). Every Pull Request runs fail-closed CI against the public [Radar Normativo MX MCP server](https://mcp.radar-normativo.com.mx/mcp) (`/v1/resolve`, `/v1/verify`, `/v1/citations`, `/v1/citations-from`, `/v1/impact`). Tooling is MIT-licensed; citizen legislative drafts under `iniciativas/` are dedicated to the public domain (CC0 1.0).

</details>
