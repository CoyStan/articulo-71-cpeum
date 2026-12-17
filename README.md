# articulo-71-cpeum

[![Verify Iniciativas (Radar Normativo MX)](https://github.com/CoyStan/articulo-71-cpeum/actions/workflows/verify-iniciativas.yml/badge.svg)](https://github.com/CoyStan/articulo-71-cpeum/actions/workflows/verify-iniciativas.yml)

**Pull Requests para las leyes federales de México, verificados criptográficamente contra el servidor MCP vivo de [Radar Normativo MX](https://radar-normativo.com.mx/).**

> **Fundamento constitucional ([Art. 71, fr. IV CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71), edición `2026-10-07`):**
> *"El derecho de iniciar leyes o decretos compete: [...] IV. A los ciudadanos en un número equivalente, por lo menos, al cero punto trece por ciento de la lista nominal de electores, en los términos que señalen las leyes."*

Este repositorio abierto permite que ciudadanas, ciudadanos, juristas, organizaciones civiles y agentes conectados a `https://mcp.radar-normativo.com.mx/mcp` redacten, auditen, debatan y voten proyectos de reforma a leyes federales mexicanas con verificación automatizada en modo **fallo cerrado** (*fail-closed*): ningún Pull Request pasa CI si cita un artículo inexistente, altera una sola coma del texto vigente o rompe citas en otras leyes sin mitigación explícita.

---

## Cómo funciona (Arquitectura Reform CI)

```mermaid
flowchart LR
    A["Ciudadanía / Juristas / Agente MCP"] -->|"Issue o Pull Request<br/>iniciativas/NNNN-slug/"| B["GitHub Actions<br/>verify-iniciativas.yml"]
    B --> C["scripts/verify_iniciativa.py<br/>Esquema JSON + README"]
    C -->|"POST /v1/resolve & /v1/verify"| D["Radar Normativo MX<br/>mcp.radar-normativo.com.mx"]
    C -->|"POST /v1/citations & /v1/citations-from"| D
    C -->|"POST /v1/impact (si hay cambio estructural)"| D
    D -->|"Huellas SHA-256 + Blast Radius + receipt_id"| E["Comentario fijo en PR<br/>+ GitHub Step Summary"]
    E -->|"Votación comunitaria 👍 / 👎<br/>+ Discussions"| F["Borrador CC0 listo para<br/>firmas INE (0.13% lista nominal)"]
```

Cada Pull Request ejecuta automáticamente cinco verificaciones contra el registro vivo de **824 leyes** y **304,129 unidades** de Radar Normativo MX:

1. **Esquema estricto y estructura parlamentaria:** valida `iniciativa.json` contra [`schemas/iniciativa.schema.json`](schemas/iniciativa.schema.json) y exige `Exposición de Motivos`, `Cuadro Comparativo`, `Artículos Transitorios` y `Aviso legal` en `README.md`.
2. **Existencia real de la norma (`/v1/resolve`):** demuestra que cada `(law_id, unit_id)` existe y que la iniciativa parte de la edición y huella `norm_sha256` vigentes.
3. **Integridad criptográfica del texto citado (`/v1/verify`):** comprueba que `texto_vigente_citado` coincide criptográficamente con la copia oficial fechada del registro.
4. **Radio de dependencias (`/v1/citations` y `/v1/citations-from`):** expone qué artículos citan a la norma reformada y a qué otras normas remite, con enlaces directos a `radar-normativo.com.mx`.
5. **Simulación de impacto estructural (`/v1/impact`):** cuando la iniciativa deroga artículos, deroga fracciones o inserta párrafos, genera un `receipt_id` determinista y bloquea el PR si existen citas rotas sin mitigar.

---

## Iniciativa inaugural (#0001)

| ID | Iniciativa | Norma modificada | Estado CI |
| --- | --- | --- | --- |
| [`0001`](iniciativas/0001-lfra-art47-remision-cpeum-art17/) | Corrección de remisión constitucional desfasada (`párrafo cuarto` -> `párrafo quinto`) | [Ley Federal de Responsabilidad Ambiental, Art. 47](https://radar-normativo.com.mx/?view=leyes&law=ley-federal-de-responsabilidad-ambiental&article=article%3A47) (edición `2025-11-14`) | PASS |

**¿Qué corrige?** Desde la reforma constitucional del **15 de septiembre de 2017** al [artículo 17 de la CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A17&fecha=2017-09-15), el mandato sobre mecanismos alternativos de solución de controversias pasó del párrafo cuarto al **párrafo quinto** (mientras el párrafo cuarto regula las acciones colectivas). El párrafo segundo del artículo 47 de la LFRA (incluso tras la reforma del `2025-11-14` a su tercer párrafo) sigue citando el párrafo cuarto. La [Iniciativa 0001](iniciativas/0001-lfra-art47-remision-cpeum-art17/README.md) propone la corrección mínima puntual verificada de extremo a extremo.

### Ejemplo de reporte generado por Reform CI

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

---

## Inicio rápido (Quickstart)

### 1. Proponer una idea sin usar Git
Abre un [Issue de Propuesta Ciudadana](https://github.com/CoyStan/articulo-71-cpeum/issues/new?template=propuesta-ciudadana.yml) o únete a [GitHub Discussions](https://github.com/CoyStan/articulo-71-cpeum/discussions).

### 2. Conectar un agente al MCP de Radar Normativo MX
Este repositorio incluye [`.mcp.json`](.mcp.json) preconfigurado (Streamable HTTP, sin clave API):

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

Consulta [`AGENTS.md`](AGENTS.md) para el flujo completo de redacción verificada.

### 3. Verificar localmente una iniciativa

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-ci.txt
.venv/bin/python scripts/verify_iniciativa.py
.venv/bin/pytest -v
```

### 4. Participar, revisar y votar
- En cada Pull Request, reacciona con **👍** (a favor) o **👎** (en contra) y aporta argumentos jurídicos o técnicos.
- Consulta [`CONTRIBUTING.md`](CONTRIBUTING.md) para conocer los requisitos formales de presentación y verificación de firmas ante el INE conforme a los [artículos 130 a 133 de la Ley Orgánica del Congreso General de los Estados Unidos Mexicanos](https://radar-normativo.com.mx/?view=leyes&law=ley-organica-del-congreso-general-de-los-estados-unidos-mexicanos&article=article%3A130).

---

## English Overview

**`articulo-71-cpeum`** brings GitHub Pull Requests and fail-closed continuous integration to Mexican citizen-proposed federal legislation under **Article 71, Section IV of Mexico's Constitution (CPEUM)**, which grants citizens representing at least **0.13% of the voter roll** (*lista nominal de electores*) the constitutional right to introduce federal bills.

- **Structured bills:** Every initiative in `iniciativas/<NNNN-slug>/` pairs a strict `iniciativa.json` (validated by [`schemas/iniciativa.schema.json`](schemas/iniciativa.schema.json)) with a human-readable `README.md` (`Exposición de Motivos`, `Cuadro Comparativo`, `Artículos Transitorios`, and legal disclaimer).
- **Live fail-closed CI:** On every Pull Request, [`scripts/verify_iniciativa.py`](scripts/verify_iniciativa.py) queries the live [Radar Normativo MX](https://mcp.radar-normativo.com.mx) registry to verify that cited statutes exist (`/v1/resolve`), quoted current text matches its official SHA-256 hash (`/v1/verify`), dependency citations are mapped (`/v1/citations`, `/v1/citations-from`), and structural edits do not silently break downstream laws (`/v1/impact`).
- **MCP-native drafting:** [`.mcp.json`](.mcp.json) connects compatible AI clients directly to `https://mcp.radar-normativo.com.mx/mcp` (Streamable HTTP, no API key needed).
- **Open licensing:** Code and CI tooling are **MIT-licensed**; citizen legislative drafts under `iniciativas/` are dedicated to the public domain (**CC0 1.0**) so anyone can collect signatures and submit them to Congress.

---

## Aviso legal

> La verificación automatizada de este repositorio opera sobre copias fechadas del registro de Radar Normativo MX (`https://mcp.radar-normativo.com.mx`). **No constituye asesoría legal, no determina cumplimiento normativo ni certifica vigencia oficial.** La aprobación o respaldo comunitario de un Pull Request no sustituye la recolección de firmas ciudadanas ni la verificación ante el Instituto Nacional Electoral prevista en el [Art. 71, fr. IV de la CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71) y la Ley Orgánica del Congreso General de los Estados Unidos Mexicanos. Consulte siempre el Diario Oficial de la Federación.
