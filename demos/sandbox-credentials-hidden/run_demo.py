#!/usr/bin/env python3
"""Local fixture: do not treat "the sandbox is on" as "sandboxed commands can no longer read saved logins".

Source: Claude Code changelog 2.1.341 (GitHub release published_at 2026-12-09T20:25:55Z = 2026-12-10 04:25:55 Asia/Shanghai):
  "Changed sandboxed commands to no longer read saved SSH, cloud and similar logins by default;
   allow one with sandbox.filesystem.allowRead, or all with sandbox.credentials.preset set to \"none\""
Docs opened 2026-12-10 08:23 Asia/Shanghai: sandboxing.md ("Credentials hidden by default"),
settings-reference.md (sandbox.credentials.preset).

Pure local simulation of the documented contract. No network, no Claude Code, no real sandbox,
no reading of any real credential file.
"""
from __future__ import annotations

FAILS: list[str] = []

HIDDEN_BY_DEFAULT = {"ssh", "aws", "gcloud", "azure", "okta", "vault", "terraform", "gnupg", "claude_code_signin"}
STILL_READABLE = {"npm", "gh", "git_https", "docker", "kubernetes"}
NOT_COVERED = {"env_var", "macos_keychain", "claude_json_api_key", "wsl_windows_profile"}
OUTSIDE_SANDBOX = {"read_tool", "unsandboxed_retry", "hook", "local_mcp", "user_bang_command"}


def expect(name: str, actual: dict, expected: dict) -> None:
    bad = [f"{k}: got {actual.get(k, '<missing>')!r} want {v!r}" for k, v in expected.items()
           if actual.get(k, "<missing>") != v]
    if bad:
        FAILS.append(name + " | " + "; ".join(bad))
    print(f"case={name} " + " ".join(f"{k}={actual.get(k, '<missing>')}" for k in expected))


def decide(s: dict) -> dict:
    """Model only what changelog 2.1.341 and the sandboxing docs state. Else 'unverified'."""
    if not s.get("sandbox_enabled", True):
        return {"sandboxed_access": "not_this_change", "reason": "sandbox is off by default"}
    if s.get("actor", "sandboxed_command") in OUTSIDE_SANDBOX:
        return {"sandboxed_access": "readable", "reason": "runs outside the sandbox; use a Read deny rule to block the Read tool"}
    if s.get("location") in STILL_READABLE:
        return {"sandboxed_access": "readable", "reason": "everyday commands use it; not on the hidden list"}
    if s.get("location") in NOT_COVERED:
        return {"sandboxed_access": "readable", "reason": "docs say not covered; add your own credentials entry"}
    if s.get("location") not in HIDDEN_BY_DEFAULT:
        return {"sandboxed_access": "unverified", "reason": "location not listed"}
    if s.get("version", "2.1.341") < "2.1.341":
        return {"sandboxed_access": "unverified", "reason": "docs say requires v2.1.341 or later"}
    if s.get("platform", "linux") not in {"macos", "linux", "wsl2"}:
        return {"sandboxed_access": "unverified", "reason": "docs name macOS, Linux, WSL2 only"}
    if s.get("filesystem_disabled"):
        return {"sandboxed_access": "readable", "reason": "default hidden list is part of the filesystem layer"}
    if s.get("preset") == "none":
        if s.get("preset_source", "user") in {"user", "managed", "settings_flag"}:
            return {"sandboxed_access": "readable", "reason": "preset none turns the whole list off"}
        return {"sandboxed_access": "hidden", "reason": "preset honored only from user, managed, --settings"}
    if s.get("allow_read_exact"):
        if s.get("allow_read_source", "user") in {"user", "managed", "settings_flag"}:
            return {"sandboxed_access": "readable", "reason": "allowRead re-opens one exact location"}
        return {"sandboxed_access": "hidden", "reason": "allowRead for these locations honored only from user, managed, --settings"}
    if s.get("started_inside_or_write_granted"):
        return {"sandboxed_access": "readable", "reason": "started inside it, or write access granted via allowWrite/--add-dir"}
    if s.get("desktop_code_tab"):
        return {"sandboxed_access": "unverified", "reason": "some Desktop Code-tab sessions leave locations readable; changelog says hiding is paused in Desktop with exceptions"}
    return {"sandboxed_access": "hidden", "reason": "default preset standard from 2.1.341"}


def main() -> None:
    base = {"sandbox_enabled": True, "actor": "sandboxed_command", "location": "aws"}
    expect("default_sandboxed_aws", decide(base), {"sandboxed_access": "hidden"})
    expect("sandbox_off", decide({**base, "sandbox_enabled": False}), {"sandboxed_access": "not_this_change"})
    expect("read_tool_aws", decide({**base, "actor": "read_tool"}), {"sandboxed_access": "readable"})
    expect("hook_ssh", decide({**base, "actor": "hook", "location": "ssh"}), {"sandboxed_access": "readable"})
    expect("npm_token", decide({**base, "location": "npm"}), {"sandboxed_access": "readable"})
    expect("env_secret", decide({**base, "location": "env_var"}), {"sandboxed_access": "readable"})
    expect("preset_none_user", decide({**base, "preset": "none"}), {"sandboxed_access": "readable"})
    expect("preset_none_project", decide({**base, "preset": "none", "preset_source": "project"}), {"sandboxed_access": "hidden"})
    expect("allowread_aws_user", decide({**base, "allow_read_exact": True}), {"sandboxed_access": "readable"})
    expect("filesystem_disabled", decide({**base, "filesystem_disabled": True}), {"sandboxed_access": "readable"})
    expect("write_granted_to_location", decide({**base, "started_inside_or_write_granted": True}), {"sandboxed_access": "readable"})
    expect("desktop_code_tab", decide({**base, "desktop_code_tab": True}), {"sandboxed_access": "unverified"})
    expect("native_windows", decide({**base, "platform": "windows"}), {"sandboxed_access": "unverified"})

    print("network=0 claude_invoked=0 sandbox_invoked=0 credential_files_read=0")
    if FAILS:
        for f in FAILS:
            print("FAIL", f)
        print("result=fail")
    else:
        print("result=pass")


if __name__ == "__main__":
    main()
