"""Analyzes a ScanResult and renders the matrix report."""
from dataclasses import dataclass

from .schema import ScanResult

_LEVEL_ORDER = {"CRITICAL": 0, "WARNING": 1, "INFO": 2, "OK": 3}
_ICONS = {"CRITICAL": "❌", "WARNING": "⚠️", "OK": "✅", "INFO": "ℹ️"}


@dataclass
class Finding:
    level: str  # CRITICAL, WARNING, OK, INFO
    message: str


def analyze(result: ScanResult, required_threshold: int = 2) -> list[Finding]:
    """required_threshold: minimum number of services a var must appear in
    before its absence elsewhere is flagged CRITICAL rather than left as an
    orphaned/one-off variable."""
    findings: list[Finding] = []
    ok_count = 0
    total_services = len(result.services)

    for var in result.variable_names():
        entries = result.entries[var]
        present_services = {e.service for e in entries}
        missing_services = [s for s in result.services if s not in present_services]
        types = {e.type_ for e in entries}

        if len(present_services) == 1 and total_services > 1:
            findings.append(Finding("INFO", f"`{var}` only defined in '{entries[0].service}' (orphaned)"))
            continue

        if missing_services and len(present_services) >= required_threshold:
            other = len(present_services)
            for svc in missing_services:
                findings.append(Finding(
                    "CRITICAL",
                    f"Service '{svc}' missing `{var}` (present in {other} other service{'s' if other != 1 else ''})",
                ))

        if len(types) > 1:
            detail = ", ".join(f"'{e.service}' has `{var}={e.value}` ({e.type_})" for e in entries)
            findings.append(Finding("WARNING", detail))
        elif not missing_services:
            ok_count += 1

    if ok_count:
        findings.append(Finding(
            "OK",
            f"{ok_count} variable{'s' if ok_count != 1 else ''} consistent across all {total_services} services.",
        ))
    return findings


def render(findings: list[Finding]) -> str:
    lines = []
    for f in sorted(findings, key=lambda f: _LEVEL_ORDER[f.level]):
        label = f.level if f.level != "OK" else "OK "
        lines.append(f"{_ICONS[f.level]} {label}: {f.message}")
    return "\n".join(lines)
