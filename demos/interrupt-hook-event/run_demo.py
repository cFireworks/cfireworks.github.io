#!/usr/bin/env python3
"""本地夹具：一轮被打断时听 Interrupt，收尾不要只挂在 Stop。

按 2026-12-03 08:30:58（Asia/Shanghai）打开的页面：
- hooks.md（300596 字节）：三种节奏没有 Interrupt。事件表止于 SessionEnd。
  Stop：用户中断不跑；API 错误走 StopFailure。
  Exit code 2 表没有 Interrupt 行。
  SessionEnd 的 reason 仍是 clear / resume / logout / prompt_input_exit / other，
  另有已删除的 bypass_permissions_disabled。没有 interrupted，也没有 completed。
- hooks-guide.md（67389 字节）：事件表同样止于 SessionEnd。
  全文没有事件名 Interrupt。仍写 Stop hooks don't fire on user interrupts。
- changelog.md（1539925 字节）：页首 2.1.335，December 3, 2026。
  Added：Interrupt 在一轮被打断时开火，并说明是 person、another session 还是 system。
- cli-reference.md（53063 字节）、llms.txt（53423 字节）：没有这只钩子事件的名字。

GitHub tag v2.1.335：published_at 2026-12-03T00:17:36Z。
不是 draft，也不是 prerelease。发布说明里有同一句 Interrupt。

这是按官方页和 2.1.335 changelog 做的本地模拟，不是 Claude Code 运行时。
三种来源的键名 fixture_stopped_by 是夹具自己的标签，不是运行时 schema。
不演示「Interrupt 的 exit 2 撤销了中断」。
不演示「system 中断一定等于或不等于 StopFailure」。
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

# 夹具标签。changelog 没有给出输入字段名。
LABEL = "fixture_stopped_by"
OFFICIAL_LOOKING = {
    "reason",
    "source",
    "via",
    "isAborted",
    "interrupted_by",
    "is_interrupt",
}
SESSION_END_REASONS = (
    "clear",
    "resume",
    "logout",
    "prompt_input_exit",
    "other",
)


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


def interrupt_payload(label: str) -> dict:
    """只放夹具标签。不抄 Stop、SessionEnd 或 mod session.stop 的字段名。"""
    return {LABEL: label}


def banned_official_keys(payload: dict) -> int:
    return 1 if OFFICIAL_LOOKING.intersection(payload) else 0


def finished() -> dict:
    """主代理正常说完。参考页：走 Stop。changelog：Interrupt 在被打断时才开火。"""
    return {
        "version": "2.1.335",
        "kind": "agent_finished",
        "stop_scheduled": 1,
        "interrupt_scheduled": 0,
        "stop_failure_scheduled": 0,
        "session_end_scheduled": 0,
        "exit2_can_continue": 1,
        "exit2_basis": "hooks_reference_exit_code_2",
        "basis": "hooks_reference_stop",
    }


def user_interrupt(version: str) -> dict:
    """用户中断不调度 Stop。Interrupt 只在夹具的 2.1.335 上调度。"""
    available = 1 if version == "2.1.335" else 0
    payload = interrupt_payload("person") if available else {}
    return {
        "version": version,
        "kind": "user_interrupt",
        "stop_scheduled": 0,
        "basis_stop": "hooks_reference_user_interrupt",
        "interrupt_available": available,
        "interrupt_scheduled": available,
        "fixture_stopped_by": payload.get(LABEL, ""),
        "label_key": LABEL if available else "",
        "label_is_official_field": 0,
        "banned_official_keys": banned_official_keys(payload),
        "stop_failure_simulated": 0,
        "stop_failure_alongside": "unverified",
        "session_end_simulated": 0,
        "session_end_alongside": "unverified",
        "key_esc": "unverified",
        "key_ctrl_c": "unverified",
        "key_ctrl_enter": "unverified",
        "cancel_running_tool": "unverified",
        "exit2_undo_simulated": 0,
        "exit2_can_undo": "unverified",
        "unknown_event_warning": "unverified" if not available else "n/a",
        "warning_text_copied_from_preskill": 0,
    }


def other_source(label: str) -> dict:
    """another session / system。来源可区分。其它事件是否叠放，不模拟。"""
    if label not in ("another_session", "system"):
        raise ValueError(label)
    payload = interrupt_payload(label)
    row = {
        "version": "2.1.335",
        "interrupt_scheduled": 1,
        "fixture_stopped_by": payload[LABEL],
        "label_key": LABEL,
        "label_is_official_field": 0,
        "banned_official_keys": banned_official_keys(payload),
        "stop_scheduled": "unverified",
        "stop_simulated": 0,
        "stop_failure_scheduled": "unverified",
        "stop_failure_simulated": 0,
        "session_end_scheduled": "unverified",
        "session_end_simulated": 0,
        "exit2_undo_simulated": 0,
        "exit2_can_undo": "unverified",
    }
    if label == "another_session":
        row.update(
            {
                "means_remote_control": "unverified",
                "means_cloud_session": "unverified",
                "means_teammate_session": "unverified",
                "means_sdk_host": "unverified",
            }
        )
    else:
        row.update(
            {
                "includes_api_timeout": "unverified",
                "includes_compact": "unverified",
                "includes_host_disconnect": "unverified",
                "includes_background_expiry": "unverified",
                "equals_stopfailure": "unverified",
            }
        )
    return row


def api_error() -> dict:
    """API 错误走 StopFailure，不走 Stop。不把它画成 Interrupt。"""
    return {
        "kind": "api_error",
        "stop_scheduled": 0,
        "stop_failure_scheduled": 1,
        "interrupt_simulated": 0,
        "interrupt_scheduled": "unverified",
        "equals_system_interrupt": "unverified",
        "basis": "hooks_reference_stopfailure",
    }


def session_exit() -> dict:
    """会话退出走 SessionEnd。reason 用表里已有的 prompt_input_exit。"""
    reason = "prompt_input_exit"
    return {
        "kind": "session_end",
        "session_end_scheduled": 1,
        "reason": reason,
        "reason_in_table": 1 if reason in SESSION_END_REASONS else 0,
        "interrupt_simulated": 0,
        "drawn_as_interrupt": 0,
        "also_interrupts_open_turn": "unverified",
        "has_interrupted_reason": 1 if "interrupted" in SESSION_END_REASONS else 0,
        "has_completed_reason": 1 if "completed" in SESSION_END_REASONS else 0,
        "basis": "hooks_reference_sessionend",
    }


def exit2_on_interrupt() -> dict:
    """Exit code 2 表没有 Interrupt。不把 Stop 的续轮抄过来。"""
    return {
        "exit2_row_in_reference": 0,
        "exit2_undo_simulated": 0,
        "exit2_can_undo": "unverified",
        "decision_block_can_undo": "unverified",
        "additional_context_can_undo": "unverified",
        "copied_from_stop": 0,
    }


def reference_gap() -> dict:
    return {
        "page_head": "2.1.335",
        "changelog_date": "December 3, 2026",
        "published_at": "2026-12-03T00:17:36Z",
        "draft": 0,
        "prerelease": 0,
        "changelog_added_interrupt": 1,
        "hooks_md_section": 0,
        "hooks_md_event_table_row": 0,
        "hooks_md_cadence": 0,
        "hooks_md_exit2_row": 0,
        "guide_event_name": 0,
        "guide_event_table_ends": "SessionEnd",
        "cli_event_name": 0,
        "llms_event_name": 0,
        "runtime_version_probe": 0,
    }


def not_this_event() -> dict:
    return {
        "permission_request_interrupt": "not_this_event",
        "posttoolusefailure_is_interrupt": "not_this_event",
        "posttooluse_after_interrupt": "not_this_event",
        "mod_session_stop": "not_this_event",
        "runner_post_session": "not_sessionend_reason",
        "subagent_simulated": 0,
        "interrupted_subagent_event": "unverified",
    }


def labels_distinct() -> dict:
    person = user_interrupt("2.1.335")["fixture_stopped_by"]
    another = other_source("another_session")["fixture_stopped_by"]
    system = other_source("system")["fixture_stopped_by"]
    return {
        "person": person,
        "another_session": another,
        "system": system,
        "distinct": 1 if len({person, another, system}) == 3 else 0,
        "label_key": LABEL,
        "label_is_official_field": 0,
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
        "agent_finished",
        finished(),
        {
            "stop_scheduled": 1,
            "interrupt_scheduled": 0,
            "stop_failure_scheduled": 0,
            "session_end_scheduled": 0,
            "exit2_can_continue": 1,
            "basis": "hooks_reference_stop",
        },
    )
    expect(
        "user_interrupt_2_1_335",
        user_interrupt("2.1.335"),
        {
            "version": "2.1.335",
            "stop_scheduled": 0,
            "basis_stop": "hooks_reference_user_interrupt",
            "interrupt_scheduled": 1,
            "fixture_stopped_by": "person",
            "label_key": LABEL,
            "label_is_official_field": 0,
            "banned_official_keys": 0,
            "stop_failure_simulated": 0,
            "stop_failure_alongside": "unverified",
            "session_end_alongside": "unverified",
            "key_esc": "unverified",
            "exit2_undo_simulated": 0,
            "exit2_can_undo": "unverified",
            "warning_text_copied_from_preskill": 0,
        },
    )
    expect(
        "user_interrupt_2_1_334",
        user_interrupt("2.1.334"),
        {
            "version": "2.1.334",
            "stop_scheduled": 0,
            "interrupt_scheduled": 0,
            "interrupt_available": 0,
            "fixture_stopped_by": "",
            "unknown_event_warning": "unverified",
            "warning_text_copied_from_preskill": 0,
        },
    )
    expect(
        "another_session",
        other_source("another_session"),
        {
            "interrupt_scheduled": 1,
            "fixture_stopped_by": "another_session",
            "label_is_official_field": 0,
            "banned_official_keys": 0,
            "stop_scheduled": "unverified",
            "stop_simulated": 0,
            "stop_failure_simulated": 0,
            "means_remote_control": "unverified",
            "means_cloud_session": "unverified",
            "means_teammate_session": "unverified",
            "means_sdk_host": "unverified",
            "exit2_undo_simulated": 0,
        },
    )
    expect(
        "system",
        other_source("system"),
        {
            "interrupt_scheduled": 1,
            "fixture_stopped_by": "system",
            "label_is_official_field": 0,
            "stop_failure_scheduled": "unverified",
            "stop_failure_simulated": 0,
            "equals_stopfailure": "unverified",
            "includes_api_timeout": "unverified",
            "includes_compact": "unverified",
            "includes_host_disconnect": "unverified",
            "includes_background_expiry": "unverified",
            "exit2_can_undo": "unverified",
        },
    )
    expect(
        "labels_distinct",
        labels_distinct(),
        {
            "person": "person",
            "another_session": "another_session",
            "system": "system",
            "distinct": 1,
            "label_key": LABEL,
            "label_is_official_field": 0,
        },
    )
    expect(
        "api_error",
        api_error(),
        {
            "stop_scheduled": 0,
            "stop_failure_scheduled": 1,
            "interrupt_simulated": 0,
            "interrupt_scheduled": "unverified",
            "equals_system_interrupt": "unverified",
            "basis": "hooks_reference_stopfailure",
        },
    )
    expect(
        "session_exit",
        session_exit(),
        {
            "session_end_scheduled": 1,
            "reason": "prompt_input_exit",
            "reason_in_table": 1,
            "drawn_as_interrupt": 0,
            "interrupt_simulated": 0,
            "also_interrupts_open_turn": "unverified",
            "has_interrupted_reason": 0,
            "has_completed_reason": 0,
            "basis": "hooks_reference_sessionend",
        },
    )
    expect(
        "exit2_on_interrupt",
        exit2_on_interrupt(),
        {
            "exit2_row_in_reference": 0,
            "exit2_undo_simulated": 0,
            "exit2_can_undo": "unverified",
            "decision_block_can_undo": "unverified",
            "additional_context_can_undo": "unverified",
            "copied_from_stop": 0,
        },
    )
    expect(
        "reference_gap",
        reference_gap(),
        {
            "page_head": "2.1.335",
            "changelog_date": "December 3, 2026",
            "published_at": "2026-12-03T00:17:36Z",
            "draft": 0,
            "prerelease": 0,
            "changelog_added_interrupt": 1,
            "hooks_md_section": 0,
            "hooks_md_event_table_row": 0,
            "hooks_md_cadence": 0,
            "hooks_md_exit2_row": 0,
            "guide_event_name": 0,
            "cli_event_name": 0,
            "llms_event_name": 0,
            "runtime_version_probe": 0,
        },
    )
    expect(
        "not_this_event",
        not_this_event(),
        {
            "permission_request_interrupt": "not_this_event",
            "posttoolusefailure_is_interrupt": "not_this_event",
            "posttooluse_after_interrupt": "not_this_event",
            "mod_session_stop": "not_this_event",
            "runner_post_session": "not_sessionend_reason",
            "subagent_simulated": 0,
            "interrupted_subagent_event": "unverified",
        },
    )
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
