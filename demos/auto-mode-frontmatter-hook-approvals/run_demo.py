#!/usr/bin/env python3
"""Local fixture: a hook's "allow" is not the same as auto mode approving the call.

Source: Claude Code changelog 2.1.345 (GitHub release updated 2026-12-10T22:04:55Z = 2026-12-11 06:04:55 Asia/Shanghai):
  "Changed auto mode to ignore approvals from hooks of skills, commands and agents;
   hooks in your settings and plugins can still approve"

Pure local simulation of that one sentence. No network, no Claude Code, no hooks executed.
Anything the sentence does not state is reported as 'unverified'.
"""
from __future__ import annotations

FAILS: list[str] = []

FRONTMATTER = {"skill", "command", "agent"}
SETTINGS_OR_PLUGIN = {"user_settings", "project_settings", "local_settings", "managed_settings", "plugin"}


def decide(s: dict) -> dict:
    mode = s.get("mode", "auto")
    src = s["hook_source"]
    decision = s.get("hook_decision", "allow")
    if decision != "allow":
        return {"hook_approval_counts": "n/a", "outcome": "not_an_approval",
                "note": "the changelog sentence is about approvals only"}
    if mode != "auto":
        return {"hook_approval_counts": "unverified", "outcome": "not_this_change",
                "note": "sentence names auto mode only"}
    if src in FRONTMATTER:
        return {"hook_approval_counts": "no", "outcome": "approval_ignored",
                "note": "what happens next (classifier, prompt, deny) is not stated"}
    if src in SETTINGS_OR_PLUGIN:
        return {"hook_approval_counts": "yes", "outcome": "hook_can_still_approve",
                "note": "still subject to deny/ask rules and other documented exceptions"}
    return {"hook_approval_counts": "unverified", "outcome": "source_not_named", "note": ""}


CASES = [
    ("auto_skill_hook_allow", {"hook_source": "skill"}, {"hook_approval_counts": "no", "outcome": "approval_ignored"}),
    ("auto_command_hook_allow", {"hook_source": "command"}, {"hook_approval_counts": "no", "outcome": "approval_ignored"}),
    ("auto_agent_hook_allow", {"hook_source": "agent"}, {"hook_approval_counts": "no", "outcome": "approval_ignored"}),
    ("auto_user_settings_hook_allow", {"hook_source": "user_settings"}, {"hook_approval_counts": "yes", "outcome": "hook_can_still_approve"}),
    ("auto_project_settings_hook_allow", {"hook_source": "project_settings"}, {"hook_approval_counts": "yes", "outcome": "hook_can_still_approve"}),
    ("auto_plugin_hook_allow", {"hook_source": "plugin"}, {"hook_approval_counts": "yes", "outcome": "hook_can_still_approve"}),
    ("auto_skill_hook_deny", {"hook_source": "skill", "hook_decision": "deny"}, {"outcome": "not_an_approval"}),
    ("manual_skill_hook_allow", {"mode": "default", "hook_source": "skill"}, {"outcome": "not_this_change"}),
    ("auto_mod_approval", {"hook_source": "mod"}, {"outcome": "source_not_named"}),
]


def main() -> int:
    for name, s, want in CASES:
        got = decide(s)
        bad = [k for k, v in want.items() if got.get(k) != v]
        if bad:
            FAILS.append(name)
        print(f"case={name} " + " ".join(f"{k}={got[k]}" for k in ("hook_approval_counts", "outcome")))
    print("network=0 claude_invoked=0 hooks_executed=0")
    print("result=" + ("fail " + ",".join(FAILS) if FAILS else "pass"))
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
