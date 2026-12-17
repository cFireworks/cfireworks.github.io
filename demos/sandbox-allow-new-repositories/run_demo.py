#!/usr/bin/env python3
"""Local fixture: inside the sandbox, "can write in the project" is not "can create a new git repository".

Source: Claude Code settings reference, sandbox.allowNewRepositories (requires v2.1.346):
  "Let sandboxed commands on macOS clone or create a Git repository in a new folder up to two
   levels inside your working directory, such as `lib` or `vendor/lib`. A path that starts with
   a dot, such as `.build/lib`, stays blocked. Turning this key on weakens the sandbox."
  Default: false. Scope: User or managed.

Pure local simulation of those sentences. No network, no Claude Code, no git executed.
Anything the sentences do not state is reported as 'unverified'.
"""
from __future__ import annotations

FAILS: list[str] = []


def depth_of_new_folder(path: str) -> int:
    return len([p for p in path.strip("/").split("/") if p])


def decide(s: dict) -> str:
    if s.get("os") != "macos":
        return "unverified"  # changelog and reference name macOS only
    if not s.get("new_folder", True):
        return "unverified"  # sentences talk about a new folder
    path = s["path"]
    if path.strip("/").startswith("."):
        return "blocked"  # dot path stays blocked even when the key is on
    if not s.get("allow_new_repositories", False):
        return "blocked"  # default false
    if s.get("settings_scope") not in ("user", "managed", None):
        return "unverified"  # scope is User or managed; repository files not stated here
    if depth_of_new_folder(path) <= 2:
        return "allowed"
    return "unverified"  # "up to two levels": deeper paths not stated


CASES = [
    ({"os": "macos", "path": "lib"}, "blocked"),
    ({"os": "macos", "path": "lib", "allow_new_repositories": True, "settings_scope": "user"}, "allowed"),
    ({"os": "macos", "path": "vendor/lib", "allow_new_repositories": True, "settings_scope": "managed"}, "allowed"),
    ({"os": "macos", "path": ".build/lib", "allow_new_repositories": True, "settings_scope": "user"}, "blocked"),
    ({"os": "macos", "path": "a/b/c", "allow_new_repositories": True, "settings_scope": "user"}, "unverified"),
    ({"os": "linux", "path": "lib", "allow_new_repositories": True, "settings_scope": "user"}, "unverified"),
    ({"os": "macos", "path": "lib", "allow_new_repositories": True, "settings_scope": "project"}, "unverified"),
]


def main() -> int:
    for s, want in CASES:
        got = decide(s)
        ok = got == want
        if not ok:
            FAILS.append(f"{s}: want {want}, got {got}")
        print(f"{'ok ' if ok else 'BAD'} {s} -> {got}")
    print("result=" + ("pass" if not FAILS else "fail"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
