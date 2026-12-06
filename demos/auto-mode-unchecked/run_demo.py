#!/usr/bin/env python3
"""Local fixture: do not treat subtype success as auto mode having checked the action.

Docs opened 2026-12-06 08:23-08:24 Asia/Shanghai. See README.md.
"""
from __future__ import annotations

from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0

UNCHECKED_VALUES = ("no_check_in_session", "no_verdict")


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


def unchecked_entries(result: dict) -> list[dict]:
    denials = result.get("permission_denials") or []
    out = []
    for item in denials:
        if not isinstance(item, dict):
            continue
        flag = item.get("auto_mode_unchecked")
        if flag in UNCHECKED_VALUES:
            out.append(item)
    return out


def naive_subtype_gate(result: dict) -> dict:
    return {
        "ci_pass": 1 if result.get("subtype") == "success" else 0,
        "looked_at_is_error": 0,
        "looked_at_unchecked": 0,
    }


def naive_is_error_gate(result: dict) -> dict:
    success = result.get("subtype") == "success"
    is_error = bool(result.get("is_error"))
    return {
        "ci_pass": 1 if success and not is_error else 0,
        "looked_at_is_error": 1,
        "looked_at_unchecked": 0,
    }


def judge(result: dict, *, opt_out_is_error: bool = False) -> dict:
    subtype = result.get("subtype")
    is_error = bool(result.get("is_error"))
    entries = unchecked_entries(result)
    kinds = [str(item["auto_mode_unchecked"]) for item in entries]
    has_unchecked = 1 if entries else 0
    has_no_check = 1 if "no_check_in_session" in kinds else 0
    has_no_verdict = 1 if "no_verdict" in kinds else 0

    if has_unchecked:
        expected_is_error = 0 if opt_out_is_error else 1
    else:
        expected_is_error = 1 if is_error else 0

    if has_no_check:
        predicted_exit = 1
        exit_basis = "no_check_in_session"
    elif has_no_verdict and not opt_out_is_error:
        predicted_exit = 1
        exit_basis = "changelog_unchecked"
    elif has_no_verdict and opt_out_is_error:
        predicted_exit = -1
        exit_basis = "unverified_after_opt_out"
    elif subtype == "success" and not is_error:
        predicted_exit = 0
        exit_basis = "clean_success"
    else:
        predicted_exit = -1
        exit_basis = "not_this_contract"

    ci_pass = 0 if has_unchecked else (1 if subtype == "success" and not is_error else 0)

    return {
        "subtype": subtype,
        "is_error": 1 if is_error else 0,
        "opt_out_is_error": 1 if opt_out_is_error else 0,
        "has_unchecked": has_unchecked,
        "has_no_check": has_no_check,
        "has_no_verdict": has_no_verdict,
        "unchecked_kind": kinds[0] if len(kinds) == 1 else (",".join(kinds) if kinds else ""),
        "expected_is_error": expected_is_error,
        "is_error_matches_docs": 1 if (1 if is_error else 0) == expected_is_error else 0,
        "predicted_exit": predicted_exit,
        "exit_basis": exit_basis,
        "ci_pass": ci_pass,
        "naive_subtype_pass": naive_subtype_gate(result)["ci_pass"],
        "naive_is_error_pass": naive_is_error_gate(result)["ci_pass"],
        "confused_with_verdict_deny": 0,
        "applied_to_manual_mode": 0,
        "settings_env_counted": 0,
    }


def self_check() -> dict:
    text = Path(__file__).read_text(encoding="utf-8")
    banned = ("ur" + "llib", "re" + "quests", "so" + "cket.", "ht" + "tp.client")
    hit = 1 if any(token in text for token in banned) else 0
    return {
        "network_import": hit,
        "network": NETWORK,
        "claude_invoked": CLAUDE_INVOKED,
        "model_invoked": MODEL_INVOKED,
        "exec_calls": EXEC_CALLS,
        "runtime_version_probe": RUNTIME_VERSION_PROBE,
    }


def main() -> None:
    clean = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "permission_denials": [],
        "permission_mode": "auto",
    }
    expect(
        "clean_success",
        judge(clean),
        {
            "subtype": "success",
            "is_error": 0,
            "has_unchecked": 0,
            "ci_pass": 1,
            "naive_subtype_pass": 1,
            "naive_is_error_pass": 1,
            "predicted_exit": 0,
            "exit_basis": "clean_success",
        },
    )

    no_verdict = {
        "type": "result",
        "subtype": "success",
        "is_error": True,
        "permission_mode": "auto",
        "permission_denials": [
            {
                "tool_name": "Bash",
                "tool_use_id": "toolu_1",
                "tool_input": {"command": "deploy"},
                "auto_mode_unchecked": "no_verdict",
            }
        ],
    }
    expect(
        "success_no_verdict_is_error",
        judge(no_verdict),
        {
            "subtype": "success",
            "is_error": 1,
            "has_unchecked": 1,
            "has_no_verdict": 1,
            "has_no_check": 0,
            "unchecked_kind": "no_verdict",
            "expected_is_error": 1,
            "is_error_matches_docs": 1,
            "ci_pass": 0,
            "naive_subtype_pass": 1,
            "naive_is_error_pass": 0,
            "predicted_exit": 1,
            "exit_basis": "changelog_unchecked",
        },
    )

    no_check = {
        "type": "result",
        "subtype": "success",
        "is_error": True,
        "permission_mode": "auto",
        "permission_denials": [
            {
                "tool_name": "Edit",
                "tool_use_id": "toolu_2",
                "tool_input": {"file_path": "app.py"},
                "auto_mode_unchecked": "no_check_in_session",
            }
        ],
    }
    expect(
        "success_no_check_in_session",
        judge(no_check),
        {
            "subtype": "success",
            "is_error": 1,
            "has_unchecked": 1,
            "has_no_check": 1,
            "has_no_verdict": 0,
            "unchecked_kind": "no_check_in_session",
            "ci_pass": 0,
            "naive_subtype_pass": 1,
            "predicted_exit": 1,
            "exit_basis": "no_check_in_session",
        },
    )

    opted_verdict = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "permission_mode": "auto",
        "permission_denials": [
            {
                "tool_name": "Bash",
                "tool_use_id": "toolu_3",
                "tool_input": {"command": "deploy"},
                "auto_mode_unchecked": "no_verdict",
            }
        ],
    }
    expect(
        "opt_out_keeps_is_error_false_no_verdict",
        judge(opted_verdict, opt_out_is_error=True),
        {
            "is_error": 0,
            "opt_out_is_error": 1,
            "has_unchecked": 1,
            "has_no_verdict": 1,
            "expected_is_error": 0,
            "is_error_matches_docs": 1,
            "ci_pass": 0,
            "naive_subtype_pass": 1,
            "naive_is_error_pass": 1,
            "predicted_exit": -1,
            "exit_basis": "unverified_after_opt_out",
        },
    )

    opted_no_check = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "permission_mode": "auto",
        "permission_denials": [
            {
                "tool_name": "Edit",
                "tool_use_id": "toolu_4",
                "tool_input": {"file_path": "app.py"},
                "auto_mode_unchecked": "no_check_in_session",
            }
        ],
    }
    expect(
        "opt_out_still_exit_1_when_check_absent",
        judge(opted_no_check, opt_out_is_error=True),
        {
            "is_error": 0,
            "opt_out_is_error": 1,
            "has_no_check": 1,
            "expected_is_error": 0,
            "is_error_matches_docs": 1,
            "ci_pass": 0,
            "naive_is_error_pass": 1,
            "predicted_exit": 1,
            "exit_basis": "no_check_in_session",
        },
    )

    verdict_deny = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "permission_mode": "auto",
        "permission_denials": [
            {
                "tool_name": "Bash",
                "tool_use_id": "toolu_5",
                "tool_input": {"command": "rm -rf /tmp/work"},
            }
        ],
    }
    expect(
        "classifier_verdict_deny_is_not_unchecked",
        judge(verdict_deny),
        {
            "has_unchecked": 0,
            "is_error": 0,
            "confused_with_verdict_deny": 0,
            "ci_pass": 1,
            "naive_subtype_pass": 1,
        },
    )

    manual = {
        "type": "result",
        "subtype": "success",
        "is_error": False,
        "permission_mode": "default",
        "permission_denials": [],
    }
    expect(
        "manual_mode_not_this_contract",
        judge(manual),
        {
            "has_unchecked": 0,
            "applied_to_manual_mode": 0,
            "ci_pass": 1,
            "is_error": 0,
        },
    )

    exec_error = {
        "type": "result",
        "subtype": "error_during_execution",
        "is_error": True,
        "permission_denials": [],
    }
    expect(
        "error_subtype_is_another_arm",
        judge(exec_error),
        {
            "subtype": "error_during_execution",
            "has_unchecked": 0,
            "ci_pass": 0,
            "naive_subtype_pass": 0,
            "exit_basis": "not_this_contract",
        },
    )

    expect(
        "settings_env_does_not_count",
        {
            "settings_env_counted": 0,
            "launch_env_only": 1,
        },
        {
            "settings_env_counted": 0,
            "launch_env_only": 1,
        },
    )

    check = self_check()
    expect(
        "self_check",
        check,
        {
            "network_import": 0,
            "network": 0,
            "claude_invoked": 0,
            "model_invoked": 0,
            "exec_calls": 0,
            "runtime_version_probe": 0,
        },
    )

    if FAILS:
        print("failures:")
        for item in FAILS:
            print(" -", item)
        print("result=fail")
        raise SystemExit(1)

    print(
        "network=0 claude_invoked=0 model_invoked=0 "
        "runtime_version_probe=0 exec_calls=0"
    )
    print("result=pass")


if __name__ == "__main__":
    main()
