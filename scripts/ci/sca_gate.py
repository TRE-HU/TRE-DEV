#!/usr/bin/env python3
"""Dependency gate for CI (test plan S3-SEC-04): fail on High or Critical advisories.

Reads a `pip-audit --format json` report, looks up each advisory's severity in the OSV database
(GitHub Advisory severity), and exits 1 if any advisory is HIGH, CRITICAL or of unknown severity
(fail closed). Advisories the team has triaged can be listed in the allowlist file with a reason
and an expiry date; expired entries stop applying.

Usage: sca_gate.py <pip-audit-report.json> [allowlist.json]
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

OSV_URL = "https://api.osv.dev/v1/vulns/{id}"
BLOCKING = {"HIGH", "CRITICAL", "UNKNOWN"}
_cache: dict[str, str | None] = {}


def osv_severity(vuln_id: str) -> str | None:
    """GitHub Advisory severity (LOW / MODERATE / HIGH / CRITICAL) for an OSV id, or None."""
    if vuln_id in _cache:
        return _cache[vuln_id]
    severity = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(OSV_URL.format(id=vuln_id), timeout=20) as resp:
                record = json.load(resp)
            raw = (record.get("database_specific") or {}).get("severity")
            severity = str(raw).upper() if raw else None
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                break
            time.sleep(2 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(2 * (attempt + 1))
    _cache[vuln_id] = severity
    return severity


def advisory_severity(ids: list[str]) -> str:
    # GHSA records carry the GitHub severity; try them first, then any other id.
    for vuln_id in sorted(ids, key=lambda i: not i.startswith("GHSA-")):
        severity = osv_severity(vuln_id)
        if severity:
            return "MEDIUM" if severity == "MODERATE" else severity
    return "UNKNOWN"


def load_allowlist(path: str | None) -> dict[str, dict]:
    if not path or not os.path.exists(path):
        return {}
    today = dt.date.today()
    allowed: dict[str, dict] = {}
    for entry in json.load(open(path, encoding="utf-8")):
        expires = dt.date.fromisoformat(entry["expires"])
        if not entry.get("reason", "").strip():
            raise SystemExit(f"Allowlist entry {entry.get('id')} needs a reason")
        if expires >= today:
            allowed[entry["id"]] = entry
        else:
            print(f"::warning::Allowlist entry {entry['id']} expired on {expires}; it no longer applies")
    return allowed


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    report = json.load(open(sys.argv[1], encoding="utf-8"))
    allowed = load_allowlist(sys.argv[2] if len(sys.argv) > 2 else None)
    dependencies = report.get("dependencies", report) if isinstance(report, dict) else report

    rows: list[tuple[str, str, str, str, str]] = []
    blocking = 0
    for dep in dependencies:
        for vuln in dep.get("vulns", []):
            ids = [vuln["id"], *vuln.get("aliases", [])]
            severity = advisory_severity(ids)
            fixes = ", ".join(vuln.get("fix_versions", [])) or "none listed"
            allow = next((allowed[i] for i in ids if i in allowed), None)
            if allow:
                status = f"allowed until {allow['expires']}: {allow['reason']}"
            elif severity in BLOCKING:
                status = "BLOCKING"
                blocking += 1
            else:
                status = "reported"
            rows.append((f"{dep['name']}=={dep['version']}", vuln["id"], severity, fixes, status))

    lines = ["| Package | Advisory | Severity | Fixed in | Status |", "|---|---|---|---|---|"]
    lines += [f"| {p} | {i} | {s} | {f} | {st} |" for p, i, s, f, st in rows]
    summary = "\n".join(lines) if rows else "No known vulnerabilities in backend dependencies."
    print(summary)
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8") as fh:
            fh.write("## Backend dependency audit (S3-SEC-04)\n\n" + summary + "\n")

    if blocking:
        print(f"::error::{blocking} High, Critical or unknown-severity advisory(ies) in backend dependencies")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
