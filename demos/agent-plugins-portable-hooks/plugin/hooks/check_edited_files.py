#!/usr/bin/env python3
"""PostToolUse handler with a fallback for missing, shell, and mcp profiles.

Reads one JSON event from stdin. Exit 0 with empty stdout means no opinion.
Never prints {} as a no-opinion result.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def log_line(text: str) -> None:
    data = os.environ.get("PLUGIN_DATA")
    if not data:
        return
    path = Path(data)
    path.mkdir(parents=True, exist_ok=True)
    with (path / "hook.log").open("a", encoding="utf-8") as fh:
        fh.write(text + "\n")


def lint_paths(paths: list[str], project_root: Path) -> list[str]:
    findings: list[str] = []
    for raw in paths:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = project_root / candidate
        if not candidate.is_file():
            continue
        text = candidate.read_text(encoding="utf-8")
        if "UNUSED" in text:
            findings.append(f"{candidate.name} contains UNUSED")
    return findings


def paths_from_file_modify(profile: dict) -> list[str]:
    paths: list[str] = []
    for op in profile.get("input", {}).get("operations", []):
        kind = op.get("kind")
        if kind in ("edit", "write", "delete") and op.get("path"):
            paths.append(op["path"])
        elif kind == "move":
            if op.get("from"):
                paths.append(op["from"])
            if op.get("to"):
                paths.append(op["to"])
    return paths


def project_source_paths(project_root: Path) -> list[str]:
    src = project_root / "src"
    if not src.is_dir():
        return []
    return [str(p) for p in sorted(src.rglob("*")) if p.is_file()]


def main() -> int:
    event = json.loads(sys.stdin.read())
    profile = event.get("tool_profile")
    name = profile.get("name") if isinstance(profile, dict) else None
    project_root = Path(event.get("cwd") or ".")
    log_line(f"PostToolUse profile={name or 'absent'}")

    if name == "file.modify":
        findings = lint_paths(paths_from_file_modify(profile), project_root)
        if findings:
            sys.stdout.write(json.dumps({"additional_context": "; ".join(findings)}, ensure_ascii=False))
        return 0

    # Fallback: absent profile, shell, mcp, or any other name.
    # These calls can still change files. Scan project sources instead of
    # treating "not file.modify" as "nothing to check".
    findings = lint_paths(project_source_paths(project_root), project_root)
    reason = name or "absent"
    note = f"tool_profile is {reason}; scanned project sources as fallback"
    if findings:
        note = note + "; " + "; ".join(findings)
    sys.stdout.write(json.dumps({"additional_context": note}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
