#!/usr/bin/env python3
"""Fail-closed verifier for Mexican citizen legislative initiatives.

Validates each initiative directory against schemas/iniciativa.schema.json,
checks required README.md sections, and verifies every cited statutory article
and structural impact operation against the live Radar Normativo MX API.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

DEFAULT_API_BASE = "https://mcp.radar-normativo.com.mx"
DEFAULT_USER_AGENT = "articulo-71-cpeum-ci/1.0"
DEFAULT_TIMEOUT_SECONDS = 25
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA_PATH = REPO_ROOT / "schemas" / "iniciativa.schema.json"
DEFAULT_INICIATIVAS_DIR = REPO_ROOT / "iniciativas"
STICKY_COMMENT_MARKER = "<!-- articulo-71-ci-report -->"

REQUIRED_HEADINGS = (
    ("exposicion de motivos", "Exposición de Motivos"),
    ("cuadro comparativo", "Cuadro Comparativo"),
    ("articulos transitorios", "Artículos Transitorios"),
)

DISCLAIMER_SIGNALS = (
    "aviso legal",
    "descargo de responsabilidad",
    "no constituye asesoria legal",
    "no es asesoria legal",
    "no sustituye el proceso legislativo",
)


def _strip_accents_lower(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", without_marks).strip().lower()


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def load_schema(schema_path: Path = DEFAULT_SCHEMA_PATH) -> dict[str, Any]:
    with schema_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_schema(data: Any, schema: dict[str, Any]) -> list[str]:
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda err: list(err.path))
    formatted: list[str] = []
    for err in errors:
        location = ".".join(str(part) for part in err.path) or "$"
        formatted.append(f"Schema error at {location}: {err.message}")
    return formatted


def validate_readme_sections(readme_text: str) -> list[str]:
    errors: list[str] = []
    headings: set[str] = set()
    for line in readme_text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line.strip())
        if match:
            headings.add(_strip_accents_lower(match.group(1)))

    for normalized_key, display_name in REQUIRED_HEADINGS:
        if not any(normalized_key in heading for heading in headings):
            errors.append(
                f"README.md is missing required heading: '{display_name}'."
            )

    normalized_body = _strip_accents_lower(readme_text)
    if not any(signal in normalized_body for signal in DISCLAIMER_SIGNALS):
        errors.append(
            "README.md is missing a legal disclaimer (include an 'Aviso legal' section stating the draft is not legal advice)."
        )
    return errors


class RadarAPIError(RuntimeError):
    """Raised when the Radar Normativo MX API returns an HTTP or transport failure."""


class RadarClient:
    """Minimal stdlib HTTP client for the live Radar Normativo MX REST API."""

    def __init__(
        self,
        api_base: str = DEFAULT_API_BASE,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.user_agent = user_agent
        self.timeout = timeout

    def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        url = f"{self.api_base}{path}"
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
        }
        data: bytes | None = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RadarAPIError(
                f"HTTP {exc.code} calling {method} {path}: {body[:400]}"
            ) from exc
        except urllib.error.URLError as exc:
            raise RadarAPIError(
                f"Network error calling {method} {path}: {exc.reason}"
            ) from exc

    def capabilities(self) -> dict[str, Any]:
        return self._request("GET", "/v1/capabilities")

    def resolve(self, law_id: str, unit_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/resolve",
            {"law_id": law_id, "unit_id": unit_id, "include_hashes": True},
        )

    def verify_text(self, urn: str, text: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/verify",
            {"urn": urn, "text": text},
        )

    def citations_to(
        self, law_id: str, unit_id: str, limit: int = 20
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/citations",
            {"law_id": law_id, "unit_id": unit_id, "limit": limit},
        )

    def citations_from(
        self, law_id: str, unit_id: str, limit: int = 20
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/citations-from",
            {"law_id": law_id, "unit_id": unit_id, "limit": limit},
        )

    def check_impact(
        self, title: str, operations: list[dict[str, Any]]
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/v1/impact",
            {"title": title, "operations": operations},
        )


@dataclass
class ChangeVerification:
    law_id: str
    unit_id: str
    tipo_cambio: str
    found: bool = False
    compiler_urn: str | None = None
    radar_url: str | None = None
    law_title: str | None = None
    live_edition_published_at: str | None = None
    baseline_edition_published_at: str | None = None
    edition_match: bool = False
    baseline_norm_sha256: str | None = None
    live_norm_sha256: str | None = None
    baseline_hash_match: bool = False
    exact_match: bool = False
    normalized_match: bool = False
    incoming_total: int = 0
    incoming_citations: list[dict[str, Any]] = field(default_factory=list)
    outgoing_total: int = 0
    outgoing_citations: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class ImpactVerification:
    receipt_id: str | None = None
    impact_summary_id: str | None = None
    verdict: str | None = None
    findings_count: int = 0
    findings: list[dict[str, Any]] = field(default_factory=list)
    unmitigated_findings: list[dict[str, Any]] = field(default_factory=list)
    mitigated_findings: list[dict[str, Any]] = field(default_factory=list)
    shifted_paragraphs: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


@dataclass
class InitiativeReport:
    directory: str
    initiative_id: str | None = None
    slug: str | None = None
    titulo: str | None = None
    categoria: str | None = None
    passed: bool = False
    errors: list[str] = field(default_factory=list)
    changes: list[ChangeVerification] = field(default_factory=list)
    impact: ImpactVerification | None = None


def verify_initiative_dir(
    initiative_dir: Path,
    client: RadarClient,
    schema: dict[str, Any],
) -> InitiativeReport:
    report = InitiativeReport(directory=initiative_dir.name)
    json_path = initiative_dir / "iniciativa.json"
    readme_path = initiative_dir / "README.md"

    if not initiative_dir.is_dir():
        report.errors.append(f"Directory does not exist: {initiative_dir}")
        return report

    if not json_path.is_file():
        report.errors.append(f"Missing required file: {json_path.name}")
    if not readme_path.is_file():
        report.errors.append(f"Missing required file: {readme_path.name}")
    if report.errors:
        return report

    readme_text = readme_path.read_text(encoding="utf-8")
    report.errors.extend(validate_readme_sections(readme_text))

    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        report.errors.append(f"Invalid JSON in iniciativa.json: {exc}")
        return report

    schema_errors = validate_schema(data, schema)
    if schema_errors:
        report.errors.extend(schema_errors)
        return report

    report.initiative_id = data["id"]
    report.slug = data["slug"]
    report.titulo = data["titulo"]
    report.categoria = data["categoria"]

    expected_dir_name = f"{data['id']}-{data['slug']}"
    if initiative_dir.name != expected_dir_name:
        report.errors.append(
            f"Directory name '{initiative_dir.name}' must match '<id>-<slug>' ('{expected_dir_name}')."
        )

    for idx, cambio in enumerate(data["cambios"], start=1):
        change_res = ChangeVerification(
            law_id=cambio["law_id"],
            unit_id=cambio["unit_id"],
            tipo_cambio=cambio["tipo_cambio"],
            baseline_edition_published_at=cambio["baseline_edition_published_at"],
            baseline_norm_sha256=cambio["baseline_norm_sha256"],
        )

        # Semantic checks on proposed text.
        if cambio["tipo_cambio"] in ("reforma", "adicion") and not cambio["texto_propuesto"].strip():
            change_res.errors.append(
                f"Cambio #{idx}: texto_propuesto cannot be empty for tipo_cambio='{cambio['tipo_cambio']}'."
            )
        if _normalize_whitespace(cambio["texto_propuesto"]) == _normalize_whitespace(
            cambio["texto_vigente_citado"]
        ):
            change_res.errors.append(
                f"Cambio #{idx}: texto_propuesto is identical to texto_vigente_citado."
            )

        resolved = client.resolve(cambio["law_id"], cambio["unit_id"])
        if not resolved.get("found"):
            err_code = resolved.get("error_code", "not_found")
            hint = resolved.get("hint", "")
            change_res.errors.append(
                f"Cambio #{idx}: unit ({cambio['law_id']} {cambio['unit_id']}) not found in Radar Normativo MX ({err_code}). {hint}".strip()
            )
            report.changes.append(change_res)
            report.errors.extend(change_res.errors)
            continue

        change_res.found = True
        change_res.compiler_urn = resolved["compiler_urn"]
        change_res.radar_url = resolved.get("radar_url")
        change_res.live_norm_sha256 = resolved.get("norm_sha256")
        sources = resolved.get("sources") or []
        if sources:
            change_res.law_title = sources[0].get("title")
            change_res.live_edition_published_at = sources[0].get("edition_published_at")

        if change_res.live_edition_published_at:
            change_res.edition_match = (
                change_res.baseline_edition_published_at
                == change_res.live_edition_published_at
            )
            if not change_res.edition_match:
                change_res.errors.append(
                    f"Cambio #{idx}: baseline_edition_published_at ({change_res.baseline_edition_published_at}) "
                    f"does not match live registry edition ({change_res.live_edition_published_at})."
                )
        else:
            change_res.edition_match = True

        change_res.baseline_hash_match = (
            change_res.baseline_norm_sha256 == change_res.live_norm_sha256
        )
        if not change_res.baseline_hash_match:
            change_res.errors.append(
                f"Cambio #{idx}: baseline_norm_sha256 ({change_res.baseline_norm_sha256}) "
                f"does not match live norm_sha256 ({change_res.live_norm_sha256})."
            )

        verified = client.verify_text(
            resolved["compiler_urn"], cambio["texto_vigente_citado"]
        )
        change_res.exact_match = bool(verified.get("exact_match"))
        change_res.normalized_match = bool(verified.get("normalized_match"))
        if not change_res.normalized_match:
            change_res.errors.append(
                f"Cambio #{idx}: texto_vigente_citado failed cryptographic verification against "
                f"{cambio['law_id']} {cambio['unit_id']} "
                f"(supplied={verified.get('supplied_norm_sha256')}, official={verified.get('official_norm_sha256')})."
            )

        c_in = client.citations_to(cambio["law_id"], cambio["unit_id"], limit=20)
        change_res.incoming_total = int(c_in.get("total_active_citations", 0))
        change_res.incoming_citations = list(c_in.get("citations", []))

        c_out = client.citations_from(cambio["law_id"], cambio["unit_id"], limit=20)
        change_res.outgoing_total = int(c_out.get("total_outgoing_citations", 0))
        change_res.outgoing_citations = list(c_out.get("citations", []))

        report.changes.append(change_res)
        report.errors.extend(change_res.errors)

    ops = data.get("operaciones_impacto") or []
    if ops:
        mitigations = data.get("mitigaciones_aceptadas") or []
        mitigation_keys = {
            (
                item["source_compiler_urn"],
                item["target_compiler_urn"],
                item["kind"],
            )
            for item in mitigations
        }
        impact_raw = client.check_impact(data["titulo"], ops)
        impact_res = ImpactVerification(
            receipt_id=impact_raw.get("receipt_id"),
            impact_summary_id=impact_raw.get("impact_summary_id"),
            verdict=impact_raw.get("verdict"),
            findings_count=int(impact_raw.get("findings_count", 0)),
            findings=list(impact_raw.get("findings", [])),
            shifted_paragraphs=list(impact_raw.get("shifted_paragraphs", [])),
        )
        for finding in impact_res.findings:
            key = (
                finding.get("source_compiler_urn", ""),
                finding.get("target_compiler_urn", ""),
                finding.get("kind", ""),
            )
            if key in mitigation_keys:
                impact_res.mitigated_findings.append(finding)
            else:
                impact_res.unmitigated_findings.append(finding)

        if impact_res.verdict != "clean":
            if impact_res.unmitigated_findings:
                impact_res.errors.append(
                    f"Impact check verdict='{impact_res.verdict}' ({impact_res.receipt_id}): "
                    f"{len(impact_res.unmitigated_findings)} unmitigated downstream finding(s)."
                )
            elif not impact_res.findings:
                impact_res.errors.append(
                    f"Impact check verdict='{impact_res.verdict}' ({impact_res.receipt_id}) is not clean."
                )

        report.impact = impact_res
        report.errors.extend(impact_res.errors)

    report.passed = len(report.errors) == 0
    return report


def _format_unit_link(law_id: str | None, unit_id: str | None, url: str | None) -> str:
    label = f"{law_id or '?'} {unit_id}" if unit_id else (law_id or "?")
    if url:
        return f"[{label}]({url})"
    return f"`{label}`"


def render_markdown_report(
    capabilities: dict[str, Any],
    reports: list[InitiativeReport],
) -> str:
    all_passed = bool(reports) and all(rep.passed for rep in reports)
    badge = "PASS" if all_passed else "FAIL"
    status_icon = "✅" if all_passed else "❌"

    release = capabilities.get("release", "unknown")
    release_date = capabilities.get("release_date", "unknown")
    snapshot_sha = capabilities.get("snapshot_sha256", "")
    counts = capabilities.get("counts", {})
    notice = capabilities.get(
        "notice",
        "Verificación estructural sobre copias fechadas. No es asesoría legal, no determina cumplimiento ni certifica vigencia.",
    )

    lines: list[str] = [
        STICKY_COMMENT_MARKER,
        f"## {status_icon} Radar Normativo MX: Verificación de Iniciativas ({badge})",
        "",
        "| Registro vivo | Fecha de corte | Cobertura | Snapshot SHA-256 |",
        "| --- | --- | --- | --- |",
        f"| `{release}` | `{release_date}` | {counts.get('laws', '?')} leyes / {counts.get('units', '?')} unidades | `{snapshot_sha[:16]}...` |",
        "",
    ]

    for rep in reports:
        rep_icon = "✅" if rep.passed else "❌"
        rep_badge = "PASS" if rep.passed else "FAIL"
        heading_title = (
            f"Iniciativa `{rep.initiative_id}` ({rep.slug})"
            if rep.initiative_id and rep.slug
            else f"Directorio `{rep.directory}`"
        )
        lines.append(f"### {rep_icon} {heading_title} [{rep_badge}]")
        if rep.titulo:
            lines.append(f"**Título:** {rep.titulo}")
        lines.append("")

        if rep.changes:
            lines.extend(
                [
                    "#### Artículos verificados",
                    "",
                    "| Artículo | Cambio | Edición | Huella SHA-256 | Texto vigente (`/v1/verify`) | Citas entrantes | Citas salientes |",
                    "| --- | --- | --- | --- | --- | ---: | ---: |",
                ]
            )
            for ch in rep.changes:
                link = _format_unit_link(ch.law_id, ch.unit_id, ch.radar_url)
                edition_str = (
                    f"`{ch.live_edition_published_at}` ✅"
                    if ch.found and ch.edition_match
                    else f"`{ch.baseline_edition_published_at}` ❌"
                )
                hash_str = (
                    f"`{(ch.live_norm_sha256 or '')[:12]}...` ✅"
                    if ch.found and ch.baseline_hash_match
                    else "❌ Mismatch"
                )
                if not ch.found:
                    verify_str = "❌ No encontrado"
                elif ch.exact_match:
                    verify_str = "✅ Coincidencia exacta"
                elif ch.normalized_match:
                    verify_str = "✅ Coincidencia normalizada"
                else:
                    verify_str = "❌ Texto alterado"

                lines.append(
                    f"| {link} | `{ch.tipo_cambio}` | {edition_str} | {hash_str} | {verify_str} | {ch.incoming_total} | {ch.outgoing_total} |"
                )
            lines.append("")

            lines.append("#### Radio de dependencias (citas activas)")
            lines.append("")
            for ch in rep.changes:
                if not ch.found:
                    continue
                unit_link = _format_unit_link(ch.law_id, ch.unit_id, ch.radar_url)
                lines.append(f"- **{unit_link}** ({ch.law_title or ch.law_id}):")
                if ch.incoming_citations:
                    shown_in = []
                    seen_in: set[tuple[str | None, str | None]] = set()
                    for cit in ch.incoming_citations:
                        pair = (cit.get("source_law_id"), cit.get("source_unit_id"))
                        if pair in seen_in:
                            continue
                        seen_in.add(pair)
                        shown_in.append(
                            _format_unit_link(
                                cit.get("source_law_id"),
                                cit.get("source_unit_id"),
                                cit.get("radar_url"),
                            )
                        )
                    lines.append(
                        f"  - **Entrantes ({ch.incoming_total}):** {', '.join(shown_in)}"
                    )
                else:
                    lines.append("  - **Entrantes (0):** Ninguna cita activa registrada.")

                if ch.outgoing_citations:
                    shown_out = []
                    seen_out: set[tuple[str | None, str | None]] = set()
                    for cit in ch.outgoing_citations:
                        pair = (cit.get("target_law_id"), cit.get("target_unit_id"))
                        if pair in seen_out:
                            continue
                        seen_out.add(pair)
                        shown_out.append(
                            _format_unit_link(
                                cit.get("target_law_id"),
                                cit.get("target_unit_id"),
                                cit.get("target_radar_url") or cit.get("radar_url"),
                            )
                        )
                    lines.append(
                        f"  - **Salientes ({ch.outgoing_total}):** {', '.join(shown_out)}"
                    )
                else:
                    lines.append("  - **Salientes (0):** Ninguna remisión saliente registrada.")
            lines.append("")

        if rep.impact is not None:
            imp = rep.impact
            imp_icon = "✅" if not imp.errors else "❌"
            lines.extend(
                [
                    f"#### {imp_icon} Análisis de impacto estructural (`/v1/impact`)",
                    "",
                    f"- **Receipt ID:** `{imp.receipt_id}`",
                    f"- **Veredicto:** `{imp.verdict}` ({imp.findings_count} hallazgo(s); "
                    f"{len(imp.mitigated_findings)} mitigado(s), {len(imp.unmitigated_findings)} sin mitigar)",
                    "",
                ]
            )
            if imp.findings:
                lines.extend(
                    [
                        "| Severidad | Tipo | Origen afectado | Destino | Estado |",
                        "| --- | --- | --- | --- | --- |",
                    ]
                )
                unmitigated_set = {
                    (
                        f.get("source_compiler_urn"),
                        f.get("target_compiler_urn"),
                        f.get("kind"),
                    )
                    for f in imp.unmitigated_findings
                }
                for finding in imp.findings:
                    key = (
                        finding.get("source_compiler_urn"),
                        finding.get("target_compiler_urn"),
                        finding.get("kind"),
                    )
                    state = "⚠️ Sin mitigar" if key in unmitigated_set else "✅ Mitigado"
                    src_label = finding.get("summary") or finding.get("source_compiler_urn", "?")
                    src_link = (
                        f"[{src_label}]({finding['radar_url']})"
                        if finding.get("radar_url")
                        else src_label
                    )
                    tgt_urn = finding.get("target_compiler_urn", "?")
                    tgt_link = (
                        f"[{tgt_urn.split('!')[-1]}]({finding['target_radar_url']})"
                        if finding.get("target_radar_url")
                        else tgt_urn
                    )
                    lines.append(
                        f"| `{finding.get('severity', '?')}` | `{finding.get('kind', '?')}` | {src_link} | {tgt_link} | {state} |"
                    )
                lines.append("")

        if rep.errors:
            lines.append("#### Errores detectados (fallo cerrado)")
            lines.append("")
            for err in rep.errors:
                lines.append(f"- ❌ {err}")
            lines.append("")

    lines.extend(
        [
            "---",
            "### Participación comunitaria",
            "Reacciona en este Pull Request con 👍 (a favor) o 👎 (en contra) y deja tus argumentos técnicos o jurídicos en los comentarios o en GitHub Discussions.",
            "",
            f"> **Aviso legal:** {notice} Esta verificación automatizada respalda la redacción técnica ciudadana, pero no constituye asesoría legal ni sustituye la recolección de firmas y verificación ante el INE conforme al [Art. 71, fr. IV CPEUM](https://radar-normativo.com.mx/?view=leyes&law=cpeum&article=article%3A71).",
            "",
        ]
    )
    return "\n".join(lines)


def discover_initiative_dirs(base_dir: Path = DEFAULT_INICIATIVAS_DIR) -> list[Path]:
    if not base_dir.is_dir():
        return []
    return sorted(
        p for p in base_dir.iterdir() if p.is_dir() and not p.name.startswith(".")
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Mexican citizen legislative initiatives against Radar Normativo MX."
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="Initiative directories to verify (defaults to all directories under iniciativas/).",
    )
    parser.add_argument(
        "--api-base",
        default=DEFAULT_API_BASE,
        help=f"Radar Normativo MX API base URL (default: {DEFAULT_API_BASE}).",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=DEFAULT_SCHEMA_PATH,
        help=f"Path to iniciativa.schema.json (default: {DEFAULT_SCHEMA_PATH}).",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT_SECONDS,
        help=f"HTTP timeout in seconds (default: {DEFAULT_TIMEOUT_SECONDS}).",
    )
    parser.add_argument(
        "--markdown-out",
        type=Path,
        default=None,
        help="Optional path to write the Markdown verification report.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write the machine-readable JSON verification report.",
    )
    args = parser.parse_args(argv)

    targets = (
        [Path(p).resolve() for p in args.paths]
        if args.paths
        else discover_initiative_dirs()
    )
    if not targets:
        print("Error: no initiative directories found to verify.", file=sys.stderr)
        return 1

    schema = load_schema(args.schema)
    client = RadarClient(api_base=args.api_base, timeout=args.timeout)
    capabilities = client.capabilities()

    reports = [verify_initiative_dir(path, client, schema) for path in targets]
    markdown_report = render_markdown_report(capabilities, reports)

    if args.markdown_out is not None:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(markdown_report, encoding="utf-8")

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "release": capabilities.get("release"),
            "release_date": capabilities.get("release_date"),
            "snapshot_sha256": capabilities.get("snapshot_sha256"),
            "all_passed": all(rep.passed for rep in reports),
            "initiatives": [asdict(rep) for rep in reports],
        }
        args.json_out.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(markdown_report)
    return 0 if all(rep.passed for rep in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
