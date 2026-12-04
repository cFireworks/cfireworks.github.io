#!/usr/bin/env python3
"""本地夹具：企业控制台里已经存下的 hooks / statusLine，从哪一版进运行时。

按 2026-12-04 08:31:13–08:31:14（Asia/Shanghai）打开的页面：
- changelog.md（1565805 字节）：页首 2.1.336，December 3, 2026。
  Added：Enterprise Admin Console 组织的设置里加上 hooks 和 status line，
  包括控制台里已经存下的 hooks。
- admin-console-claude-code.md（49708 字节）：2.1.336 起作为托管设置应用，不先问开发者。
  已经保存的值在开发者升到该版本后生效。更早版本忽略控制台，或只跟随其中一部分。
- admin-console-claude-code-reference.md（35855 字节）：这两项需要 2.1.336 或更高。
  更早版本忽略它们，并仍使用 connection。不接受组织命令时两项都不应用；
  JSON 含 hooks 时下次启动也不用 connection。
- hooks.md（299797 字节）：没有 2.1.336，也没有 Enterprise Admin Console。
  用户、项目、本地的 disableAllHooks 关不掉托管 hooks。
- server-managed-settings.md（58515 字节）：另一条路径。JSON 含 hooks，并有审批对话框。
  本夹具不模拟那个对话框，也不把它标成控制台路径的行为。
- settings-reference.md（472369 字节）：没有 allowedAdminConsoleOrgUUIDs。

GitHub tag v2.1.336：published_at 2026-12-03T20:16:11Z。
不是 draft，也不是 prerelease。发布说明里有同一句 hooks and a status line。

这是按官方页和 2.1.336 changelog 做的本地模拟，不是 Claude Code 运行时。
不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。
"""

from __future__ import annotations

from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0

GATE = (2, 1, 336)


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


def version_tuple(text: str) -> tuple[int, int, int]:
    major, minor, patch = text.split(".")
    return (int(major), int(minor), int(patch))


def base(**overrides: object) -> dict:
    spec = {
        "version": "2.1.336",
        "signed_in": 1,
        "bare": 0,
        "policy_helper": 0,
        "has_computer_managed": 0,
        "force_login_names_org": 0,
        "allowed_admin_names_org": 0,
        "other_org_commands_in_30_days": 0,
        "gateway_managed_after_login": 0,
        "org_hook_count": 1,
        "group_hook_count": 0,
        "console_hooks_unreadable": 0,
        "console_has_statusline": 1,
        "group_disable_all_hooks": 0,
        "developer_disable_all_hooks": 0,
        "developer_has_hooks": 1,
        "developer_has_statusline": 1,
        "computer_has_hooks": 0,
        "computer_has_statusline": 0,
        "allow_managed_hooks_only": 0,
    }
    spec.update(overrides)
    return spec


def empty_row() -> dict:
    return {
        "version": "",
        "console_followed": 0,
        "follow_basis": "",
        "accepts_org_commands": 0,
        "accept_basis": "",
        "allowed_admin_changed_accept": 0,
        "console_hooks_applied": 0,
        "console_hooks_scheduled": 0,
        "console_statusline_applied": 0,
        "landed_as_managed": 0,
        "apply_without_asking": 0,
        "asked_developer": 0,
        "server_managed_dialog_simulated": 0,
        "console_connection": 0,
        "computer_hooks_run": 0,
        "computer_statusline_applied": 0,
        "developer_hooks_run": 0,
        "developer_statusline_applied": 0,
        "settings_error": 0,
        "status_names_hooks": 0,
        "session_continues": 0,
        "json_allow_rules_applied": 0,
        "json_sandbox_enabled_applied": 0,
        "json_required_minimum_version_applied": 0,
    }


def developer_own(spec: dict, row: dict) -> None:
    """控制台没进叠加时，开发者自己的钩子仍按他自己的开关。--bare 页上没写这一层。"""
    if spec["bare"]:
        row["developer_hooks_run"] = "unverified"
        row["developer_statusline_applied"] = "unverified"
        return
    if spec["developer_disable_all_hooks"]:
        row["developer_hooks_run"] = 0
        row["developer_statusline_applied"] = 0
        return
    row["developer_hooks_run"] = 1 if spec["developer_has_hooks"] else 0
    row["developer_statusline_applied"] = 1 if spec["developer_has_statusline"] else 0


def deliver(spec: dict) -> dict:
    """按控制台指南和参考页调度。不调用 Claude Code。"""
    row = empty_row()
    row["version"] = spec["version"]
    new = version_tuple(spec["version"]) >= GATE
    has_hooks = spec["org_hook_count"] + spec["group_hook_count"] > 0
    hooks_key_set = has_hooks or spec["console_hooks_unreadable"] == 1

    if not spec["signed_in"]:
        row["follow_basis"] = "not_signed_in"
    elif spec["policy_helper"]:
        row["follow_basis"] = "policy_helper"
    elif spec["gateway_managed_after_login"]:
        row["follow_basis"] = "gateway_managed"
    elif spec["has_computer_managed"] and not (
        spec["force_login_names_org"] or spec["allowed_admin_names_org"]
    ):
        row["follow_basis"] = "managed_settings_ignore_console"
    else:
        row["console_followed"] = 1
        row["follow_basis"] = "console_followed"

    if spec["force_login_names_org"]:
        row["accepts_org_commands"] = 1
        row["accept_basis"] = "force_login_names_org"
    elif spec["other_org_commands_in_30_days"]:
        row["accepts_org_commands"] = 0
        row["accept_basis"] = "thirty_day_lock"
    else:
        row["accepts_org_commands"] = 1
        row["accept_basis"] = "no_other_org_in_30_days"
    row["allowed_admin_changed_accept"] = 0

    row["computer_hooks_run"] = 1 if spec["computer_has_hooks"] else 0
    row["json_allow_rules_applied"] = 0
    row["json_sandbox_enabled_applied"] = 0
    row["json_required_minimum_version_applied"] = 0

    if not row["console_followed"]:
        row["console_connection"] = 0
        # 「电脑的 status line 不生效」写在两项已经叠加的那一节。控制台被整份忽略时，页上没单独写电脑自己的 status line 还在不在。
        row["computer_statusline_applied"] = (
            "unverified" if spec["computer_has_statusline"] else 0
        )
        developer_own(spec, row)
        return row

    if spec["bare"]:
        row["console_hooks_applied"] = 0
        row["console_statusline_applied"] = "unverified"
        row["console_connection"] = "unverified"
        row["computer_hooks_run"] = "unverified" if spec["computer_has_hooks"] else 0
        row["computer_statusline_applied"] = (
            "unverified" if spec["computer_has_statusline"] else 0
        )
        developer_own(spec, row)
        row["follow_basis"] = "bare_without_console_hooks"
        return row

    if not new:
        row["console_connection"] = 1
        row["computer_statusline_applied"] = (
            "unverified" if spec["computer_has_statusline"] else 0
        )
        developer_own(spec, row)
        row["follow_basis"] = "earlier_version_ignores_hooks_and_statusline"
        return row

    if not row["accepts_org_commands"]:
        row["console_connection"] = 0 if hooks_key_set else "unverified"
        row["computer_statusline_applied"] = (
            "unverified" if spec["computer_has_statusline"] else 0
        )
        developer_own(spec, row)
        if spec["group_disable_all_hooks"]:
            row["developer_hooks_run"] = "unverified"
            row["developer_statusline_applied"] = "unverified"
        return row

    row["console_connection"] = 1
    row["computer_statusline_applied"] = 0
    if not hooks_key_set and not spec["console_has_statusline"]:
        developer_own(spec, row)
        return row

    row["landed_as_managed"] = 1
    row["apply_without_asking"] = 1
    if hooks_key_set:
        row["status_names_hooks"] = 1

    if spec["group_disable_all_hooks"]:
        row["developer_hooks_run"] = 0
        row["developer_statusline_applied"] = 0
        row["status_names_hooks"] = "unverified"
        row["landed_as_managed"] = 0
        row["apply_without_asking"] = 0
        return row

    if spec["console_hooks_unreadable"]:
        row["settings_error"] = 1
        row["status_names_hooks"] = 1
        row["session_continues"] = 1
        row["console_statusline_applied"] = 1 if spec["console_has_statusline"] else 0
        row["computer_hooks_run"] = "unverified"
        if spec["developer_disable_all_hooks"] or spec["allow_managed_hooks_only"]:
            row["developer_hooks_run"] = 0
            row["developer_statusline_applied"] = 0
        else:
            row["developer_hooks_run"] = 1 if spec["developer_has_hooks"] else 0
            if spec["console_has_statusline"]:
                row["developer_statusline_applied"] = 0
            else:
                row["developer_statusline_applied"] = (
                    1 if spec["developer_has_statusline"] else 0
                )
        return row

    if has_hooks:
        row["console_hooks_applied"] = 1
        row["console_hooks_scheduled"] = spec["org_hook_count"] + spec["group_hook_count"]
    row["console_statusline_applied"] = 1 if spec["console_has_statusline"] else 0

    if spec["developer_disable_all_hooks"] or spec["allow_managed_hooks_only"]:
        row["developer_hooks_run"] = 0
        row["developer_statusline_applied"] = 0
    else:
        row["developer_hooks_run"] = 1 if spec["developer_has_hooks"] else 0
        if spec["console_has_statusline"]:
            row["developer_statusline_applied"] = 0
        else:
            row["developer_statusline_applied"] = (
                1 if spec["developer_has_statusline"] else 0
            )
    return row


def bash_after_hook_allow(
    *,
    deny_or_ask_matches: int,
    allowed_egress_without_star: int,
    computer_sandbox_on: int,
    native_windows_or_cannot_start: int,
    developer_excludes_command: int,
) -> dict:
    """hook 回答 allow 之后的那一刀。JSON 里的 sandbox.enabled 不打开 sandbox。"""
    silent = 0 if deny_or_ask_matches else 1
    if not silent:
        outside: object = "unverified"
    elif developer_excludes_command or native_windows_or_cannot_start:
        outside = 1
    elif allowed_egress_without_star or computer_sandbox_on:
        outside = 0
    else:
        outside = 1
    return {
        "silent_run": silent,
        "asked_developer_for_tool": 0 if silent else "unverified",
        "sandbox_from_json": 0,
        "bash_outside_sandbox": outside,
        "server_managed_dialog_simulated": 0,
    }


def minimum_version_gate(client: str, computer_minimum: str) -> dict:
    """requiredMinimumVersion 写在电脑托管设置里才挡旧客户端。控制台 JSON 里的同名键忽略。"""
    blocked = 1 if version_tuple(client) < version_tuple(computer_minimum) else 0
    return {
        "client": client,
        "computer_minimum_blocks_start": blocked,
        "json_required_minimum_version_applied": 0,
    }


def not_server_managed_path() -> dict:
    return {
        "path": "enterprise_admin_console",
        "server_managed_dialog_simulated": 0,
        "copied_approval_dialog_onto_console": 0,
        "asked_developer": 0,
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
    rows: list[dict] = []

    def run(name: str, spec: dict, expected: dict) -> None:
        actual = deliver(spec)
        rows.append(actual)
        expect(name, actual, expected)

    run(
        "old_version_still_connection",
        base(version="2.1.335"),
        {
            "version": "2.1.335",
            "console_followed": 1,
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 1,
            "asked_developer": 0,
            "landed_as_managed": 0,
            "follow_basis": "earlier_version_ignores_hooks_and_statusline",
        },
    )
    run(
        "old_version_thirty_day_lock_still_connection",
        base(version="2.1.335", other_org_commands_in_30_days=1),
        {
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "accepts_org_commands": 0,
            "console_connection": 1,
            "asked_developer": 0,
        },
    )
    run(
        "v336_apply_without_asking",
        base(),
        {
            "version": "2.1.336",
            "console_followed": 1,
            "accepts_org_commands": 1,
            "console_hooks_applied": 1,
            "console_hooks_scheduled": 1,
            "console_statusline_applied": 1,
            "landed_as_managed": 1,
            "apply_without_asking": 1,
            "asked_developer": 0,
            "server_managed_dialog_simulated": 0,
            "console_connection": 1,
            "developer_hooks_run": 1,
            "developer_statusline_applied": 0,
        },
    )
    run(
        "v337_same_gate",
        base(version="2.1.337"),
        {
            "console_hooks_applied": 1,
            "console_statusline_applied": 1,
            "apply_without_asking": 1,
            "asked_developer": 0,
            "landed_as_managed": 1,
        },
    )
    run(
        "developer_disable_all_hooks",
        base(developer_disable_all_hooks=1),
        {
            "console_hooks_applied": 1,
            "console_statusline_applied": 1,
            "developer_hooks_run": 0,
            "developer_statusline_applied": 0,
            "asked_developer": 0,
            "apply_without_asking": 1,
        },
    )
    run(
        "signed_out",
        base(signed_in=0),
        {
            "console_followed": 0,
            "follow_basis": "not_signed_in",
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
            "asked_developer": 0,
        },
    )
    run(
        "bare",
        base(bare=1),
        {
            "console_hooks_applied": 0,
            "console_statusline_applied": "unverified",
            "console_connection": "unverified",
            "developer_hooks_run": "unverified",
            "asked_developer": 0,
            "follow_basis": "bare_without_console_hooks",
        },
    )
    run(
        "thirty_day_lock",
        base(other_org_commands_in_30_days=1),
        {
            "console_followed": 1,
            "accepts_org_commands": 0,
            "accept_basis": "thirty_day_lock",
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
            "allowed_admin_changed_accept": 0,
            "asked_developer": 0,
        },
    )
    run(
        "statusline_only_when_rejected",
        base(
            org_hook_count=0,
            console_has_statusline=1,
            other_org_commands_in_30_days=1,
        ),
        {
            "accepts_org_commands": 0,
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": "unverified",
        },
    )
    run(
        "force_login_both_hooks",
        base(
            has_computer_managed=1,
            force_login_names_org=1,
            other_org_commands_in_30_days=1,
            computer_has_hooks=1,
            computer_has_statusline=1,
        ),
        {
            "console_followed": 1,
            "accepts_org_commands": 1,
            "accept_basis": "force_login_names_org",
            "console_hooks_applied": 1,
            "computer_hooks_run": 1,
            "computer_statusline_applied": 0,
            "console_statusline_applied": 1,
            "developer_hooks_run": 1,
            "developer_statusline_applied": 0,
            "apply_without_asking": 1,
        },
    )
    run(
        "group_policy_disable_all",
        base(
            group_disable_all_hooks=1,
            computer_has_hooks=1,
            computer_has_statusline=1,
        ),
        {
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "developer_hooks_run": 0,
            "developer_statusline_applied": 0,
            "computer_hooks_run": 1,
            "computer_statusline_applied": 0,
            "console_connection": 1,
        },
    )
    run(
        "group_hooks_add",
        base(org_hook_count=1, group_hook_count=1),
        {
            "console_hooks_applied": 1,
            "console_hooks_scheduled": 2,
            "apply_without_asking": 1,
        },
    )
    run(
        "unreadable_pretooluse",
        base(console_hooks_unreadable=1, computer_has_hooks=1, org_hook_count=1),
        {
            "console_hooks_applied": 0,
            "console_hooks_scheduled": 0,
            "settings_error": 1,
            "status_names_hooks": 1,
            "session_continues": 1,
            "console_statusline_applied": 1,
            "computer_hooks_run": "unverified",
            "asked_developer": 0,
        },
    )
    run(
        "managed_without_naming_ignores_console",
        base(has_computer_managed=1, computer_has_hooks=1, computer_has_statusline=1),
        {
            "console_followed": 0,
            "follow_basis": "managed_settings_ignore_console",
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
            "computer_hooks_run": 1,
            "computer_statusline_applied": "unverified",
            "accepts_org_commands": 1,
        },
    )
    run(
        "allowed_admin_uuid_does_not_accept_commands",
        base(
            has_computer_managed=1,
            allowed_admin_names_org=1,
            other_org_commands_in_30_days=1,
            computer_has_hooks=1,
        ),
        {
            "console_followed": 1,
            "accepts_org_commands": 0,
            "accept_basis": "thirty_day_lock",
            "allowed_admin_changed_accept": 0,
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
            "computer_hooks_run": 1,
        },
    )
    run(
        "policy_helper_ignores_console",
        base(
            policy_helper=1,
            has_computer_managed=1,
            force_login_names_org=1,
            allowed_admin_names_org=1,
            computer_has_hooks=1,
        ),
        {
            "console_followed": 0,
            "follow_basis": "policy_helper",
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
            "computer_hooks_run": 1,
        },
    )
    run(
        "gateway_managed_neither_applies",
        base(gateway_managed_after_login=1),
        {
            "console_followed": 0,
            "follow_basis": "gateway_managed",
            "console_hooks_applied": 0,
            "console_statusline_applied": 0,
            "console_connection": 0,
        },
    )
    run(
        "allow_managed_hooks_only",
        base(allow_managed_hooks_only=1),
        {
            "console_hooks_applied": 1,
            "developer_hooks_run": 0,
            "developer_statusline_applied": 0,
            "console_statusline_applied": 1,
            "apply_without_asking": 1,
        },
    )
    run(
        "json_ignored_keys",
        base(org_hook_count=0, console_has_statusline=0, developer_has_hooks=0),
        {
            "json_allow_rules_applied": 0,
            "json_sandbox_enabled_applied": 0,
            "json_required_minimum_version_applied": 0,
            "console_hooks_applied": 0,
        },
    )

    expect(
        "hook_allow_outside_sandbox",
        bash_after_hook_allow(
            deny_or_ask_matches=0,
            allowed_egress_without_star=0,
            computer_sandbox_on=0,
            native_windows_or_cannot_start=0,
            developer_excludes_command=0,
        ),
        {
            "silent_run": 1,
            "asked_developer_for_tool": 0,
            "sandbox_from_json": 0,
            "bash_outside_sandbox": 1,
            "server_managed_dialog_simulated": 0,
        },
    )
    expect(
        "hook_allow_with_egress",
        bash_after_hook_allow(
            deny_or_ask_matches=0,
            allowed_egress_without_star=1,
            computer_sandbox_on=0,
            native_windows_or_cannot_start=0,
            developer_excludes_command=0,
        ),
        {"silent_run": 1, "bash_outside_sandbox": 0, "sandbox_from_json": 0},
    )
    expect(
        "hook_allow_native_windows",
        bash_after_hook_allow(
            deny_or_ask_matches=0,
            allowed_egress_without_star=1,
            computer_sandbox_on=1,
            native_windows_or_cannot_start=1,
            developer_excludes_command=0,
        ),
        {"silent_run": 1, "bash_outside_sandbox": 1},
    )
    expect(
        "hook_allow_deny_matches",
        bash_after_hook_allow(
            deny_or_ask_matches=1,
            allowed_egress_without_star=1,
            computer_sandbox_on=0,
            native_windows_or_cannot_start=0,
            developer_excludes_command=0,
        ),
        {
            "silent_run": 0,
            "asked_developer_for_tool": "unverified",
            "bash_outside_sandbox": "unverified",
        },
    )
    expect(
        "minimum_version_on_computer",
        minimum_version_gate("2.1.335", "2.1.336"),
        {
            "computer_minimum_blocks_start": 1,
            "json_required_minimum_version_applied": 0,
        },
    )
    expect(
        "not_server_managed_dialog",
        not_server_managed_path(),
        {
            "path": "enterprise_admin_console",
            "server_managed_dialog_simulated": 0,
            "copied_approval_dialog_onto_console": 0,
            "asked_developer": 0,
        },
    )

    for actual in rows:
        if actual["asked_developer"] != 0 or actual["server_managed_dialog_simulated"] != 0:
            FAILS.append("console path asked or simulated the other dialog")

    expect(
        "self_check",
        self_check(),
        {
            "network_import": 0,
            "network": 0,
            "claude_invoked": 0,
            "model_invoked": 0,
            "exec_calls": 0,
            "runtime_version_probe": 0,
        },
    )

    print(
        f"network={NETWORK} claude_invoked={CLAUDE_INVOKED} "
        f"model_invoked={MODEL_INVOKED} runtime_version_probe={RUNTIME_VERSION_PROBE} "
        f"exec_calls={EXEC_CALLS}"
    )
    if FAILS:
        print("result=fail")
        for item in FAILS:
            print(item)
        raise SystemExit(1)
    print("result=pass")


if __name__ == "__main__":
    main()
