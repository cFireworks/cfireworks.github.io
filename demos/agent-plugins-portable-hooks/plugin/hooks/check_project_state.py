#!/usr/bin/env python3
"""Stop handler: inspect project files once when the agent would yield."""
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


def main() -> int:
    event = json.loads(sys.stdin.read())
    if event.get("continuation_active"):
        log_line("Stop continuation_active=true no-opinion")
        return 0

    project_root = Path(event.get("cwd") or ".")
    findings: list[str] = []
    src = project_root / "src"
    if src.is_dir():
        for path in sorted(src.rglob("*")):
            if path.is_file() and "UNUSED" in path.read_text(encoding="utf-8"):
                findings.append(f"{path.name} contains UNUSED")
    log_line("Stop continuation_active=false findings=" + str(len(findings)))
    if findings:
        sys.stdout.write(
            json.dumps(
                {
                    "decision": "continue",
                    "reason": "Project files still have lint findings: " + "; ".join(findings),
                },
                ensure_ascii=False,
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
