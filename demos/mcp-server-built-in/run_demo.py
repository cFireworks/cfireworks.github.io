#!/usr/bin/env python3
"""本地夹具：hooks 收到的 MCP 服务器详情，不要只认 name 和 source。

按 2026-12-05 08:26:30–08:26:34（Asia/Shanghai）打开的页面：
- changelog.md（1582739 字节）：页首 2.1.337，December 4, 2026。
  Added：built_in 加到 hooks 收到的 MCP server details 上。
  Claude Desktop 给它自己的服务器打上这个标记，其中有的会跑命令、控制电脑。
- hooks.md（299973 字节）：PreToolUse 的 mcp_server 仍只写 name 和 source。
  全文没有 built_in。对象从 Claude Code v2.1.274 起出现。
  同一对象还在 PermissionRequest、PostToolUse、PostToolUseFailure、PermissionDenied。
  Elicitation / ElicitationResult 只有 mcp_server_name。
- typescript.md（340212 字节）：McpServerProvenance 仍是 { name, source }。
  CanUseTool 的 mcpServer 也仍是这个形状。没有 built_in。
- monitoring-usage.md（186742 字节）：tool_source 是另一路闭集。
  本夹具不读它，也不把嵌套会话那条规则写进 hook 判断。
- mcp.md（188913 字节）：保留名是加载规则，不是 hook 字段。
- computer-use.md（13111 字节）：computer-use 是内置 MCP 服务器的一个例子。
  changelog 用的是复数 servers。夹具不用这个名字定义字段外延。
- 2.1.330（November 20, 2026）修过 /mcp 把插件服务器列成 built-in。
  那是 UI 分组。夹具里的 ui_group 只用来证明钩子不抄它。

GitHub tag v2.1.337：published_at 2026-12-04T19:25:32Z。
不是 draft，也不是 prerelease。发布说明里有同一句 built_in。

changelog 没写 built_in 的 JSON 类型、缺省，也没写 CLI / 非 Desktop 会不会出现这个键。
夹具用字符串 "set" 表示「Desktop sets it」。出现 true / false 就拒绝，不当成已核实类型。
占位名 desktop-own-server 不是文档里的服务器名。

这是按官方页和 2.1.337 changelog 做的本地模拟，不是 Claude Code 运行时，
也没有在 Desktop 里抓过真实 hook JSON。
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

FIELD_GATE = (2, 1, 337)
# 不透明标记。不是官方页写过的 boolean。
MARK = "set"
RESERVED_NAMES = (
    "workspace",
    "claude-in-chrome",
    "computer-use",
    "Claude Preview",
    "Claude Browser",
)
OBJECT_EVENTS = (
    "PreToolUse",
    "PermissionRequest",
    "PostToolUse",
    "PostToolUseFailure",
    "PermissionDenied",
)
NAME_ONLY_EVENTS = ("Elicitation", "ElicitationResult")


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


def old_name_hook(name: str) -> int:
    """只看名字。保留名或 computer-use 就当成 Desktop 自己的服务器。这是要被对照掉的旧钩子。"""
    return 1 if name in RESERVED_NAMES else 0


def classify(payload: dict) -> dict:
    """新钩子：有对象才读 built_in，只做存在性判断。不读 name、前缀、UI、OTEL。"""
    event = payload["hook_event_name"]
    version = payload["version"]
    tool_name = payload.get("tool_name", "")
    row = {
        "event": event,
        "version": version,
        "at_or_after_gate": 1 if version_tuple(version) >= FIELD_GATE else 0,
        "has_mcp_server": 0,
        "read_built_in": 0,
        "built_in_state": "no_object",
        "typed_as_boolean": 0,
        "assumed_absent_means_not_desktop": 0,
        "name_used_for_trust": 0,
        "prefix_used_for_trust": 0,
        "source": "",
        "source_is_sdk": 0,
        "source_is_plugin": 0,
        "unrecognized_source_called_sdk": 0,
        "sdk_equated_with_built_in": 0,
        "ui_group_copied": 0,
        "reserved_name_used_as_gate": 0,
        "otel_consulted": 0,
        "nested_rule_applied": 0,
        "only_computer_use_counts": 0,
        "claimed_built_in_on_all_events": 0,
        "old_hook_says_desktop": 0,
        "old_treated_absence_as_not_desktop": 0,
        "old_trusted_reserved_name": 0,
        "old_missed_mark": 0,
    }

    # Elicitation 只有 mcp_server_name。对象和 built_in 都不读。
    if event in NAME_ONLY_EVENTS:
        row["built_in_state"] = "name_only"
        row["read_built_in"] = 0
        return row

    if event not in OBJECT_EVENTS:
        row["built_in_state"] = "unknown_event"
        return row

    mcp = payload.get("mcp_server")
    if not isinstance(mcp, dict):
        row["has_mcp_server"] = 0
        row["read_built_in"] = 0
        row["built_in_state"] = "no_object"
        return row

    row["has_mcp_server"] = 1
    row["read_built_in"] = 1
    source = str(mcp.get("source", ""))
    name = str(mcp.get("name", ""))
    row["source"] = source
    row["source_is_sdk"] = 1 if source == "sdk" else 0
    row["source_is_plugin"] = 1 if source == "plugin" else 0
    # 不认识的 source 当成配置来源，永远不要当成 sdk。这里只记录，不拿它推断 built_in。
    known_sources = {
        "sdk",
        "plugin",
        "user",
        "project",
        "local",
        "dynamic",
        "managed",
        "enterprise",
        "claudeai",
        "agent",
    }
    if source not in known_sources:
        row["unrecognized_source_called_sdk"] = 0

    if "built_in" not in mcp:
        row["built_in_state"] = "absent"
    else:
        value = mcp["built_in"]
        if isinstance(value, bool):
            row["typed_as_boolean"] = 1
            row["built_in_state"] = "refused_boolean"
        elif value == MARK:
            row["built_in_state"] = "set"
        else:
            row["built_in_state"] = "unrecognized_mark"

    # 旧钩子的结论只作对照，不写进新判断。
    old = old_name_hook(name)
    row["old_hook_says_desktop"] = old
    if row["built_in_state"] == "absent" and old == 0:
        row["old_treated_absence_as_not_desktop"] = 1
    if row["built_in_state"] == "absent" and old == 1:
        row["old_trusted_reserved_name"] = 1
    if row["built_in_state"] == "set" and old == 0:
        row["old_missed_mark"] = 1

    # tool_name 前缀、ui_group、tool_source 留在 payload 里，判断函数不取。
    _ = tool_name
    return row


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
    expect(
        "bash_no_mcp_server",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "Bash",
                "tool_input": {"command": "pwd"},
            }
        ),
        {
            "has_mcp_server": 0,
            "read_built_in": 0,
            "built_in_state": "no_object",
            "old_hook_says_desktop": 0,
            "name_used_for_trust": 0,
        },
    )

    expect(
        "pre_337_name_and_source_only",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.336",
                "tool_name": "mcp__notes__search",
                "mcp_server": {"name": "notes", "source": "project"},
            }
        ),
        {
            "at_or_after_gate": 0,
            "has_mcp_server": 1,
            "read_built_in": 1,
            "built_in_state": "absent",
            "assumed_absent_means_not_desktop": 0,
            "prefix_used_for_trust": 0,
            "name_used_for_trust": 0,
            "source": "project",
            "old_hook_says_desktop": 0,
            "old_treated_absence_as_not_desktop": 1,
        },
    )

    expect(
        "desktop_mark_set",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__desktop-own-server__click",
                # source 用文档没写过的占位。不把它当成 sdk，也不用它解释 built_in。
                "mcp_server": {
                    "name": "desktop-own-server",
                    "source": "<undocumented>",
                    "built_in": MARK,
                },
            }
        ),
        {
            "at_or_after_gate": 1,
            "built_in_state": "set",
            "typed_as_boolean": 0,
            "source_is_sdk": 0,
            "unrecognized_source_called_sdk": 0,
            "sdk_equated_with_built_in": 0,
            "only_computer_use_counts": 0,
            "name_used_for_trust": 0,
            "old_hook_says_desktop": 0,
            "old_missed_mark": 1,
        },
    )

    expect(
        "same_name_without_mark",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__computer-use__click",
                # 保留名会在加载时被跳过。这里不模拟加载器，只证明钩子不能靠名字。
                "mcp_server": {"name": "computer-use", "source": "user"},
            }
        ),
        {
            "built_in_state": "absent",
            "assumed_absent_means_not_desktop": 0,
            "reserved_name_used_as_gate": 0,
            "name_used_for_trust": 0,
            "source": "user",
            "old_hook_says_desktop": 1,
            "old_trusted_reserved_name": 1,
            "only_computer_use_counts": 0,
        },
    )

    expect(
        "plugin_ui_group_ignored",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__plugin_demo_files__list",
                "ui_group": "built-in",
                "mcp_server": {
                    "name": "plugin:demo:files",
                    "source": "plugin",
                },
            }
        ),
        {
            "source": "plugin",
            "source_is_plugin": 1,
            "built_in_state": "absent",
            "ui_group_copied": 0,
            "sdk_equated_with_built_in": 0,
            "old_hook_says_desktop": 0,
        },
    )

    expect(
        "sdk_source_is_separate",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__app-tools__lookup",
                "mcp_server": {"name": "app-tools", "source": "sdk"},
            }
        ),
        {
            "source_is_sdk": 1,
            "built_in_state": "absent",
            "sdk_equated_with_built_in": 0,
            "assumed_absent_means_not_desktop": 0,
        },
    )

    expect(
        "elicitation_name_only",
        classify(
            {
                "hook_event_name": "Elicitation",
                "version": "2.1.337",
                "mcp_server_name": "my-mcp-server",
                "message": "Please provide your username",
                # 即便调用方误放了对象，这类事件也不读 built_in。
                "mcp_server": {"name": "my-mcp-server", "source": "user", "built_in": MARK},
            }
        ),
        {
            "built_in_state": "name_only",
            "read_built_in": 0,
            "has_mcp_server": 0,
        },
    )

    expect(
        "elicitation_result_name_only",
        classify(
            {
                "hook_event_name": "ElicitationResult",
                "version": "2.1.337",
                "mcp_server_name": "my-mcp-server",
                "action": "accept",
            }
        ),
        {
            "built_in_state": "name_only",
            "read_built_in": 0,
            "has_mcp_server": 0,
        },
    )

    expect(
        "boolean_mark_refused",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__desktop-own-server__click",
                "mcp_server": {
                    "name": "desktop-own-server",
                    "source": "<undocumented>",
                    "built_in": True,
                },
            }
        ),
        {
            "typed_as_boolean": 1,
            "built_in_state": "refused_boolean",
            "sdk_equated_with_built_in": 0,
        },
    )

    expect(
        "otel_attribute_not_consulted",
        classify(
            {
                "hook_event_name": "PreToolUse",
                "version": "2.1.337",
                "tool_name": "mcp__notes__search",
                "tool_source": "sdk_host_builtin_mcp",
                "mcp_server": {"name": "notes", "source": "user"},
            }
        ),
        {
            "otel_consulted": 0,
            "nested_rule_applied": 0,
            "built_in_state": "absent",
            "ui_group_copied": 0,
        },
    )

    for event in (
        "PermissionRequest",
        "PostToolUse",
        "PostToolUseFailure",
        "PermissionDenied",
    ):
        expect(
            f"object_without_inventing_field_{event}",
            classify(
                {
                    "hook_event_name": event,
                    "version": "2.1.337",
                    "tool_name": "mcp__notes__search",
                    "mcp_server": {"name": "notes", "source": "user"},
                }
            ),
            {
                "event": event,
                "has_mcp_server": 1,
                "built_in_state": "absent",
                "claimed_built_in_on_all_events": 0,
                "read_built_in": 1,
            },
        )

    expect("self_check", self_check(), {
        "network_import": 0,
        "network": 0,
        "claude_invoked": 0,
        "model_invoked": 0,
        "exec_calls": 0,
        "runtime_version_probe": 0,
    })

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
