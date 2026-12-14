#!/usr/bin/env python3
"""Local fixture: in auto mode, editing a hook's script is not an ordinary project edit (2.1.346).

Sources (read 2026-12-14, Asia/Shanghai):
  Changelog 2.1.346 (Changed):
    Changed auto mode to check Claude's edits to scripts that your PreToolUse and
    PermissionRequest hooks run
  Permission modes, "How the classifier evaluates actions", step 2:
    Read-only actions and file edits in your working directory are auto-approved,
    except writes to protected paths.
  Permission modes, "Protected paths": .claude is a protected directory (few exceptions);
    in auto mode protected-path writes are routed to the classifier.

Pure local model of those sentences. No network, no Claude Code run.
What a 2.1.346 "check" does (classifier review, prompt, or block) is not stated -> 'unverified'.
"""
from __future__ import annotations

FAILS: list[str] = []


def edit_route(s: dict) -> str:
    """How an Edit/Write to one file is handled in auto mode."""
    if s["mode"] != "auto":
        return "not-modeled(other mode)"
    if s.get("protected_path"):
        base = "classifier(protected path)"
    else:
        base = "auto-approved(working-directory edit)"
    hook_script = s.get("run_by_hook") in ("PreToolUse", "PermissionRequest")
    if hook_script and s["version"] >= (2, 1, 346):
        return base + " + auto-mode-check(2.1.346; outcome unverified)"
    if s.get("run_by_hook"):
        # Other hook events are not named by the changelog line.
        return base + (" + unverified(other hook event)" if not hook_script else " + before-2.1.346")
    return base


CASES = [
    # ordinary source file in the project
    ({"mode": "auto", "version": (2, 1, 346)}, "auto-approved(working-directory edit)"),
    # hook script under .claude/hooks: already a protected path
    ({"mode": "auto", "version": (2, 1, 345), "protected_path": True, "run_by_hook": "PreToolUse"},
     "classifier(protected path) + before-2.1.346"),
    ({"mode": "auto", "version": (2, 1, 346), "protected_path": True, "run_by_hook": "PreToolUse"},
     "classifier(protected path) + auto-mode-check(2.1.346; outcome unverified)"),
    # hook script kept elsewhere in the project, e.g. scripts/guard.sh: the gap
    ({"mode": "auto", "version": (2, 1, 345), "run_by_hook": "PermissionRequest"},
     "auto-approved(working-directory edit) + before-2.1.346"),
    ({"mode": "auto", "version": (2, 1, 346), "run_by_hook": "PermissionRequest"},
     "auto-approved(working-directory edit) + auto-mode-check(2.1.346; outcome unverified)"),
    # script run by a PostToolUse hook: changelog names only PreToolUse and PermissionRequest
    ({"mode": "auto", "version": (2, 1, 346), "run_by_hook": "PostToolUse"},
     "auto-approved(working-directory edit) + unverified(other hook event)"),
    ({"mode": "default", "version": (2, 1, 346), "run_by_hook": "PreToolUse"}, "not-modeled(other mode)"),
]


def main() -> int:
    for s, want in CASES:
        got = edit_route(s)
        ok = got == want
        if not ok:
            FAILS.append(f"{s}: want {want}, got {got}")
        label = {k: v for k, v in s.items()}
        label["version"] = ".".join(map(str, s["version"]))
        print(f"{'ok ' if ok else 'BAD'} {label} -> {got}")
    print("result=" + ("pass" if not FAILS else "fail"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
