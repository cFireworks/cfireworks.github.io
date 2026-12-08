#!/usr/bin/env python3
"""Local fixture: do not treat the 2.1.339 warning as "auto mode is ending",
and do not treat a PreToolUse hook's updatedInput as already reviewed by the server.

Docs opened 2026-12-08 08:39:01-08:39:02 Asia/Shanghai. See README.md.
Pure local simulation. No network, no Claude Code, no model.
"""
from __future__ import annotations

FAILS: list[str] = []

HOOK_CHANGED_TEXT = "a hook changed this call's input after auto mode reviewed it"
LATER_CALL_TEXT = (
    "another call in this response was changed after auto mode reviewed it, "
    "or could not be confirmed unchanged"
)
COMMAND_HOOK_EXEMPT_TOOLS = {"Bash", "PowerShell", "Monitor", "Edit", "Write", "NotebookEdit"}


def expect(name: str, actual: dict, expected: dict) -> None:
    bad = [f"{k}: got {actual.get(k, '<missing>')!r} want {v!r}" for k, v in expected.items()
           if actual.get(k, "<missing>") != v]
    if bad:
        FAILS.append(name + " | " + "; ".join(bad))
    print(f"case={name} " + " ".join(f"{k}={actual.get(k, '<missing>')}" for k in expected))


def check_path(s: dict) -> dict:
    """Which auto mode check is in play, per permission-modes 'Server-side classifier review'
    and the auto-mode-classifier-billing page (snapshots of 2026-12-08)."""
    if s.get("server_reviews_session") is True:
        return {"check_in_play": "server_side", "classifier_requests_billed": 0}
    # Server doesn't review this session: gateway drops review request/results, or
    # platform/region/credential without server-side checks yet.
    if s.get("api_stopped_accepting_fallback") is True and s.get("interactive_terminal") is True:
        return {
            "check_in_play": "none_user_approves",
            "prompt": "Auto mode can't check actions in this session, so this one needs your approval",
        }
    return {"check_in_play": "claude_code_own_classifier_requests", "classifier_requests_billed": "per_account"}


def hook_updated_input(s: dict) -> dict:
    """PreToolUse updatedInput in auto mode, per hooks reference (snapshot 2026-12-08)."""
    if not s.get("hook_returned_updated_input"):
        return {"server_reviewed_what_runs": 1, "denial": "none"}
    if s.get("permission_decision"):
        return {"server_reviewed_what_runs": "unverified", "denial": "follows_permission_decision"}
    server = s.get("server_reviews_session") is True
    direct_interactive = s.get("direct_anthropic") is True and s.get("surface") in {"terminal", "vscode"}
    exempt = (
        s.get("hook_kind") == "command"
        and s.get("tool") in COMMAND_HOOK_EXEMPT_TOOLS
        and not s.get("earlier_call_in_response_changed")
        and not s.get("asks_outside_sandbox")
    )
    if server and direct_interactive and not exempt:
        return {"server_reviewed_what_runs": 0, "denial": "can_deny_no_verdict", "text": HOOK_CHANGED_TEXT}
    if server and not direct_interactive:
        return {"server_reviewed_what_runs": 0, "denial": "can_deny_no_verdict", "text": "unverified_for_this_surface"}
    if server and exempt:
        return {"server_reviewed_what_runs": "unverified", "denial": "without_this_denial"}
    # Built-in (Claude Code's own classifier requests) still in play: changelog 2.1.339
    # only announces a warning about what will change; the pages do not describe it.
    return {"server_reviewed_what_runs": "unverified", "denial": "unverified_future_change"}


def main() -> None:
    expect("server_reviews_session", check_path({"server_reviews_session": True}),
           {"check_in_play": "server_side", "classifier_requests_billed": 0})
    expect("server_not_reviewing_fallback_to_own_requests", check_path({"server_reviews_session": False}),
           {"check_in_play": "claude_code_own_classifier_requests"})
    expect("gateway_fallback_retired_interactive",
           check_path({"server_reviews_session": False, "api_stopped_accepting_fallback": True,
                       "interactive_terminal": True}),
           {"check_in_play": "none_user_approves",
            "prompt": "Auto mode can't check actions in this session, so this one needs your approval"})

    expect("hook_updated_input_server_review_direct_terminal",
           hook_updated_input({"hook_returned_updated_input": True, "server_reviews_session": True,
                               "direct_anthropic": True, "surface": "terminal", "hook_kind": "http",
                               "tool": "Bash"}),
           {"server_reviewed_what_runs": 0, "denial": "can_deny_no_verdict", "text": HOOK_CHANGED_TEXT})
    expect("command_hook_bash_exempt_in_those_sessions",
           hook_updated_input({"hook_returned_updated_input": True, "server_reviews_session": True,
                               "direct_anthropic": True, "surface": "terminal", "hook_kind": "command",
                               "tool": "Bash"}),
           {"denial": "without_this_denial"})
    expect("command_hook_bash_earlier_call_changed",
           hook_updated_input({"hook_returned_updated_input": True, "server_reviews_session": True,
                               "direct_anthropic": True, "surface": "terminal", "hook_kind": "command",
                               "tool": "Bash", "earlier_call_in_response_changed": True}),
           {"denial": "can_deny_no_verdict", "text": HOOK_CHANGED_TEXT})
    expect("hook_updated_input_builtin_check_future_unverified",
           hook_updated_input({"hook_returned_updated_input": True, "server_reviews_session": False,
                               "direct_anthropic": True, "surface": "terminal", "hook_kind": "http",
                               "tool": "Bash"}),
           {"denial": "unverified_future_change"})
    expect("no_hook_change",
           hook_updated_input({"hook_returned_updated_input": False}),
           {"server_reviewed_what_runs": 1, "denial": "none"})

    print("network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0")
    if FAILS:
        for f in FAILS:
            print("FAIL", f)
        print("result=fail")
    else:
        print("result=pass")


if __name__ == "__main__":
    main()
