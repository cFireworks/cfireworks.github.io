#!/usr/bin/env python3
"""本地模拟：sandbox.filesystem.ask 只拦沙箱命令，不等于每次访问都会先问你。

依据（2026-12-22 上午核对，未在本机运行 Claude Code）：
  changelog 2.1.354:
    Added sandbox.filesystem.ask: paths that sandboxed commands can't open until you allow them on a prompt
  Settings reference, sandbox.filesystem.ask:
    List paths that you want to approve before sandboxed commands use them.
    If a blocked command's error names the path, you see a permission prompt
    after Claude finishes responding. Requires Claude Code v2.1.354 or later.
    Not blocked: Claude's file tools, commands outside the sandbox, and reads
    that an applied allowRead entry at or inside the path allows.
    Readable on Linux and WSL2: the session's starting folder or an added
    working directory, if it's at or inside the path.
    Still blocked after you approve: denyRead, denyWrite, Read and Edit deny rules.
    Blocked with no permission prompt: claude -p runs, and entries from the
    Enterprise Admin Console or parent settings.
    Approval in user / managed / --settings: reads, plus writes as with allowWrite.
    Approval in project or local settings: the access that commands would have
    without the entry.
  sandbox.filesystem.disabled: denyRead, denyWrite, and ask entries are not enforced.
  allowRead: an ask entry in user settings that blocks reads excludes some
    repository allowRead entries, such as those at or inside the blocked path.

纯本地。不运行 Claude Code，不启动沙箱。文档没写的情况输出 unverified。
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
FAILS: list[str] = []

UNVERIFIED = "unverified"


def load_fixture(name: str) -> dict:
    with (FIXTURES / name).open(encoding="utf-8") as f:
        return json.load(f)


def ask_entries(settings: dict) -> list:
    fs = ((settings.get("sandbox") or {}).get("filesystem") or {})
    entries = fs.get("ask") or []
    return entries if isinstance(entries, list) else []


def entry_path(entry) -> str | None:
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return entry.get("path")
    return None


def entry_access(entry) -> str:
    if isinstance(entry, dict) and entry.get("access") == "write":
        return "write"
    return "readwrite"


def path_covered(ask_path: str, target: str) -> bool:
    ask_path = ask_path.rstrip("/")
    target = target.rstrip("/")
    return target == ask_path or target.startswith(ask_path + "/")


def matching_ask(settings: dict, target: str, op: str):
    for entry in ask_entries(settings):
        path = entry_path(entry)
        if not path or not path_covered(path, target):
            continue
        access = entry_access(entry)
        if access == "write" and op == "read":
            continue
        return entry
    return None


def decide(s: dict) -> dict:
    """按文档条目判定一次访问。

    输入字段：
      settings, path, op (read|write),
      access_via: sandboxed_command | file_tool | unsandboxed_command
      platform: linux | wsl2 | macos
      entry_source: user | managed | cli_settings | project | local | admin_console | parent
      run_mode: interactive | print
      error_names_path: bool
      allow_read_applied: bool
      starting_or_added_dir: bool
      deny_blocks: bool
      filesystem_disabled: bool
      approved: bool
      would_have_access_without_entry: bool
    """
    settings = s["settings"]
    op = s["op"]
    path = s["path"]
    via = s["access_via"]
    source = s.get("entry_source", "user")
    run_mode = s.get("run_mode", "interactive")
    platform = s.get("platform", "linux")

    if s.get("filesystem_disabled"):
        return {
            "blocked_by_ask": False,
            "prompt": False,
            "after_approve": "n/a",
            "note": "filesystem.disabled: ask not enforced",
        }

    matched = matching_ask(settings, path, op)
    if matched is None:
        return {
            "blocked_by_ask": False,
            "prompt": False,
            "after_approve": "n/a",
            "note": "no matching ask entry",
        }

    if via in ("file_tool", "unsandboxed_command"):
        return {
            "blocked_by_ask": False,
            "prompt": False,
            "after_approve": "n/a",
            "note": "not blocked: file tools or commands outside the sandbox",
        }

    if via != "sandboxed_command":
        return {
            "blocked_by_ask": UNVERIFIED,
            "prompt": UNVERIFIED,
            "after_approve": UNVERIFIED,
            "note": "access_via not stated",
        }

    if op == "read" and s.get("allow_read_applied"):
        return {
            "blocked_by_ask": False,
            "prompt": False,
            "after_approve": "n/a",
            "note": "applied allowRead at or inside the path",
        }

    if op == "read" and s.get("starting_or_added_dir"):
        if platform in ("linux", "wsl2"):
            return {
                "blocked_by_ask": False,
                "prompt": False,
                "after_approve": "n/a",
                "note": "Linux/WSL2 starting folder or added working directory stays readable",
            }
        return {
            "blocked_by_ask": UNVERIFIED,
            "prompt": UNVERIFIED,
            "after_approve": UNVERIFIED,
            "note": "docs name Linux and WSL2 only",
        }

    blocked = True
    no_prompt_mode = run_mode == "print" or source in ("admin_console", "parent")
    if no_prompt_mode:
        prompt = False
    elif not s.get("error_names_path", True):
        prompt = False
    else:
        prompt = True

    if s.get("deny_blocks"):
        after = "blocked"
    elif source in ("admin_console", "parent"):
        after = "blocked"
    elif source in ("user", "managed", "cli_settings"):
        after = "allowed"
    elif source in ("project", "local"):
        after = "allowed" if s.get("would_have_access_without_entry", False) else "blocked"
    else:
        after = UNVERIFIED

    if s.get("approved") and after == "allowed" and not s.get("deny_blocks"):
        blocked_now = False
    else:
        blocked_now = blocked

    return {
        "blocked_by_ask": blocked_now if s.get("approved") else blocked,
        "prompt": prompt,
        "after_approve": after,
        "note": "sandboxed command hit ask",
    }


def user_ask_excludes_repo_allow_read(user_settings: dict, repo_allow_read: list[str], path: str) -> bool:
    """用户设置里的 ask 拦住读取时，排除仓库里位于该路径或之内的 allowRead。"""
    matched = matching_ask(user_settings, path, "read")
    if matched is None:
        return False
    ask_path = entry_path(matched)
    if not ask_path:
        return False
    return any(path_covered(ask_path, entry) or path_covered(entry, ask_path) for entry in repo_allow_read)


def check(name: str, got, want) -> None:
    ok = got == want
    if not ok:
        FAILS.append(f"{name}: want {want}, got {got}")
    print(f"{'ok ' if ok else 'BAD'} {name} -> {got}")


def main() -> int:
    user = load_fixture("user-settings.json")
    project = load_fixture("project-settings.json")
    parent = load_fixture("parent-settings.json")
    deny = load_fixture("deny-overlay.json")
    perm_ask = load_fixture("permissions-ask.json")

    check("user fixture has ~/Notes", entry_path(ask_entries(user)[0]), "~/Notes")
    check("user fixture Reports is write-only", entry_access(ask_entries(user)[1]), "write")
    check("project fixture ignores reason in this simulation's matcher",
          matching_ask(project, "~/Notes/a.md", "read") is not None, True)
    check("parent fixture lists ~/Notes", entry_path(ask_entries(parent)[0]), "~/Notes")
    check("deny overlay still has denyRead",
          "~/Notes" in (((deny.get("sandbox") or {}).get("filesystem") or {}).get("denyRead") or []),
          True)
    check("permissions.ask fixture is a different list",
          perm_ask.get("permissions", {}).get("ask"),
          ["Read(~/Notes/**)", "Edit(~/Notes/**)"])

    cases = [
        (
            "sandboxed read ~/Notes interactive, error names path",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "allowed"},
        ),
        (
            "sandboxed write ~/Notes interactive",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "write",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "allowed"},
        ),
        (
            "sandboxed read ~/Reports with access write",
            {
                "settings": user, "path": "~/Reports/q4.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "sandboxed write ~/Reports with access write",
            {
                "settings": user, "path": "~/Reports/q4.md", "op": "write",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "allowed"},
        ),
        (
            "Claude Read tool on ~/Notes",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "file_tool", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "Claude Edit tool on ~/Notes",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "write",
                "access_via": "file_tool", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "unsandboxed command reads ~/Notes",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "unsandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "allowRead already opens the read",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "allow_read_applied": True, "error_names_path": True,
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "Linux starting folder inside ask path stays readable",
            {
                "settings": user, "path": "~/Notes", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "starting_or_added_dir": True, "error_names_path": True,
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "WSL2 added working directory inside ask path stays readable",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "wsl2",
                "entry_source": "user", "run_mode": "interactive",
                "starting_or_added_dir": True, "error_names_path": True,
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "macOS starting folder inside ask path",
            {
                "settings": user, "path": "~/Notes", "op": "read",
                "access_via": "sandboxed_command", "platform": "macos",
                "entry_source": "user", "run_mode": "interactive",
                "starting_or_added_dir": True, "error_names_path": True,
            },
            {"blocked_by_ask": UNVERIFIED, "prompt": UNVERIFIED, "after_approve": UNVERIFIED},
        ),
        (
            "claude -p sandboxed read is blocked with no prompt",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "print",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": False, "after_approve": "allowed"},
        ),
        (
            "Admin Console entry blocked with no prompt",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "admin_console", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": False, "after_approve": "blocked"},
        ),
        (
            "parent settings entry blocked with no prompt",
            {
                "settings": parent, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "parent", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": False, "after_approve": "blocked"},
        ),
        (
            "error does not name the path: blocked, no prompt",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": False,
            },
            {"blocked_by_ask": True, "prompt": False, "after_approve": "allowed"},
        ),
        (
            "project settings approval restores prior access",
            {
                "settings": project, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "project", "run_mode": "interactive",
                "error_names_path": True, "would_have_access_without_entry": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "allowed"},
        ),
        (
            "project settings approval does not invent access",
            {
                "settings": project, "path": "~/Notes/today.md", "op": "write",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "project", "run_mode": "interactive",
                "error_names_path": True, "would_have_access_without_entry": False,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "blocked"},
        ),
        (
            "deny still blocks after approval",
            {
                "settings": deny, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "error_names_path": True, "deny_blocks": True, "approved": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "blocked"},
        ),
        (
            "filesystem.disabled skips ask",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "read",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "user", "run_mode": "interactive",
                "filesystem_disabled": True, "error_names_path": True,
            },
            {"blocked_by_ask": False, "prompt": False, "after_approve": "n/a"},
        ),
        (
            "managed settings approval allows read and write",
            {
                "settings": user, "path": "~/Notes/today.md", "op": "write",
                "access_via": "sandboxed_command", "platform": "linux",
                "entry_source": "managed", "run_mode": "interactive",
                "error_names_path": True,
            },
            {"blocked_by_ask": True, "prompt": True, "after_approve": "allowed"},
        ),
    ]

    for name, spec, want in cases:
        got = decide(spec)
        slim = {k: got[k] for k in ("blocked_by_ask", "prompt", "after_approve")}
        check(name, slim, want)

    check(
        "user ask excludes repository allowRead at or inside the path",
        user_ask_excludes_repo_allow_read(user, ["~/Notes", "~/Notes/archive"], "~/Notes/today.md"),
        True,
    )
    check(
        "user ask does not exclude an unrelated repository allowRead",
        user_ask_excludes_repo_allow_read(user, ["~/work"], "~/Notes/today.md"),
        False,
    )

    print("network=0 claude_invoked=0 sandbox_invoked=0")
    print("result=" + ("pass" if not FAILS else "fail"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
