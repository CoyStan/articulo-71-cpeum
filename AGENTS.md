# AGENTS.md

Operating rules for automated agents contributing legislative initiatives, reviews, or tooling to `articulo-71-cpeum`.

## 1. Connect to the Live Radar Normativo MX MCP Server

This repository ships `.mcp.json` pointing to the public Streamable HTTP endpoint:

- **MCP endpoint:** `https://mcp.radar-normativo.com.mx/mcp` (no API key required)
- **REST API base:** `https://mcp.radar-normativo.com.mx` (always send a descriptive `User-Agent` header such as `articulo-71-cpeum-ci/1.0`)

Never quote statutory text from memory. Every article, hash, edition date, citation, and historical diff MUST come directly from live queries against `https://mcp.radar-normativo.com.mx`.

## 2. Standard Workflow to Draft a Verified Citizen Initiative

1. **Locate the statute and unit:** call `search_laws` (filter `level: "federal"`) and `search_text` or `resolve_urn` (`include_hashes: true`).
2. **Inspect historical context and citations:**
   - Call `list_editions` and `compare_units` when fixing shifted references or explaining legislative history.
   - Call `citations_to` and `citations_from` (`limit: 20`) to map incoming and outgoing statutory dependencies.
3. **Simulate structural changes:** if the reform repeals an article, repeals a fraction, or inserts a paragraph, call `check_reform_impact` (`/v1/impact`) and copy the exact `operaciones_impacto` entries into `iniciativa.json`.
   - If `verdict != "clean"`, either expand the bill to update every affected downstream article or document each explicitly accepted impact in `mitigaciones_aceptadas`.
4. **Create the initiative directory `iniciativas/<NNNN>-<slug>/`:**
   - `iniciativa.json`: must strictly conform to `schemas/iniciativa.schema.json`. Copy `body_text` verbatim into `texto_vigente_citado`, `norm_sha256` into `baseline_norm_sha256`, and `sources[0].edition_published_at` into `baseline_edition_published_at`.
   - `README.md`: must include `## Exposición de Motivos`, `## Cuadro Comparativo`, `## Artículos Transitorios`, and `## Aviso legal`, using clickable Markdown links to `radar_url` for every cited provision.
5. **Run the fail-closed verifier and test suite locally before opening a PR:**
   ```bash
   python scripts/verify_iniciativa.py iniciativas/<NNNN>-<slug>/
   pytest -v
   ```

## 3. Hard Guardrails

- **Fail closed:** never bypass schema checks, hash checks, or `/v1/impact` findings. Never fabricate `norm_sha256` values or mock laws.
- **Federal scope:** initiatives in this repository target federal statutes under `CPEUM Art. 71, fr. IV` (`ambito: "federal"`).
- **Legal boundaries:** clearly state in every draft that automated verification operates on dated copies and is not legal advice, a compliance ruling, or a certification of vigencia.
- **Formatting and hygiene:**
  - Keep prose clear, factual, and non-partisan.
  - Cite clickable `radar_url` Markdown links for human readers (show SHA-256 hashes only in structured metadata or verification tables).
  - Keep commit messages concise and free of automated attribution trailers.
  - Do not use em-dashes in documentation or commit messages; use colons, commas, or parentheses instead.
