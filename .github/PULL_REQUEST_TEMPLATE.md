## Resumen de la iniciativa

- **Directorio de iniciativa:** `iniciativas/NNNN-slug/`
- **Ley(es) federal(es) modificada(s):**
- **Categoría:**
- **Issue relacionada (opcional):** #

## Lista de verificación técnica (Radar Normativo MX)

- [ ] Consulté el texto vigente exacto en `https://mcp.radar-normativo.com.mx` (o vía `.mcp.json`).
- [ ] `iniciativa.json` cumple estrictamente `schemas/iniciativa.schema.json` y el nombre del directorio coincide con `<id>-<slug>`.
- [ ] `baseline_edition_published_at` y `baseline_norm_sha256` corresponden a la edición viva reportada por `/v1/resolve`.
- [ ] `README.md` incluye **Exposición de Motivos**, **Cuadro Comparativo**, **Artículos Transitorios** y **Aviso legal**.
- [ ] Si la propuesta deroga artículos, deroga fracciones o inserta párrafos, incluí `operaciones_impacto` y revisé el impacto estructural en `/v1/impact`.
- [ ] Ejecuté localmente `python scripts/verify_iniciativa.py iniciativas/NNNN-slug/` con resultado `PASS`.

## Nota legal y licencia

Confirmo que el borrador legislativo incluido bajo `iniciativas/` se dedica al dominio público bajo **CC0 1.0** (ver `LICENSE`) y entiendo que este Pull Request es un ejercicio abierto de redacción y revisión ciudadana, no asesoría legal ni presentación formal ante el Congreso de la Unión.
