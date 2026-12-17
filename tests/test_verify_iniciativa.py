"""Unit and live integration tests for scripts/verify_iniciativa.py.

All integration tests query the live Radar Normativo MX API using real federal
statutes. Zero synthetic mock laws are used.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import verify_iniciativa as verifier  # noqa: E402

INAUGURAL_DIR = (
    REPO_ROOT / "iniciativas" / "0001-lfra-art47-remision-cpeum-art17"
)


@pytest.fixture(scope="module")
def schema() -> dict:
    return verifier.load_schema()


@pytest.fixture(scope="module")
def live_client() -> verifier.RadarClient:
    return verifier.RadarClient()


@pytest.fixture(scope="module")
def live_capabilities(live_client: verifier.RadarClient) -> dict:
    return live_client.capabilities()


def _load_inaugural_payload() -> dict:
    return json.loads((INAUGURAL_DIR / "iniciativa.json").read_text(encoding="utf-8"))


def _write_temp_initiative(
    tmp_path: Path, dir_name: str, payload: dict, readme_text: str | None = None
) -> Path:
    init_dir = tmp_path / dir_name
    init_dir.mkdir(parents=True, exist_ok=True)
    (init_dir / "iniciativa.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    if readme_text is None:
        readme_text = (INAUGURAL_DIR / "README.md").read_text(encoding="utf-8")
    (init_dir / "README.md").write_text(readme_text, encoding="utf-8")
    return init_dir


# ---------------------------------------------------------------------------
# Unit tests: schema & Markdown section validation
# ---------------------------------------------------------------------------


def test_schema_accepts_inaugural_iniciativa(schema: dict) -> None:
    payload = _load_inaugural_payload()
    assert verifier.validate_schema(payload, schema) == []


def test_schema_rejects_missing_required_fields_and_invalid_values(
    schema: dict,
) -> None:
    bad = _load_inaugural_payload()
    bad["ambito"] = "estatal"
    bad["id"] = "1"
    bad["campo_no_permitido"] = True
    bad["cambios"][0]["unit_id"] = "art_47"
    del bad["resumen"]

    errors = verifier.validate_schema(bad, schema)
    joined = "\n".join(errors)
    assert "ambito" in joined
    assert "id" in joined
    assert "campo_no_permitido" in joined
    assert "unit_id" in joined
    assert "resumen" in joined


def test_readme_validator_catches_missing_headings_and_disclaimer() -> None:
    minimal_readme = "# Solo un titulo\n\nTexto sin secciones requeridas.\n"
    errors = verifier.validate_readme_sections(minimal_readme)
    joined = "\n".join(errors)
    assert "Exposición de Motivos" in joined
    assert "Cuadro Comparativo" in joined
    assert "Artículos Transitorios" in joined
    assert "legal disclaimer" in joined.lower()


def test_readme_validator_accepts_inaugural_readme() -> None:
    readme_text = (INAUGURAL_DIR / "README.md").read_text(encoding="utf-8")
    assert verifier.validate_readme_sections(readme_text) == []


# ---------------------------------------------------------------------------
# Live integration tests against https://mcp.radar-normativo.com.mx
# ---------------------------------------------------------------------------


def test_live_positive_inaugural_initiative_passes(
    schema: dict,
    live_client: verifier.RadarClient,
    live_capabilities: dict,
) -> None:
    report = verifier.verify_initiative_dir(INAUGURAL_DIR, live_client, schema)

    assert report.passed is True, f"Unexpected errors: {report.errors}"
    assert report.errors == []
    assert len(report.changes) == 1

    change = report.changes[0]
    assert change.found is True
    assert change.edition_match is True
    assert change.baseline_hash_match is True
    assert change.exact_match is True
    assert change.normalized_match is True
    assert change.incoming_total >= 1
    assert change.outgoing_total >= 1
    assert change.radar_url and "radar-normativo.com.mx" in change.radar_url

    markdown = verifier.render_markdown_report(live_capabilities, [report])
    assert "(PASS)" in markdown
    assert live_capabilities["release"] in markdown
    assert "https://radar-normativo.com.mx/" in markdown
    assert "👍" in markdown and "👎" in markdown


def test_live_negative_nonexistent_article_rejected_fail_closed(
    tmp_path: Path,
    schema: dict,
    live_client: verifier.RadarClient,
) -> None:
    payload = copy.deepcopy(_load_inaugural_payload())
    payload["id"] = "9001"
    payload["slug"] = "articulo-inexistente"
    payload["cambios"][0]["law_id"] = "cff"
    payload["cambios"][0]["unit_id"] = "article:99999"

    init_dir = _write_temp_initiative(
        tmp_path, "9001-articulo-inexistente", payload
    )
    report = verifier.verify_initiative_dir(init_dir, live_client, schema)

    assert report.passed is False
    assert report.changes[0].found is False
    assert any("not found" in err.lower() for err in report.errors)


def test_live_negative_tampered_text_fails_cryptographic_verification(
    tmp_path: Path,
    schema: dict,
    live_client: verifier.RadarClient,
) -> None:
    payload = copy.deepcopy(_load_inaugural_payload())
    payload["id"] = "9002"
    payload["slug"] = "texto-alterado"
    payload["cambios"][0]["texto_vigente_citado"] = (
        payload["cambios"][0]["texto_vigente_citado"].replace(
            "vías colaborativas", "vías alteradas manualmente"
        )
    )

    init_dir = _write_temp_initiative(tmp_path, "9002-texto-alterado", payload)
    report = verifier.verify_initiative_dir(init_dir, live_client, schema)

    assert report.passed is False
    assert report.changes[0].found is True
    assert report.changes[0].normalized_match is False
    assert any("cryptographic verification" in err.lower() for err in report.errors)


def test_live_negative_unmitigated_breaking_repeal_caught_by_impact(
    tmp_path: Path,
    schema: dict,
    live_client: verifier.RadarClient,
    live_capabilities: dict,
) -> None:
    # Fetch real live baseline of CFF Art. 17-H Bis so only /v1/impact triggers failure.
    resolved = live_client.resolve("cff", "article:17-h-bis")
    assert resolved.get("found") is True

    payload = copy.deepcopy(_load_inaugural_payload())
    payload["id"] = "9003"
    payload["slug"] = "derogacion-cff-17-h-bis"
    payload["titulo"] = (
        "Prueba de impacto estructural: derogación del artículo 17-H Bis del CFF"
    )
    payload["categoria"] = "fiscal"
    payload["cambios"] = [
        {
            "law_id": "cff",
            "unit_id": "article:17-h-bis",
            "tipo_cambio": "derogacion",
            "baseline_edition_published_at": resolved["sources"][0][
                "edition_published_at"
            ],
            "baseline_norm_sha256": resolved["norm_sha256"],
            "texto_vigente_citado": resolved["body_text"],
            "texto_propuesto": "",
            "justificacion": "Caso de prueba negativo para confirmar que el verificador bloquea derogaciones con citas rotas sin mitigar.",
        }
    ]
    payload["operaciones_impacto"] = [
        {
            "op": "repeal_article",
            "law_id": "cff",
            "unit_id": "article:17-h-bis",
        }
    ]
    payload["mitigaciones_aceptadas"] = []

    init_dir = _write_temp_initiative(
        tmp_path, "9003-derogacion-cff-17-h-bis", payload
    )
    report = verifier.verify_initiative_dir(init_dir, live_client, schema)

    assert report.passed is False
    assert report.changes[0].found is True
    assert report.changes[0].normalized_match is True
    assert report.impact is not None
    assert report.impact.receipt_id is not None
    assert report.impact.receipt_id.startswith("rcpt:")
    assert report.impact.verdict != "clean"
    assert len(report.impact.unmitigated_findings) > 0
    assert any(
        f.get("radar_url", "").startswith("https://radar-normativo.com.mx/")
        for f in report.impact.unmitigated_findings
    )

    markdown = verifier.render_markdown_report(live_capabilities, [report])
    assert "(FAIL)" in markdown
    assert report.impact.receipt_id in markdown
    assert "https://radar-normativo.com.mx/" in markdown
