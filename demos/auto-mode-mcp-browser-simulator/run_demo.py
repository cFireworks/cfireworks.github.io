#!/usr/bin/env python3
"""Local fixture: in auto mode, do not treat a permission allow rule as the last word
for browser and simulator actions that come from MCP servers (e.g. Playwright clicks).

Source: Claude Code changelog 2.1.340 (published 2026-12-08T22:05:51Z = 2026-12-09 06:05:51 Asia/Shanghai):
  "Changed auto mode to block browser and simulator actions from MCP servers, such as
   Playwright clicks, when its safety check flags them, even if a rule allows them"
Docs opened 2026-12-09 08:20 Asia/Shanghai. The permission-modes decision order does not
list this case yet.

Pure local simulation. No network, no Claude Code, no model, no browser.
"""
from __future__ import annotations

FAILS: list[str] = []

MCP_BROWSER_KINDS = {"mcp_browser", "mcp_simulator"}


def expect(name: str, actual: dict, expected: dict) -> None:
    bad = [f"{k}: got {actual.get(k, '<missing>')!r} want {v!r}" for k, v in expected.items()
           if actual.get(k, "<missing>") != v]
    if bad:
        FAILS.append(name + " | " + "; ".join(bad))
    print(f"case={name} " + " ".join(f"{k}={actual.get(k, '<missing>')}" for k in expected))


def decide(s: dict) -> dict:
    """Model only what changelog 2.1.340 states. Everything else is 'unverified'."""
    if s.get("deny_rule"):
        return {"outcome": "denied_by_deny_rule", "source": "permissions deny rule"}
    if s.get("mode") != "auto":
        return {"outcome": "unverified", "source": "changelog 2.1.340 names auto mode only"}
    if s.get("action_kind") in MCP_BROWSER_KINDS:
        if s.get("safety_check_flags"):
            return {"outcome": "blocked_by_safety_check",
                    "source": "changelog 2.1.340",
                    "allow_rule_overrides": 0 if s.get("allow_rule") else "n/a"}
        return {"outcome": "unverified",
                "source": "changelog says 'when its safety check flags them'; unflagged case not stated"}
    if s.get("action_kind") == "claude_in_chrome":
        return {"outcome": "separate_documented_path",
                "source": "permission-modes: classifier can review a Claude in Chrome action an allow rule matches"}
    if s.get("action_kind") == "computer_use":
        return {"outcome": "unverified",
                "source": "computer-use is a built-in MCP server; changelog does not name it"}
    return {"outcome": "not_this_change", "source": "outside browser/simulator MCP actions"}


def main() -> None:
    expect("auto_mcp_playwright_flagged_allow_rule",
           decide({"mode": "auto", "action_kind": "mcp_browser", "safety_check_flags": True, "allow_rule": True}),
           {"outcome": "blocked_by_safety_check", "allow_rule_overrides": 0})
    expect("auto_mcp_simulator_flagged_no_rule",
           decide({"mode": "auto", "action_kind": "mcp_simulator", "safety_check_flags": True}),
           {"outcome": "blocked_by_safety_check"})
    expect("auto_mcp_playwright_not_flagged",
           decide({"mode": "auto", "action_kind": "mcp_browser", "safety_check_flags": False, "allow_rule": True}),
           {"outcome": "unverified"})
    expect("manual_mcp_playwright_flagged",
           decide({"mode": "default", "action_kind": "mcp_browser", "safety_check_flags": True, "allow_rule": True}),
           {"outcome": "unverified"})
    expect("auto_claude_in_chrome",
           decide({"mode": "auto", "action_kind": "claude_in_chrome", "allow_rule": True}),
           {"outcome": "separate_documented_path"})
    expect("auto_computer_use",
           decide({"mode": "auto", "action_kind": "computer_use", "safety_check_flags": True}),
           {"outcome": "unverified"})
    expect("auto_bash_allow_rule",
           decide({"mode": "auto", "action_kind": "bash", "allow_rule": True}),
           {"outcome": "not_this_change"})
    expect("deny_rule_wins",
           decide({"mode": "auto", "action_kind": "mcp_browser", "deny_rule": True}),
           {"outcome": "denied_by_deny_rule"})

    print("network=0 claude_invoked=0 model_invoked=0 browser_invoked=0 runtime_version_probe=0")
    if FAILS:
        for f in FAILS:
            print("FAIL", f)
        print("result=fail")
    else:
        print("result=pass")


if __name__ == "__main__":
    main()
