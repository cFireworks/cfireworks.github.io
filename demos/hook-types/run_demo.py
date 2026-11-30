#!/usr/bin/env python3
"""本地夹具：五种 hook type 跑法不同，不是每种事件都能用，async 也拦不住。

按 2026-11-30 08:35（Asia/Shanghai）打开的页面：
- hooks.md（301929 字节）：五种 type、事件支持、timeout、HTTP 响应、prompt/agent、async
- hooks-guide.md（67092 字节）：prompt / agent / HTTP 导读，以及 SessionEnd 的共享预算
- changelog.md（1445423 字节），页首 2.1.332（November 25, 2026）
- cli-reference.md（52878 字节）里 --restricted 那一行，只用来承接昨天，不重写旗标
- llms.txt（53605 字节）只核对了索引还在

GitHub releases/latest 同一轮是 v2.1.332，published_at 2026-11-25T01:32:14Z。
不是 draft，也不是 prerelease。

这是按官方页做的本地模拟，不是 Claude Code 运行时。
不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。
command 型会在本地跑一次 python3，只为读到 exit code 或 stdout。
async: true 的进程也被夹具自己等完，调度结果仍记成 claude_waited=0。
没有拉起脱离的后台进程。
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0
TOOL_CALLS = 0

TYPES = ("command", "http", "mcp_tool", "prompt", "agent")
ALL_FIVE = (
    "PermissionDenied",
    "PostToolBatch",
    "PostToolUse",
    "PostToolUseFailure",
    "PreToolUse",
    "Stop",
    "SubagentStop",
    "TaskCompleted",
    "TaskCreated",
    "TeammateIdle",
    "UserPromptExpansion",
    "UserPromptSubmit",
)
THREE = (
    "ConfigChange",
    "CwdChanged",
    "DirectoryAdded",
    "Elicitation",
    "ElicitationResult",
    "FileChanged",
    "InstructionsLoaded",
    "MessageDisplay",
    "Notification",
    "PostCompact",
    "PostModelSwitch",
    "PreCompact",
    "PreModelSwitch",
    "PreSkillShellCommand",
    "SessionEnd",
    "StopFailure",
    "SubagentStart",
    "WorktreeCreate",
    "WorktreeRemove",
)

EXIT2 = "import sys; sys.stdin.read(); raise SystemExit(2)"
EXIT1 = "import sys; sys.stdin.read(); raise SystemExit(1)"
DENY_JSON = r"""
import json, sys
sys.stdin.read()
sys.stdout.write(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": "fixture"
    }
}))
"""
PERM_DENY_JSON = r"""
import json, sys
sys.stdin.read()
sys.stdout.write(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "PermissionRequest",
        "decision": {"behavior": "deny", "message": "fixture"}
    }
}))
"""

DEBUG_SKIP = (
    "mcp_tool hooks are not available for the '{event}' hook event "
    "(no MCP client context)"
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


def supported_types(event: str) -> set[str]:
    if event == "Setup":
        return {"command"}
    if event == "SessionStart":
        return {"command", "mcp_tool"}
    if event == "PermissionRequest":
        return {"command", "http", "mcp_tool", "prompt"}
    if event in ALL_FIVE:
        return set(TYPES)
    if event in THREE:
        return {"command", "http", "mcp_tool"}
    raise ValueError(event)


def supports(event: str, hook_type: str) -> int:
    return 1 if hook_type in supported_types(event) else 0


def run_command(script: str) -> subprocess.CompletedProcess[str]:
    """本地 python3。环境里只有 PATH。stdin 是一份假的 hook JSON。"""
    global EXEC_CALLS
    EXEC_CALLS += 1
    payload = json.dumps(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "Bash",
            "tool_input": {"command": "rm -rf /tmp/build"},
        }
    )
    return subprocess.run(
        ["/usr/bin/python3", "-c", script],
        input=payload,
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
        check=False,
    )


def command_result(script: str, *, async_flag: int, async_rewake: int, on_failure: str) -> dict:
    proc = run_command(script)
    parsed: dict | None = None
    if proc.returncode == 0 and proc.stdout.strip().startswith("{"):
        parsed = json.loads(proc.stdout)
    decision = ""
    if parsed:
        specific = parsed.get("hookSpecificOutput") or {}
        decision = specific.get("permissionDecision") or ""
        nested = specific.get("decision") or {}
        if isinstance(nested, dict) and nested.get("behavior"):
            decision = nested["behavior"]
    background = 1 if async_flag or async_rewake else 0
    # async 不能挡已经完成的动作。onFailure 对后台 command 也没有效果。
    if background:
        blocked = 0
        decision_effect = 0
        on_failure_effect = 0
        claude_waited = 0
    else:
        claude_waited = 1
        on_failure_effect = 1 if on_failure == "block" and proc.returncode not in (0, 2) else 0
        blocked = 1 if proc.returncode == 2 or decision == "deny" or on_failure_effect else 0
        decision_effect = 1 if decision == "deny" else 0
    timeout_enforced = 0 if async_flag and not async_rewake else 1
    if async_flag and async_rewake:
        # 页上写 asyncRewake 仍然强制 timeout。两者同时出现的优先级未单独写。
        timeout_enforced = 1
    rewake = 1 if async_rewake and proc.returncode == 2 else 0
    return {
        "exit": proc.returncode,
        "blocked": blocked,
        "decision": decision or "none",
        "decision_effect": decision_effect,
        "action_completed_before_result": background,
        "claude_waited": claude_waited,
        "timeout_enforced": timeout_enforced,
        "rewake": rewake,
        "onfailure_effect": on_failure_effect,
        "spawn": 1,
    }


def http_result(status: int, body: object, *, on_failure: str, connect_error: int) -> dict:
    """假响应。不打开连接。"""
    failed = 1 if connect_error or status < 200 or status >= 300 else 0
    if on_failure == "block" and failed:
        return {
            "blocked": 1,
            "nonblocking_error": 0,
            "text_added_to_context": 0,
            "equivalent": "onfailure_block",
            "network": 0,
            "since": "2.1.295",
        }
    if failed:
        return {
            "blocked": 0,
            "nonblocking_error": 1,
            "text_added_to_context": 0,
            "equivalent": "non_2xx",
            "network": 0,
            "since": "2.1.295",
        }
    if body == "" or body is None:
        return {
            "blocked": 0,
            "nonblocking_error": 0,
            "text_added_to_context": 0,
            "equivalent": "exit0",
            "network": 0,
            "since": "2.1.295",
        }
    if isinstance(body, dict):
        specific = body.get("hookSpecificOutput") or {}
        decision = specific.get("permissionDecision") or ""
        blocked = 1 if decision == "deny" else 0
        return {
            "blocked": blocked,
            "nonblocking_error": 0,
            "text_added_to_context": 0,
            "equivalent": "decision_json" if blocked else "json",
            "network": 0,
            "since": "2.1.295",
        }
    return {
        "blocked": 0,
        "nonblocking_error": 1,
        "text_added_to_context": 0,
        "equivalent": "plain_text",
        "network": 0,
        "since": "2.1.295",
    }


def interpolate_header(template: str, allowed: list[str] | None, env: dict[str, str]) -> dict:
    if allowed is None:
        return {"interpolation": 0, "value": "not_substituted", "read_process_env": 0}
    import re

    def repl(match: re.Match[str]) -> str:
        name = match.group(1) or match.group(2)
        if name in allowed:
            return env.get(name, "")
        return ""

    value = re.sub(
        r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)",
        repl,
        template,
    )
    return {"interpolation": 1, "value": value, "read_process_env": 0}


def mcp_dispatch(event: str, phase: str, *, is_error: int, on_failure: str, verdict: str) -> dict:
    global TOOL_CALLS
    if supports(event, "mcp_tool") == 0:
        return {
            "supported": 0,
            "tool_called": 0,
            "skipped": 1,
            "debug": DEBUG_SKIP.format(event=event) if event == "Setup" else "",
            "blocked": 0,
            "oauth_started": 0,
        }
    if event == "SessionStart" and phase in {"launch", "continue", "resume"}:
        return {
            "supported": 1,
            "tool_called": 0,
            "skipped": 1,
            "debug": DEBUG_SKIP.format(event="SessionStart"),
            "blocked": 0,
            "oauth_started": 0,
        }
    if event == "Setup":
        return {
            "supported": 0,
            "tool_called": 0,
            "skipped": 1,
            "debug": DEBUG_SKIP.format(event="Setup"),
            "blocked": 0,
            "oauth_started": 0,
        }
    TOOL_CALLS += 1
    if verdict == "unreadable":
        refused = 1 if event == "PreToolUse" else 0
        nonblocking = 0 if refused else 1
        return {
            "supported": 1,
            "tool_called": 1,
            "skipped": 0,
            "debug": "",
            "blocked": refused,
            "refused_tool_call": refused,
            "nonblocking_error": nonblocking,
            "oauth_started": 0,
        }
    if is_error:
        blocked = 1 if on_failure == "block" and event == "PreToolUse" else 0
        return {
            "supported": 1,
            "tool_called": 1,
            "skipped": 0,
            "debug": "",
            "blocked": blocked,
            "is_error": 1,
            "onfailure": on_failure or "unset",
            "since": "2.1.328",
            "oauth_started": 0,
        }
    return {
        "supported": 1,
        "tool_called": 1,
        "skipped": 0,
        "debug": "",
        "blocked": 0,
        "oauth_started": 0,
    }


def plugin_server_name(name: str, bundled: int) -> dict:
    scoped = name.startswith("plugin:") and len(name.split(":")) == 3
    if bundled and not scoped:
        return {"accepted": 0, "form": "bare_key"}
    return {"accepted": 1, "form": "scoped" if scoped else "configured_name"}


def substitute_input(template: str, payload: dict) -> str:
    if template == "${tool_input.file_path}":
        return str(payload["tool_input"]["file_path"])
    return template


def prompt_ok_false(
    event: str,
    *,
    continue_on_block: int,
    impossible: int,
    where: str,
) -> dict:
    if supports(event, "prompt") == 0:
        return {
            "supported": 0,
            "ran": 0,
            "model_invoked": 0,
            "denied": 0,
            "error_text": "not_on_page",
        }
    base = {
        "supported": 1,
        "ran": 1,
        "model_invoked": 0,
        "ok": 0,
        "impossible_applied": 0,
    }
    if event in {"Stop", "SubagentStop"}:
        if impossible:
            return {
                **base,
                "turn_continues": 0,
                "stop_allowed": 1,
                "reason_fed": 0,
                "impossible_applied": 1,
            }
        return {**base, "turn_continues": 1, "stop_allowed": 0, "reason_fed": 1}
    if event == "PreToolUse":
        if continue_on_block:
            return {
                **base,
                "tool_denied": 1,
                "turn_continues": 1,
                "reason_as": "tool_error",
            }
        return {
            **base,
            "tool_denied": 1,
            "turn_continues": 0,
            "reason_as": "warning_line",
        }
    if event == "PostToolUse":
        if continue_on_block:
            return {**base, "turn_continues": 1, "reason_fed": 1, "reason_as": "fed_back"}
        return {**base, "turn_continues": 0, "reason_as": "warning_line"}
    if event in {"PostToolBatch", "UserPromptSubmit", "UserPromptExpansion"}:
        return {
            **base,
            "turn_continues": 0,
            "reason_as": "warning_line",
            "continue_on_block_honored": 0,
        }
    if event in {"PostToolUseFailure", "TaskCreated"}:
        return {
            **base,
            "turn_continues": 1,
            "reason_as": "tool_error",
            "continue_on_block_honored": 0,
        }
    if event == "TaskCompleted" and where == "task_update":
        return {
            **base,
            "turn_continues": 1,
            "reason_as": "tool_result",
            "continue_on_block_honored": 0,
        }
    if event == "TeammateIdle" or (event == "TaskCompleted" and where == "teammate_end"):
        if continue_on_block:
            return {**base, "idle": 0, "keeps_working": 1, "reason_sent": 1}
        return {**base, "idle": 1, "keeps_working": 0, "reason_in_transcript": 1}
    if event == "PermissionRequest":
        return {**base, "denied": 0, "behavior_applied": 0, "permission_flow": "unchanged"}
    if event == "PermissionDenied":
        return {**base, "effect": 0, "output_discarded": 1, "retry": 0}
    raise ValueError(event)


def agent_result(event: str, *, ok: int, impossible: int, where: str) -> dict:
    if supports(event, "agent") == 0:
        skipped = 1 if event == "PermissionRequest" else 0
        return {
            "supported": 0,
            "ran": 0,
            "skipped": skipped if event == "PermissionRequest" else 1,
            "permission_flow": "unchanged" if event == "PermissionRequest" else "n/a",
            "denied": 0,
            "model_invoked": 0,
            "experimental": 1,
            "error_text": "not_on_page",
        }
    if ok:
        return {
            "supported": 1,
            "ran": 1,
            "ok": 1,
            "blocked": 0,
            "model_invoked": 0,
            "experimental": 1,
            "continue_on_block_field": 0,
            "impossible_supported": 0,
        }
    # ok false：按同一事件上 prompt 且 continueOnBlock true。impossible 不生效。
    treated = prompt_ok_false(
        event,
        continue_on_block=1,
        impossible=0,
        where=where,
    )
    if event == "PermissionDenied":
        treated = prompt_ok_false(
            event,
            continue_on_block=0,
            impossible=0,
            where=where,
        )
    treated.update(
        {
            "experimental": 1,
            "continue_on_block_field": 0,
            "impossible_supported": 0,
            "impossible_applied": 0,
            "model_invoked": 0,
            "treated_as": "prompt_continue_on_block",
        }
    )
    if impossible:
        treated["impossible_in_payload"] = 1
        treated["impossible_applied"] = 0
    return treated


def schedule_prompt_agent(count: int) -> dict:
    started = min(count, 12)
    waiting = max(count - 12, 0)
    return {
        "parallel": 1,
        "cap": 12,
        "started_immediately": started,
        "waiting": waiting,
        "waiter_timeout_from_fire": 0,
        "used_session_cap_24": 0,
    }


def dedupe(entries: list[dict[str, str]]) -> dict:
    seen: set[str] = set()
    runs = 0
    for entry in entries:
        if entry["source"] in {"plugin", "skill"}:
            runs += 1
            continue
        if entry["signature"] not in seen:
            seen.add(entry["signature"])
            runs += 1
    return {"runs": runs}


def default_timeout(hook_type: str, event: str) -> dict:
    if event == "SessionEnd":
        return {"shared_budget_s": 1.5, "raised_cap_s": 60, "per_type_default": 0}
    if hook_type in {"command", "http", "mcp_tool"}:
        if event in {"UserPromptSubmit", "PreModelSwitch", "PostModelSwitch"}:
            return {"seconds": 30}
        if event == "MessageDisplay":
            return {"seconds": 10}
        return {"seconds": 600}
    if hook_type == "prompt":
        return {"seconds": 30}
    if hook_type == "agent":
        return {"seconds": 60}
    raise ValueError(hook_type)


def async_field(hook_type: str) -> dict:
    available = 1 if hook_type == "command" else 0
    return {
        "async_available": available,
        "treated_as_async": 0 if hook_type != "command" else 1,
        "error_text": "not_on_page" if hook_type != "command" else "",
    }


def matrix() -> dict:
    bad = 0
    for event in ALL_FIVE:
        for hook_type in TYPES:
            if supports(event, hook_type) != 1:
                bad += 1
    for hook_type in TYPES:
        want = 0 if hook_type == "agent" else 1
        if supports("PermissionRequest", hook_type) != want:
            bad += 1
    for event in THREE:
        for hook_type in TYPES:
            want = 1 if hook_type in {"command", "http", "mcp_tool"} else 0
            if supports(event, hook_type) != want:
                bad += 1
    if supports("Setup", "command") != 1 or supports("Setup", "prompt") != 0:
        bad += 1
    if supports("Setup", "agent") != 0 or supports("Setup", "http") != 0:
        bad += 1
    if supports("Setup", "mcp_tool") != 0:
        bad += 1
    if supports("SessionStart", "command") != 1 or supports("SessionStart", "mcp_tool") != 1:
        bad += 1
    if supports("SessionStart", "prompt") != 0 or supports("SessionStart", "agent") != 0:
        bad += 1
    if supports("SessionStart", "http") != 0:
        bad += 1
    return {"matrix": 0 if bad else 1, "bad": bad}


def versions() -> dict:
    return {
        "page_head": "2.1.332",
        "is_332_feature": 0,
        "prompt_stop_added": "2.0.30",
        "prompt_model_added": "2.0.41",
        "plugin_prompt_agent": "2.1.0",
        "http_added": "2.1.63",
        "mcp_tool_line": "2.1.118",
        "mcp_tool_heading": "Changed",
        "onfailure_command_http": "2.1.295",
        "onfailure_mcp": "2.1.328",
        "agent_added_line": 0,
        "async_added_line": 0,
        "async_fix_seen": "2.1.23",
        "runtime_version_probe": 0,
    }


def permission_command_deny() -> dict:
    proc = run_command(PERM_DENY_JSON)
    parsed = json.loads(proc.stdout)
    behavior = parsed["hookSpecificOutput"]["decision"]["behavior"]
    return {
        "exit": proc.returncode,
        "behavior": behavior,
        "denied": 1 if behavior == "deny" else 0,
        "spawn": 1,
    }


def permission_denied_command_retry() -> dict:
    """command 可以交 retry。拒绝本身不撤销。无 verdict 时页上写会忽略 retry。"""
    return {
        "retry": 1,
        "denial_reversed": 0,
        "output_discarded": 0,
        "no_verdict_retry_ignored": 1,
        "spawn": 0,
    }


def siblings() -> dict:
    log = run_command(EXIT2.replace("raise SystemExit(2)", "raise SystemExit(0)"))
    guard = run_command(EXIT2)
    return {
        "both_ran": 1 if log.returncode == 0 and guard.returncode == 2 else 0,
        "blocked": 1 if guard.returncode == 2 else 0,
        "sibling_suppressed": 0,
        "command_cap_12": 0,
    }


def shell_ampersand() -> dict:
    return {"async_true": 0, "same_as_async_config": 0, "detach_spawned": 0}


def async_teardown() -> dict:
    return {
        "mode": "-p",
        "killed": 1,
        "outcome": "cancelled",
        "detach_spawned": 0,
    }


def self_check() -> dict:
    text = Path(__file__).read_text(encoding="utf-8")
    banned = ("ur" + "llib", "re" + "quests", "so" + "cket.", "ht" + "tp.client")
    hit = 1 if any(token in text for token in banned) else 0
    return {"network_import": hit, "network": NETWORK, "claude_invoked": CLAUDE_INVOKED}


def main() -> None:
    expect("matrix", matrix(), {"matrix": 1, "bad": 0})
    expect(
        "versions",
        versions(),
        {
            "page_head": "2.1.332",
            "is_332_feature": 0,
            "prompt_stop_added": "2.0.30",
            "prompt_model_added": "2.0.41",
            "plugin_prompt_agent": "2.1.0",
            "http_added": "2.1.63",
            "mcp_tool_line": "2.1.118",
            "mcp_tool_heading": "Changed",
            "onfailure_command_http": "2.1.295",
            "onfailure_mcp": "2.1.328",
            "agent_added_line": 0,
            "async_added_line": 0,
            "async_fix_seen": "2.1.23",
            "runtime_version_probe": 0,
        },
    )

    expect(
        "pretooluse_command_exit2",
        command_result(EXIT2, async_flag=0, async_rewake=0, on_failure=""),
        {
            "exit": 2,
            "blocked": 1,
            "action_completed_before_result": 0,
            "claude_waited": 1,
            "spawn": 1,
        },
    )
    expect(
        "pretooluse_command_async_exit2",
        command_result(EXIT2, async_flag=1, async_rewake=0, on_failure=""),
        {
            "exit": 2,
            "blocked": 0,
            "decision_effect": 0,
            "action_completed_before_result": 1,
            "claude_waited": 0,
            "timeout_enforced": 0,
            "rewake": 0,
        },
    )
    expect(
        "pretooluse_command_async_deny_json",
        command_result(DENY_JSON, async_flag=1, async_rewake=0, on_failure=""),
        {
            "exit": 0,
            "decision": "deny",
            "blocked": 0,
            "decision_effect": 0,
            "action_completed_before_result": 1,
        },
    )
    expect(
        "pretooluse_command_async_onfailure",
        command_result(EXIT1, async_flag=1, async_rewake=0, on_failure="block"),
        {"exit": 1, "blocked": 0, "onfailure_effect": 0, "timeout_enforced": 0},
    )
    expect(
        "async_rewake_exit2",
        command_result(EXIT2, async_flag=0, async_rewake=1, on_failure=""),
        {
            "blocked": 0,
            "rewake": 1,
            "timeout_enforced": 1,
            "claude_waited": 0,
            "action_completed_before_result": 1,
        },
    )

    deny_body = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "fixture",
        }
    }
    expect(
        "pretooluse_http_non_2xx",
        http_result(500, "", on_failure="", connect_error=0),
        {
            "blocked": 0,
            "nonblocking_error": 1,
            "text_added_to_context": 0,
            "network": 0,
        },
    )
    expect(
        "pretooluse_http_2xx_deny",
        http_result(200, deny_body, on_failure="", connect_error=0),
        {"blocked": 1, "equivalent": "decision_json", "network": 0},
    )
    expect(
        "pretooluse_http_2xx_empty",
        http_result(204, "", on_failure="", connect_error=0),
        {"blocked": 0, "equivalent": "exit0", "network": 0},
    )
    expect(
        "pretooluse_http_2xx_text",
        http_result(200, "nope", on_failure="", connect_error=0),
        {
            "blocked": 0,
            "nonblocking_error": 1,
            "text_added_to_context": 0,
            "equivalent": "plain_text",
        },
    )
    expect(
        "pretooluse_http_connect_fail",
        http_result(0, "", on_failure="", connect_error=1),
        {"blocked": 0, "nonblocking_error": 1, "network": 0},
    )
    expect(
        "pretooluse_http_onfailure_block",
        http_result(500, "", on_failure="block", connect_error=0),
        {"blocked": 1, "equivalent": "onfailure_block", "since": "2.1.295"},
    )
    expect(
        "http_header_listed",
        interpolate_header("Bearer $MY_TOKEN", ["MY_TOKEN"], {"MY_TOKEN": "fixture-token"}),
        {"interpolation": 1, "value": "Bearer fixture-token", "read_process_env": 0},
    )
    expect(
        "http_header_unlisted",
        interpolate_header("Bearer $OTHER", ["MY_TOKEN"], {"OTHER": "fixture-token"}),
        {"interpolation": 1, "value": "Bearer ", "read_process_env": 0},
    )
    expect(
        "http_header_no_allowlist",
        interpolate_header("Bearer $MY_TOKEN", None, {"MY_TOKEN": "fixture-token"}),
        {"interpolation": 0, "value": "not_substituted", "read_process_env": 0},
    )

    for hook_type in ("http", "mcp_tool", "prompt", "agent"):
        expect(
            f"async_not_on_{hook_type}",
            async_field(hook_type),
            {"async_available": 0, "treated_as_async": 0, "error_text": "not_on_page"},
        )
    expect(
        "async_on_command",
        async_field("command"),
        {"async_available": 1, "treated_as_async": 1, "error_text": ""},
    )
    expect(
        "shell_ampersand",
        shell_ampersand(),
        {"async_true": 0, "same_as_async_config": 0, "detach_spawned": 0},
    )
    expect(
        "async_p_teardown",
        async_teardown(),
        {"killed": 1, "outcome": "cancelled", "detach_spawned": 0},
    )

    setup_mcp = mcp_dispatch("Setup", "launch", is_error=0, on_failure="", verdict="")
    expect(
        "setup_mcp_skipped",
        setup_mcp,
        {
            "supported": 0,
            "tool_called": 0,
            "skipped": 1,
            "blocked": 0,
            "oauth_started": 0,
            "debug": DEBUG_SKIP.format(event="Setup"),
        },
    )
    for phase in ("launch", "continue", "resume"):
        expect(
            f"sessionstart_{phase}_mcp_skipped",
            mcp_dispatch("SessionStart", phase, is_error=0, on_failure="", verdict=""),
            {
                "supported": 1,
                "tool_called": 0,
                "skipped": 1,
                "oauth_started": 0,
                "debug": DEBUG_SKIP.format(event="SessionStart"),
            },
        )
    for phase in ("clear", "compaction"):
        expect(
            f"sessionstart_{phase}_mcp_runs",
            mcp_dispatch("SessionStart", phase, is_error=0, on_failure="", verdict=""),
            {"supported": 1, "tool_called": 1, "skipped": 0, "blocked": 0},
        )
    expect(
        "pretooluse_mcp_is_error",
        mcp_dispatch("PreToolUse", "live", is_error=1, on_failure="", verdict=""),
        {"tool_called": 1, "blocked": 0, "is_error": 1, "onfailure": "unset"},
    )
    expect(
        "pretooluse_mcp_is_error_block",
        mcp_dispatch("PreToolUse", "live", is_error=1, on_failure="block", verdict=""),
        {"tool_called": 1, "blocked": 1, "since": "2.1.328", "oauth_started": 0},
    )
    expect(
        "pretooluse_mcp_unreadable",
        mcp_dispatch("PreToolUse", "live", is_error=0, on_failure="", verdict="unreadable"),
        {"tool_called": 1, "refused_tool_call": 1, "nonblocking_error": 0},
    )
    expect(
        "stop_mcp_unreadable",
        mcp_dispatch("Stop", "live", is_error=0, on_failure="", verdict="unreadable"),
        {"tool_called": 1, "refused_tool_call": 0, "nonblocking_error": 1, "blocked": 0},
    )
    expect(
        "plugin_server_scoped",
        plugin_server_name("plugin:my-plugin:db", 1),
        {"accepted": 1, "form": "scoped"},
    )
    expect(
        "plugin_server_bare",
        plugin_server_name("db", 1),
        {"accepted": 0, "form": "bare_key"},
    )
    expect(
        "mcp_input_subst",
        {"path": substitute_input("${tool_input.file_path}", {"tool_input": {"file_path": "a.ts"}})},
        {"path": "a.ts"},
    )

    expect(
        "setup_prompt",
        prompt_ok_false("Setup", continue_on_block=0, impossible=0, where=""),
        {"supported": 0, "ran": 0, "model_invoked": 0, "error_text": "not_on_page"},
    )
    expect(
        "setup_agent",
        agent_result("Setup", ok=0, impossible=0, where=""),
        {
            "supported": 0,
            "ran": 0,
            "skipped": 1,
            "model_invoked": 0,
            "experimental": 1,
            "error_text": "not_on_page",
        },
    )
    expect(
        "sessionstart_prompt",
        prompt_ok_false("SessionStart", continue_on_block=0, impossible=0, where=""),
        {"supported": 0, "ran": 0, "model_invoked": 0},
    )
    expect(
        "permissionrequest_agent",
        agent_result("PermissionRequest", ok=0, impossible=0, where=""),
        {
            "supported": 0,
            "ran": 0,
            "skipped": 1,
            "permission_flow": "unchanged",
            "denied": 0,
            "model_invoked": 0,
        },
    )
    expect(
        "permissionrequest_prompt_ok_false",
        prompt_ok_false("PermissionRequest", continue_on_block=0, impossible=0, where=""),
        {
            "ran": 1,
            "denied": 0,
            "behavior_applied": 0,
            "permission_flow": "unchanged",
            "model_invoked": 0,
        },
    )
    expect(
        "permissionrequest_command_deny",
        permission_command_deny(),
        {"exit": 0, "behavior": "deny", "denied": 1, "spawn": 1},
    )
    expect(
        "permissiondenied_prompt_ok_false",
        prompt_ok_false("PermissionDenied", continue_on_block=0, impossible=0, where=""),
        {"ran": 1, "effect": 0, "output_discarded": 1, "retry": 0, "model_invoked": 0},
    )
    expect(
        "permissiondenied_agent_ok_false",
        agent_result("PermissionDenied", ok=0, impossible=1, where=""),
        {
            "ran": 1,
            "effect": 0,
            "output_discarded": 1,
            "retry": 0,
            "impossible_applied": 0,
            "model_invoked": 0,
        },
    )
    expect(
        "permissiondenied_command_retry",
        permission_denied_command_retry(),
        {"retry": 1, "denial_reversed": 0, "no_verdict_retry_ignored": 1, "spawn": 0},
    )
    expect(
        "stop_prompt_ok_false",
        prompt_ok_false("Stop", continue_on_block=0, impossible=0, where=""),
        {"ran": 1, "turn_continues": 1, "reason_fed": 1, "stop_allowed": 0, "model_invoked": 0},
    )
    expect(
        "stop_prompt_impossible",
        prompt_ok_false("Stop", continue_on_block=0, impossible=1, where=""),
        {"turn_continues": 0, "stop_allowed": 1, "reason_fed": 0, "impossible_applied": 1},
    )
    expect(
        "stop_agent_ignores_impossible",
        agent_result("Stop", ok=0, impossible=1, where=""),
        {
            "turn_continues": 1,
            "reason_fed": 1,
            "impossible_applied": 0,
            "impossible_supported": 0,
            "continue_on_block_field": 0,
            "experimental": 1,
            "model_invoked": 0,
        },
    )
    expect(
        "pretooluse_prompt_default",
        prompt_ok_false("PreToolUse", continue_on_block=0, impossible=0, where=""),
        {"tool_denied": 1, "turn_continues": 0, "reason_as": "warning_line"},
    )
    expect(
        "pretooluse_prompt_continue",
        prompt_ok_false("PreToolUse", continue_on_block=1, impossible=0, where=""),
        {"tool_denied": 1, "turn_continues": 1, "reason_as": "tool_error"},
    )
    expect(
        "pretooluse_agent_ok_false",
        agent_result("PreToolUse", ok=0, impossible=0, where=""),
        {
            "tool_denied": 1,
            "turn_continues": 1,
            "reason_as": "tool_error",
            "treated_as": "prompt_continue_on_block",
            "continue_on_block_field": 0,
            "experimental": 1,
        },
    )
    expect(
        "posttooluse_prompt_default",
        prompt_ok_false("PostToolUse", continue_on_block=0, impossible=0, where=""),
        {"turn_continues": 0, "reason_as": "warning_line"},
    )
    expect(
        "userpromptsubmit_prompt_continue_ignored",
        prompt_ok_false("UserPromptSubmit", continue_on_block=1, impossible=0, where=""),
        {"turn_continues": 0, "reason_as": "warning_line", "continue_on_block_honored": 0},
    )
    expect(
        "taskcreated_prompt",
        prompt_ok_false("TaskCreated", continue_on_block=0, impossible=0, where=""),
        {"turn_continues": 1, "reason_as": "tool_error", "continue_on_block_honored": 0},
    )
    expect(
        "taskcompleted_update_prompt",
        prompt_ok_false("TaskCompleted", continue_on_block=0, impossible=0, where="task_update"),
        {"turn_continues": 1, "reason_as": "tool_result"},
    )
    expect(
        "teammateidle_prompt_default",
        prompt_ok_false("TeammateIdle", continue_on_block=0, impossible=0, where=""),
        {"idle": 1, "keeps_working": 0, "reason_in_transcript": 1},
    )
    expect(
        "teammateidle_prompt_continue",
        prompt_ok_false("TeammateIdle", continue_on_block=1, impossible=0, where=""),
        {"idle": 0, "keeps_working": 1, "reason_sent": 1},
    )

    expect(
        "prompt_agent_wave_13",
        schedule_prompt_agent(13),
        {
            "cap": 12,
            "started_immediately": 12,
            "waiting": 1,
            "waiter_timeout_from_fire": 0,
            "used_session_cap_24": 0,
        },
    )
    expect(
        "same_handler_two_settings",
        dedupe(
            [
                {"source": "user", "signature": "cmd:block"},
                {"source": "project", "signature": "cmd:block"},
            ]
        ),
        {"runs": 1},
    )
    expect(
        "plugin_and_skill_copies",
        dedupe(
            [
                {"source": "user", "signature": "cmd:block"},
                {"source": "project", "signature": "cmd:block"},
                {"source": "plugin", "signature": "cmd:block"},
                {"source": "skill", "signature": "cmd:block"},
            ]
        ),
        {"runs": 3},
    )
    expect(
        "siblings_both_run",
        siblings(),
        {"both_ran": 1, "blocked": 1, "sibling_suppressed": 0, "command_cap_12": 0},
    )

    expect("timeout_command", default_timeout("command", "PreToolUse"), {"seconds": 600})
    expect("timeout_http_prompt_submit", default_timeout("http", "UserPromptSubmit"), {"seconds": 30})
    expect("timeout_mcp_message", default_timeout("mcp_tool", "MessageDisplay"), {"seconds": 10})
    expect("timeout_prompt", default_timeout("prompt", "Stop"), {"seconds": 30})
    expect("timeout_agent", default_timeout("agent", "PreToolUse"), {"seconds": 60})
    expect(
        "timeout_sessionend",
        default_timeout("command", "SessionEnd"),
        {"shared_budget_s": 1.5, "raised_cap_s": 60, "per_type_default": 0},
    )

    expect(
        "self_check",
        self_check(),
        {"network_import": 0, "network": 0, "claude_invoked": 0},
    )
    expect(
        "counters",
        {
            "exec_calls": EXEC_CALLS,
            "tool_calls": TOOL_CALLS,
            "model_invoked": MODEL_INVOKED,
            "claude_invoked": CLAUDE_INVOKED,
            "network": NETWORK,
            "runtime_version_probe": RUNTIME_VERSION_PROBE,
        },
        {
            "exec_calls": 8,
            "tool_calls": 6,
            "model_invoked": 0,
            "claude_invoked": 0,
            "network": 0,
            "runtime_version_probe": 0,
        },
    )

    print(
        f"network={NETWORK} claude_invoked={CLAUDE_INVOKED} "
        f"model_invoked={MODEL_INVOKED} runtime_version_probe={RUNTIME_VERSION_PROBE}"
    )
    if FAILS:
        print("result=fail")
        for item in FAILS:
            print(item)
        raise SystemExit(1)
    print("result=pass")


if __name__ == "__main__":
    main()
