#!/usr/bin/env python3
"""Local fixture: do not treat allow rules, auto mode, or bypassPermissions
as meaning the first file transfer to a connector already went through.

Docs opened 2026-12-07 08:27:19 Asia/Shanghai. See README.md.
"""
from __future__ import annotations

from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0

# Connectors that use their own file tools and skip this first-transfer prompt.
OWN_FILE_TOOLS = frozenset({"Google Drive", "Gmail", "Microsoft 365"})

DIRECTORY_CONNECTOR = "anthropic_directory_connector"


def expect(name: str, actual: dict, expected: dict) -> None:
    bad = []
    for key, want in expected.items():
        got = actual.get(key, "<missing>")
        if got != want:
            bad.append(f"{key}: got {got!r} want {want!r}")
    if bad:
        FAILS.append(name + " | " + "; ".join(bad))
    shown = " ".join(f"{key}={actual.get(key, '<missing>')}" for key in expected)
    print(f"case={name} {shown}")


def requirements_ok(req: dict) -> bool:
    """File transfer requirements from mcp.md (beta). Missing any one means
    the first-transfer permission contract is not applied in this fixture.
    """
    return (
        req.get("interactive_local") is True
        and req.get("surface") in {"terminal", "vscode"}
        and req.get("version_ok") is True  # v2.1.333 or later
        and req.get("feature_flag_fetching") is True
        and req.get("code_mode") is False
        and req.get("custom_base_url") is False
        and req.get("org_allows_uploads", True) is True
    )


def decide(event: dict) -> dict:
    """Simulate the first-transfer permission contract.

    Official pages (2026-12-07): you see a permission prompt before the first
    file transfer from your computer to each connector other than Google Drive,
    Gmail, and Microsoft 365, even in auto or bypassPermissions mode, even when
    an allow rule matches, and even if the auto-mode classifier allows it.
    In dontAsk mode that transfer fails; an allow rule or PreToolUse hook cannot
    approve it. Any other file can go without this special prompt, as the
    permission mode and rules allow, including later sessions on the same
    computer, and every upload to the three excepted connectors.
    """
    req = event.get("requirements") or {}
    if not requirements_ok(req):
        reasons = []
        if req.get("interactive_local") is not True:
            reasons.append("not_interactive_local")
        if req.get("surface") not in {"terminal", "vscode"}:
            reasons.append("unsupported_surface")
        if req.get("version_ok") is not True:
            reasons.append("version_below_2_1_333")
        if req.get("feature_flag_fetching") is not True:
            reasons.append("feature_flag_fetching_off")
        if req.get("code_mode") is True:
            reasons.append("code_mode_on")
        if req.get("custom_base_url") is True:
            reasons.append("custom_anthropic_base_url")
        if req.get("org_allows_uploads") is False:
            reasons.append("org_policy_blocks")
        return {
            "outcome": "requirements_not_met",
            "file_sent": 0,
            "special_first_prompt": 0,
            "requirements_ok": 0,
            "reason": ",".join(reasons) or "requirements_not_met",
        }

    connector = event["connector"]
    first_to_this_connector_on_this_computer = bool(event.get("first_on_this_computer"))
    mode = event.get("permission_mode")
    allow_rule = bool(event.get("allow_rule"))
    classifier_allows = bool(event.get("classifier_allows"))
    hook_allow = bool(event.get("hook_allow"))

    uses_own_file_tools = 1 if connector in OWN_FILE_TOOLS else 0
    special_gate = first_to_this_connector_on_this_computer and not uses_own_file_tools

    if not special_gate:
        # Follow ordinary mode/rules. This fixture only models a narrow slice:
        # an allow rule in auto / dontAsk / bypassPermissions lets the file go
        # when the special first-transfer gate does not apply.
        if mode == "dontAsk" and not allow_rule and not hook_allow:
            outcome = "follow_mode_and_rules"
            sent = 0 if event.get("would_otherwise_prompt") else 1
        else:
            outcome = "follow_mode_and_rules"
            sent = 1
        return {
            "outcome": outcome,
            "file_sent": sent,
            "special_first_prompt": 0,
            "requirements_ok": 1,
            "uses_own_file_tools": uses_own_file_tools,
            "allow_rule_skipped_special_gate": 0,
            "classifier_skipped_special_gate": 0,
            "hook_skipped_special_gate": 0,
        }

    # Special first-transfer gate applies.
    if mode == "dontAsk":
        # mcp.md: the transfer fails; approve it in another permission mode.
        # permission-modes.md: an allow rule or PreToolUse hook can't approve it.
        return {
            "outcome": "fail",
            "file_sent": 0,
            "special_first_prompt": 0,
            "requirements_ok": 1,
            "uses_own_file_tools": 0,
            "allow_rule_skipped_special_gate": 1 if allow_rule else 0,
            "classifier_skipped_special_gate": 1 if classifier_allows else 0,
            "hook_skipped_special_gate": 1 if hook_allow else 0,
            "error": "No file was sent: the first time that Claude Code sends a file to a connector",
        }

    # auto, bypassPermissions, default (Manual), acceptEdits: still a prompt.
    return {
        "outcome": "prompt",
        "file_sent": 0,
        "special_first_prompt": 1,
        "requirements_ok": 1,
        "uses_own_file_tools": 0,
        "allow_rule_skipped_special_gate": 1 if allow_rule else 0,
        "classifier_skipped_special_gate": 1 if classifier_allows else 0,
        "hook_skipped_special_gate": 0,
    }


def default_req(**overrides: object) -> dict:
    base: dict = {
        "interactive_local": True,
        "surface": "terminal",
        "version_ok": True,
        "feature_flag_fetching": True,
        "code_mode": False,
        "custom_base_url": False,
        "org_allows_uploads": True,
    }
    base.update(overrides)
    return base


def main() -> int:
    cases: list[tuple[str, dict, dict]] = [
        (
            "first_directory_connector_auto_still_prompts",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "requirements": default_req(),
            },
            {"outcome": "prompt", "special_first_prompt": 1, "file_sent": 0},
        ),
        (
            "first_directory_connector_auto_allow_rule_still_prompts",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "allow_rule": True,
                "requirements": default_req(),
            },
            {
                "outcome": "prompt",
                "special_first_prompt": 1,
                "file_sent": 0,
                "allow_rule_skipped_special_gate": 1,
            },
        ),
        (
            "first_directory_connector_auto_classifier_allows_still_prompts",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "classifier_allows": True,
                "requirements": default_req(),
            },
            {
                "outcome": "prompt",
                "special_first_prompt": 1,
                "file_sent": 0,
                "classifier_skipped_special_gate": 1,
            },
        ),
        (
            "first_directory_connector_bypasspermissions_still_prompts",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "bypassPermissions",
                "requirements": default_req(),
            },
            {"outcome": "prompt", "special_first_prompt": 1, "file_sent": 0},
        ),
        (
            "first_directory_connector_dontask_fails",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "dontAsk",
                "requirements": default_req(),
            },
            {
                "outcome": "fail",
                "file_sent": 0,
                "special_first_prompt": 0,
                "error": "No file was sent: the first time that Claude Code sends a file to a connector",
            },
        ),
        (
            "first_directory_connector_dontask_allow_or_hook_still_fails",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "dontAsk",
                "allow_rule": True,
                "hook_allow": True,
                "requirements": default_req(),
            },
            {
                "outcome": "fail",
                "file_sent": 0,
                "allow_rule_skipped_special_gate": 1,
                "hook_skipped_special_gate": 1,
            },
        ),
        (
            "later_file_same_computer_auto_allow_follows_rules",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": False,
                "permission_mode": "auto",
                "allow_rule": True,
                "requirements": default_req(),
            },
            {
                "outcome": "follow_mode_and_rules",
                "special_first_prompt": 0,
                "file_sent": 1,
            },
        ),
        (
            "google_drive_first_transfer_no_special_prompt",
            {
                "connector": "Google Drive",
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "allow_rule": True,
                "requirements": default_req(),
            },
            {
                "outcome": "follow_mode_and_rules",
                "special_first_prompt": 0,
                "uses_own_file_tools": 1,
                "file_sent": 1,
            },
        ),
        (
            "gmail_first_transfer_no_special_prompt",
            {
                "connector": "Gmail",
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "allow_rule": True,
                "requirements": default_req(),
            },
            {
                "outcome": "follow_mode_and_rules",
                "special_first_prompt": 0,
                "uses_own_file_tools": 1,
                "file_sent": 1,
            },
        ),
        (
            "microsoft_365_first_transfer_no_special_prompt",
            {
                "connector": "Microsoft 365",
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "allow_rule": True,
                "requirements": default_req(),
            },
            {
                "outcome": "follow_mode_and_rules",
                "special_first_prompt": 0,
                "uses_own_file_tools": 1,
                "file_sent": 1,
            },
        ),
        (
            "feature_flag_fetching_off_local_session_requirements_not_met",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "requirements": default_req(feature_flag_fetching=False),
            },
            {
                "outcome": "requirements_not_met",
                "file_sent": 0,
                "special_first_prompt": 0,
                "reason": "feature_flag_fetching_off",
            },
        ),
        (
            "code_mode_on_requirements_not_met",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "requirements": default_req(code_mode=True),
            },
            {
                "outcome": "requirements_not_met",
                "file_sent": 0,
                "reason": "code_mode_on",
            },
        ),
        (
            "custom_base_url_requirements_not_met",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "requirements": default_req(custom_base_url=True),
            },
            {
                "outcome": "requirements_not_met",
                "file_sent": 0,
                "reason": "custom_anthropic_base_url",
            },
        ),
        (
            "org_policy_blocks_requirements_not_met",
            {
                "connector": DIRECTORY_CONNECTOR,
                "first_on_this_computer": True,
                "permission_mode": "auto",
                "requirements": default_req(org_allows_uploads=False),
            },
            {
                "outcome": "requirements_not_met",
                "file_sent": 0,
                "reason": "org_policy_blocks",
            },
        ),
    ]

    for name, event, expected in cases:
        expect(name, decide(event), expected)

    print(
        f"network={NETWORK} claude_invoked={CLAUDE_INVOKED} "
        f"model_invoked={MODEL_INVOKED} runtime_version_probe={RUNTIME_VERSION_PROBE} "
        f"exec_calls={EXEC_CALLS}"
    )
    if FAILS:
        for item in FAILS:
            print("FAIL", item)
        print("result=fail")
        return 1
    print("result=pass")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
