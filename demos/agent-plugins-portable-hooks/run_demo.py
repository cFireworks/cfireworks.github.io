#!/usr/bin/env python3
"""Local simulation of Agent Plugins 1.1 portable-hook loading and profile gaps.

This script does not start any agent client. It:
  1. Simulates §11.2 / §11.3: a client that does not support hooks MUST ignore
     that component type; skills and MCP still load; lack of support is not
     itself an error.
  2. Feeds four PostToolUse fixtures to two handlers:
       - file.modify-only: misses shell, mcp, and absent profiles
       - fallback: records those three cases
  3. Asserts {} is not treated as no opinion by the local output checker.

Usage:
  python3 run_demo.py
Last line is result=pass or result=fail.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PLUGIN_SRC = ROOT / "plugin"
FIXTURES = ROOT / "fixtures"
PROJECT_SRC = FIXTURES / "project"

POST_CASES = (
    ("file.modify", FIXTURES / "post-file-modify.json"),
    ("shell", FIXTURES / "post-shell.json"),
    ("mcp", FIXTURES / "post-mcp.json"),
    ("absent", FIXTURES / "post-no-profile.json"),
)


def discover(plugin_root: Path) -> dict[str, bool]:
    skills = plugin_root / "skills"
    skill_ok = skills.is_dir() and any(
        (child / "SKILL.md").is_file() for child in skills.iterdir() if child.is_dir()
    )
    return {
        "skills": skill_ok,
        "mcp": (plugin_root / "mcp.json").is_file(),
        "hooks": (plugin_root / "hooks.json").is_file(),
    }


def load_plugin(plugin_root: Path, supported: set[str]) -> dict:
    """Simulate incremental adoption. Unsupported types are ignored, not errors."""
    found = discover(plugin_root)
    loaded = []
    ignored = []
    for component in ("skills", "mcp", "hooks"):
        if not found[component]:
            continue
        if component in supported:
            loaded.append(component)
        else:
            ignored.append(component)
    return {
        "loaded": loaded,
        "ignored": ignored,
        "error": False,
        "hooks_running": "hooks" in loaded,
    }


def materialize_event(path: Path, project_root: Path) -> dict:
    raw = path.read_text(encoding="utf-8").replace("PROJECT_ROOT", str(project_root))
    return json.loads(raw)


def is_no_opinion(stdout: str) -> bool:
    return stdout.strip() == ""


def classify_output(stdout: str, exit_code: int) -> str:
    if exit_code != 0:
        return "failure"
    if is_no_opinion(stdout):
        return "no-opinion"
    try:
        obj = json.loads(stdout)
    except json.JSONDecodeError:
        return "invalid"
    if obj == {}:
        return "empty-object"
    if isinstance(obj, dict) and obj.get("additional_context"):
        return "context"
    if isinstance(obj, dict) and obj.get("decision") == "continue":
        return "continue"
    return "invalid"


def run_handler(script: Path, event: dict, plugin_root: Path, plugin_data: Path) -> dict:
    env = os.environ.copy()
    env["PLUGIN_ROOT"] = str(plugin_root)
    env["PLUGIN_DATA"] = str(plugin_data)
    proc = subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(event),
        text=True,
        capture_output=True,
        cwd=str(plugin_root),
        env=env,
        check=False,
    )
    return {
        "exit": proc.returncode,
        "stdout": proc.stdout,
        "kind": classify_output(proc.stdout, proc.returncode),
        "stderr": proc.stderr,
    }


def check(cond: bool, label: str, failures: list[str]) -> None:
    status = "ok" if cond else "FAIL"
    print(f"{status} {label}")
    if not cond:
        failures.append(label)


def main() -> int:
    failures: list[str] = []
    print(f"python {sys.version.split()[0]}")
    print("mode=local-simulation no-agent-client")

    with tempfile.TemporaryDirectory(prefix="agent-plugins-portable-hooks-") as tmp:
        tmp_path = Path(tmp)
        plugin_root = tmp_path / "plugin"
        project_root = tmp_path / "project"
        shutil.copytree(PLUGIN_SRC, plugin_root)
        shutil.copytree(PROJECT_SRC, project_root)

        hooks_client = load_plugin(plugin_root, {"skills", "mcp", "hooks"})
        skills_mcp_client = load_plugin(plugin_root, {"skills", "mcp"})
        print(
            "load hooks-client "
            f"loaded={','.join(hooks_client['loaded'])} "
            f"ignored={','.join(hooks_client['ignored']) or '-'} "
            f"error={hooks_client['error']}"
        )
        print(
            "load skills-mcp-client "
            f"loaded={','.join(skills_mcp_client['loaded'])} "
            f"ignored={','.join(skills_mcp_client['ignored']) or '-'} "
            f"error={skills_mcp_client['error']}"
        )
        check(hooks_client["hooks_running"] is True, "hooks client loads hooks", failures)
        check(
            skills_mcp_client["loaded"] == ["skills", "mcp"],
            "skills+mcp client still loads skills and mcp",
            failures,
        )
        check(
            skills_mcp_client["ignored"] == ["hooks"],
            "skills+mcp client ignores hooks",
            failures,
        )
        check(
            skills_mcp_client["error"] is False,
            "lack of hook support is not itself an error",
            failures,
        )
        check(
            skills_mcp_client["hooks_running"] is False,
            "ignored hooks are not running",
            failures,
        )

        only_script = plugin_root / "hooks" / "check_file_modify_only.py"
        fallback_script = plugin_root / "hooks" / "check_edited_files.py"
        stop_script = plugin_root / "hooks" / "check_project_state.py"

        only_results = {}
        fallback_results = {}
        for label, fixture in POST_CASES:
            event = materialize_event(fixture, project_root)
            only_data = tmp_path / f"data-only-{label}"
            fallback_data = tmp_path / f"data-fallback-{label}"
            only_results[label] = run_handler(only_script, event, plugin_root, only_data)
            fallback_results[label] = run_handler(
                fallback_script, event, plugin_root, fallback_data
            )
            print(
                f"only {label} kind={only_results[label]['kind']} "
                f"exit={only_results[label]['exit']}"
            )
            print(
                f"fallback {label} kind={fallback_results[label]['kind']} "
                f"exit={fallback_results[label]['exit']}"
            )

        check(
            only_results["file.modify"]["kind"] == "context",
            "file.modify-only checks file.modify",
            failures,
        )
        for label in ("shell", "mcp", "absent"):
            check(
                only_results[label]["kind"] == "no-opinion",
                f"file.modify-only misses {label}",
                failures,
            )
            check(
                fallback_results[label]["kind"] == "context",
                f"fallback records {label}",
                failures,
            )
        check(
            fallback_results["file.modify"]["kind"] == "context",
            "fallback still checks file.modify",
            failures,
        )

        stop_event = materialize_event(FIXTURES / "stop.json", project_root)
        stop_data = tmp_path / "data-stop"
        stop_result = run_handler(stop_script, stop_event, plugin_root, stop_data)
        print(f"stop kind={stop_result['kind']} exit={stop_result['exit']}")
        check(stop_result["kind"] == "continue", "Stop fallback inspects project files", failures)

        check(classify_output("{}", 0) == "empty-object", "{} is not no opinion", failures)
        check(classify_output("", 0) == "no-opinion", "empty stdout is no opinion", failures)
        check(classify_output("  \n", 0) == "no-opinion", "whitespace stdout is no opinion", failures)
        check(classify_output("", 1) == "failure", "nonzero exit is failure", failures)

        log_path = tmp_path / "data-fallback-shell" / "hook.log"
        check(log_path.is_file(), "fallback handler wrote PLUGIN_DATA log", failures)

    print("result=pass" if not failures else "result=fail")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
