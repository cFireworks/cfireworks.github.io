#!/usr/bin/env python3
"""本地夹具：托管 PostToolUse 改写失败时，Claude 会收到错误。

按 2026-12-02 08:28:17–08:28:18（Asia/Shanghai）打开的页面：
- hooks.md（301809 字节）：PostToolUse 到 PostToolBatch 这一节 12674 字节。
  内置工具对不上输出形状就忽略，原文照旧。MCP 不做这层校验。
  Cowork 云会话对 AskUserQuestion、ExitPlanMode 等忽略改写。
  主会话里，托管设置的 PostToolUse 在某些失败调用之后也会跑。
- changelog.md（1522687 字节），页首 2.1.334（December 1, 2026）
  Changed：托管 PostToolUse，工具用不了这份 rewrite 时 Claude 收到错误；
  要留下改写，交回该工具自己的输出形状。
- managed-settings.md（66302 字节）：托管是组织下发的策略，盖过用户、项目、本地。
- hooks-guide.md（67396 字节）、cli-reference.md（53325 字节）、llms.txt（53591 字节）
  只核对了还在。指南里没有 updatedToolOutput。

GitHub releases/latest 与 tag v2.1.334 同一轮：published_at 2026-12-01T22:12:28Z。
不是 draft，也不是 prerelease。

这是按官方页和 2.1.334 changelog 做的本地模拟，不是 Claude Code 运行时。
不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。
错误说明是夹具自拟的，不是运行时原文。
不演示「报错后原文一定消失或一定还在」。
不演示「托管 MCP 也会因形状报错」。
对照分支按参考页模拟内置工具的静默退回，不把它标成 2.1.334 已核实改了非托管路径。
"""

from __future__ import annotations

from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0

BASH_FIELDS = ("stdout", "stderr", "interrupted", "isImage")
ORIGINAL_BASH = {
    "stdout": "AKIA_EXAMPLE_NOT_REAL\n",
    "stderr": "",
    "interrupted": False,
    "isImage": False,
}
REDACTED_BASH = {
    "stdout": "[redacted]",
    "stderr": "",
    "interrupted": False,
    "isImage": False,
}
STRING_REWRITE = "[redacted]"
# 夹具自拟。changelog 没给错误原文。
FIXTURE_ERROR = "fixture: this tool can't use this rewrite"
MCP_ORIGINAL = "token=EXAMPLE_NOT_REAL"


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


def bash_shape(value: object) -> bool:
    """官方 Bash 例子的四个字段。缺字段会不会被丢掉，参考页没写，这里不判。"""
    if not isinstance(value, dict):
        return False
    if set(value) != set(BASH_FIELDS):
        return False
    return (
        isinstance(value["stdout"], str)
        and isinstance(value["stderr"], str)
        and isinstance(value["interrupted"], bool)
        and isinstance(value["isImage"], bool)
    )


def managed_bash(rewrite: object) -> dict:
    """changelog 2.1.334 只点了 managed PostToolUse。"""
    if bash_shape(rewrite):
        return {
            "source": "managed",
            "tool": "Bash",
            "shape_ok": 1,
            "rewrite_kept": 1,
            "model_view": "replacement",
            "claude_error": 0,
            "silent_fallback": 0,
            "error_is_runtime_wording": 0,
            "original_in_context": "unverified",
            "error_replaces_original": "unverified",
            "basis": "changelog_2.1.334_and_reference",
        }
    return {
        "source": "managed",
        "tool": "Bash",
        "shape_ok": 0,
        "rewrite_kept": 0,
        "model_view": "unverified",
        "claude_error": 1,
        "error_text": FIXTURE_ERROR,
        "silent_fallback": 0,
        "error_is_runtime_wording": 0,
        "original_in_context": "unverified",
        "error_replaces_original": "unverified",
        "basis": "changelog_2.1.334",
    }


def reference_builtin(rewrite: object) -> dict:
    """参考页对内置工具的句子。不是 2.1.334 对非托管路径的核实。"""
    if bash_shape(rewrite):
        return {
            "source": "reference_builtin",
            "tool": "Bash",
            "shape_ok": 1,
            "rewrite_kept": 1,
            "model_view": "replacement",
            "claude_error": 0,
            "silent_fallback": 0,
            "basis": "hooks_reference",
            "runtime_after_2_1_334": "unverified",
        }
    return {
        "source": "reference_builtin",
        "tool": "Bash",
        "shape_ok": 0,
        "rewrite_kept": 0,
        "model_view": "original",
        "claude_error": 0,
        "silent_fallback": 1,
        "basis": "hooks_reference",
        "runtime_after_2_1_334": "unverified",
    }


def mcp_reference(rewrite: object) -> dict:
    """参考页：MCP 不做这层 schema 校验。不按托管 / 非托管拆开。"""
    return {
        "source": "reference_mcp",
        "tool": "MCP",
        "schema_checked": 0,
        "rewrite_type": type(rewrite).__name__,
        "rewrite_kept": 1,
        "model_view": "replacement",
        "claude_error": 0,
        "managed_split": "unverified",
        "basis": "hooks_reference",
    }


def managed_mcp_unverified() -> dict:
    """不演示托管 MCP 因形状报错，也不演示它一定留下。"""
    return {
        "simulated": 0,
        "shape_error": "unverified",
        "rewrite_kept": "unverified",
        "claude_error": "unverified",
    }


def cowork_reference() -> dict:
    """参考页仍写忽略。不把 changelog 的 can't use a rewrite 自动等同于这一条。"""
    return {
        "tools": "AskUserQuestion,ExitPlanMode",
        "reference_ignores_rewrite": 1,
        "model_view": "original",
        "managed_error": "unverified",
        "equated_with_cant_use_rewrite": 0,
        "basis": "hooks_reference",
    }


def failed_call() -> dict:
    """「某些失败调用之后也会跑」是参考页已有的句子，不是 2.1.334 新加的。"""
    return {
        "managed_runs_after_some_failures": 1,
        "sentence_new_in_2_1_334": 0,
        "tool_response_is_error_string": 1,
        "updated_tool_output_replaces_error": "unverified",
        "simulated_replacement": 0,
    }


def classifier_note() -> dict:
    """参考页：改写被拒绝则丢掉笔记。这条失败算不算拒绝，页上没合成。"""
    return {
        "reference_drops_note_if_rejected": 1,
        "managed_shape_error_counts_as_rejected": "unverified",
        "simulated_drop": 0,
    }


def other_sources() -> dict:
    """changelog 只写了 managed。其余来源不自动套上报错。"""
    return {
        "changelog_names": "managed",
        "user": "unverified",
        "project": "unverified",
        "local": "unverified",
        "plugin": "unverified",
        "skill": "unverified",
    }


def missing_field() -> dict:
    """官方例子给了四个字段。少一个会不会被丢掉，今天仍没写。"""
    return {"simulated": 0, "missing_field_ignored": "unverified"}


def versions() -> dict:
    return {
        "page_head": "2.1.334",
        "changelog_date": "December 1, 2026",
        "published_at": "2026-12-01T22:12:28Z",
        "draft": 0,
        "prerelease": 0,
        "field_added_in_2_1_334": 0,
        "field_named_in_2_1_334_section": 0,
        "all_tools_replace_since": "2.1.121",
        "managed_error_since": "2.1.334",
        "runtime_version_probe": 0,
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
    }


def main() -> None:
    expect(
        "bash_managed_object",
        managed_bash(REDACTED_BASH),
        {
            "source": "managed",
            "tool": "Bash",
            "shape_ok": 1,
            "rewrite_kept": 1,
            "model_view": "replacement",
            "claude_error": 0,
            "silent_fallback": 0,
            "basis": "changelog_2.1.334_and_reference",
        },
    )
    expect(
        "bash_managed_string",
        managed_bash(STRING_REWRITE),
        {
            "source": "managed",
            "tool": "Bash",
            "shape_ok": 0,
            "rewrite_kept": 0,
            "model_view": "unverified",
            "claude_error": 1,
            "error_text": FIXTURE_ERROR,
            "silent_fallback": 0,
            "error_is_runtime_wording": 0,
            "original_in_context": "unverified",
            "error_replaces_original": "unverified",
            "basis": "changelog_2.1.334",
        },
    )
    expect(
        "bash_reference_string",
        reference_builtin(STRING_REWRITE),
        {
            "source": "reference_builtin",
            "tool": "Bash",
            "shape_ok": 0,
            "rewrite_kept": 0,
            "model_view": "original",
            "claude_error": 0,
            "silent_fallback": 1,
            "basis": "hooks_reference",
            "runtime_after_2_1_334": "unverified",
        },
    )
    expect(
        "bash_reference_object",
        reference_builtin(REDACTED_BASH),
        {
            "source": "reference_builtin",
            "tool": "Bash",
            "shape_ok": 1,
            "rewrite_kept": 1,
            "model_view": "replacement",
            "claude_error": 0,
            "silent_fallback": 0,
            "basis": "hooks_reference",
            "runtime_after_2_1_334": "unverified",
        },
    )
    expect(
        "mcp_reference_string",
        mcp_reference(STRING_REWRITE),
        {
            "source": "reference_mcp",
            "tool": "MCP",
            "schema_checked": 0,
            "rewrite_type": "str",
            "rewrite_kept": 1,
            "model_view": "replacement",
            "claude_error": 0,
            "managed_split": "unverified",
            "basis": "hooks_reference",
        },
    )
    expect(
        "managed_mcp_string",
        managed_mcp_unverified(),
        {
            "simulated": 0,
            "shape_error": "unverified",
            "rewrite_kept": "unverified",
            "claude_error": "unverified",
        },
    )
    expect(
        "cowork_reference_ignore",
        cowork_reference(),
        {
            "tools": "AskUserQuestion,ExitPlanMode",
            "reference_ignores_rewrite": 1,
            "model_view": "original",
            "managed_error": "unverified",
            "equated_with_cant_use_rewrite": 0,
            "basis": "hooks_reference",
        },
    )
    expect(
        "failed_call_managed",
        failed_call(),
        {
            "managed_runs_after_some_failures": 1,
            "sentence_new_in_2_1_334": 0,
            "tool_response_is_error_string": 1,
            "updated_tool_output_replaces_error": "unverified",
            "simulated_replacement": 0,
        },
    )
    expect(
        "classifier_note",
        classifier_note(),
        {
            "reference_drops_note_if_rejected": 1,
            "managed_shape_error_counts_as_rejected": "unverified",
            "simulated_drop": 0,
        },
    )
    expect(
        "other_sources",
        other_sources(),
        {
            "changelog_names": "managed",
            "user": "unverified",
            "project": "unverified",
            "local": "unverified",
            "plugin": "unverified",
            "skill": "unverified",
        },
    )
    expect(
        "missing_field",
        missing_field(),
        {"simulated": 0, "missing_field_ignored": "unverified"},
    )
    expect(
        "versions",
        versions(),
        {
            "page_head": "2.1.334",
            "changelog_date": "December 1, 2026",
            "published_at": "2026-12-01T22:12:28Z",
            "draft": 0,
            "prerelease": 0,
            "field_added_in_2_1_334": 0,
            "field_named_in_2_1_334_section": 0,
            "all_tools_replace_since": "2.1.121",
            "managed_error_since": "2.1.334",
            "runtime_version_probe": 0,
        },
    )
    expect(
        "original_not_asserted",
        {
            "original_stdout": ORIGINAL_BASH["stdout"].strip(),
            "mcp_original_used_as_model_view": 0,
            "secret_left_context_asserted": 0,
        },
        {
            "original_stdout": "AKIA_EXAMPLE_NOT_REAL",
            "mcp_original_used_as_model_view": 0,
            "secret_left_context_asserted": 0,
        },
    )
    # MCP 原文只留在夹具里，不拿它断言「报错后密钥离开上下文」。
    assert MCP_ORIGINAL.startswith("token=")
    expect(
        "self_check",
        self_check(),
        {
            "network_import": 0,
            "network": 0,
            "claude_invoked": 0,
            "model_invoked": 0,
            "exec_calls": 0,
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
