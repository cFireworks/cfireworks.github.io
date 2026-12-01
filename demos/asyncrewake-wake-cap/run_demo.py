#!/usr/bin/env python3
"""本地夹具：asyncRewake 的 exit 2 会叫醒空闲会话，连续 8 次后停。

按 2026-12-01 08:29:32–08:29:33（Asia/Shanghai）打开的页面：
- hooks.md（301923 字节）：command 字段里的 async / asyncRewake，
  后台一节的 timeout，Limitations 的空闲例外，Stop input 的 8 次续轮
- hooks-guide.md（67454 字节）：Stop hook hits the block cap
- env-vars.md（194199 字节）：CLAUDE_CODE_STOP_HOOK_BLOCK_CAP
  只点名 Stop / SubagentStop，默认 8，设为 0 关掉上限
- changelog.md（1481433 字节），页首 2.1.333（November 30, 2026）
- cli-reference.md（52878 字节）和 llms.txt（53591 字节）只核对了还在

GitHub releases/latest 同一轮是 v2.1.333，published_at 2026-11-30T22:30:49Z。
不是 draft，也不是 prerelease。tag 端点读到同一组字段。

这是按官方页和 2.1.333 changelog 做的本地模拟，不是 Claude Code 运行时。
不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。
不读取进程里的 CLAUDE_CODE_STOP_HOOK_BLOCK_CAP。上限只来自夹具参数。
command 会在本地跑 python3，只为读到 exit code、stdout 和 stderr。
连续次数是调度器重放同一份结果，不是 Claude 的会话。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
MODEL_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0
READ_PROCESS_ENV = 0

DEFAULT_CAP = 8
VAR_NAME = "CLAUDE_CODE_STOP_HOOK_BLOCK_CAP"

EXIT2_STDERR = (
    "import sys\n"
    "sys.stdin.read()\n"
    "sys.stderr.write('checks failed\\n')\n"
    "raise SystemExit(2)\n"
)
EXIT2_STDOUT = (
    "import sys\n"
    "sys.stdin.read()\n"
    "sys.stdout.write('checks failed\\n')\n"
    "raise SystemExit(2)\n"
)
EXIT0 = "import sys\nsys.stdin.read()\nraise SystemExit(0)\n"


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


def resolve_cap(raw: str | None) -> int:
    """夹具参数。None 表示没设变量，按环境变量页的默认 8。不读 os.environ。"""
    if raw is None:
        return DEFAULT_CAP
    return int(raw)


def reminder_source(stdout: str, stderr: str) -> str:
    if stderr != "":
        return "stderr"
    return "stdout"


def run_local(code: str) -> dict:
    global EXEC_CALLS
    EXEC_CALLS += 1
    proc = subprocess.run(
        [sys.executable, "-c", code],
        input=b'{"hook_event_name":"PostToolUse","session_id":"fixture"}\n',
        capture_output=True,
        env={"PATH": "/usr/bin:/bin"},
        check=False,
    )
    stdout = proc.stdout.decode()
    stderr = proc.stderr.decode()
    return {
        "exit": proc.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "reminder": reminder_source(stdout, stderr),
    }


def deliver(mode: str, exit_code: int, idle: int, reminder: str) -> dict:
    """空闲会话上的三种 command。同步 exit 2 不在这里当叫醒。"""
    if mode == "async":
        return {
            "mode": "async",
            "exit": exit_code,
            "idle": idle,
            "claude_waited": 0,
            "blocked": 0,
            "immediate_wake": 0,
            "waits_for_interaction": 1 if idle else 0,
            "timeout_enforced": 0,
            "action_already_completed": 1,
            "reminder": "next_turn",
        }
    if mode == "asyncrewake":
        wake = 1 if exit_code == 2 else 0
        return {
            "mode": "asyncrewake",
            "exit": exit_code,
            "idle": idle,
            "claude_waited": 0,
            "blocked": 0,
            "immediate_wake": wake,
            "waits_for_interaction": 1 if idle and exit_code != 2 else 0,
            "timeout_enforced": 1,
            "action_already_completed": 1,
            "reminder": reminder if wake else "next_turn",
        }
    raise SystemExit(f"deliver mode is not simulated: {mode}")


def sync_exit2(event: str) -> dict:
    """Exit code 2 behavior per event 里抽四行，用来对照，不重写事件。"""
    if event == "PreToolUse":
        return {
            "event": event,
            "blocked": 1,
            "tool_already_ran": 0,
            "immediate_wake": 0,
            "claude_waited": 1,
            "cap_applied": 0,
        }
    if event == "PostToolUse":
        return {
            "event": event,
            "blocked": 0,
            "tool_already_ran": 1,
            "stderr_to_claude": 1,
            "immediate_wake": 0,
            "claude_waited": 1,
            "cap_applied": 0,
        }
    if event == "Stop":
        return {
            "event": event,
            "continued": 1,
            "blocks_tool": 0,
            "immediate_wake": 0,
            "uses_continuation_cap": 1,
        }
    if event == "TeammateIdle":
        return {
            "event": event,
            "stays_working": 1,
            "immediate_wake": 0,
            "cap_applied": 0,
            "named_in_env": 0,
        }
    raise SystemExit(f"event is not in this fixture: {event}")


class Counters:
    """同一个上限数字，两条计数。不共享 streak。"""

    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.rewake_streak = 0
        self.stop_continuations = 0

    def rewake(self) -> dict:
        if self.cap == 0:
            return {
                "wake": "unverified",
                "stopped": "unverified",
                "zero_disables": "unverified",
                "attempts": 0,
                "cap": 0,
            }
        self.rewake_streak += 1
        if self.rewake_streak <= self.cap:
            return {
                "wake": 1,
                "stopped": 0,
                "n": self.rewake_streak,
                "cap": self.cap,
                "zero_disables": "unverified",
            }
        return {
            "wake": 0,
            "stopped": 1,
            "n": self.rewake_streak,
            "cap": self.cap,
            "zero_disables": "unverified",
        }

    def stop_block(self) -> dict:
        if self.cap == 0:
            self.stop_continuations += 1
            return {
                "continued": 1,
                "overridden": 0,
                "turn_ended": 0,
                "n": self.stop_continuations,
                "cap": 0,
                "zero_disables": 1,
            }
        if self.stop_continuations >= self.cap:
            return {
                "continued": 0,
                "overridden": 1,
                "turn_ended": 1,
                "n": self.stop_continuations,
                "cap": self.cap,
                "zero_disables": 0,
            }
        self.stop_continuations += 1
        return {
            "continued": 1,
            "overridden": 0,
            "turn_ended": 0,
            "n": self.stop_continuations,
            "cap": self.cap,
            "zero_disables": 0,
        }

    def stop_tool_call(self) -> dict:
        self.stop_continuations = 0
        return {
            "reset": 1,
            "stop_continuations": self.stop_continuations,
            "rewake_streak": self.rewake_streak,
        }

    def rewake_tool_call(self) -> dict:
        return {
            "applied": 0,
            "tool_call_resets": "unverified",
            "row_break_rule": "unverified",
            "rewake_streak": self.rewake_streak,
        }


def summarize_rewake(cap: int, times: int) -> dict:
    counters = Counters(cap)
    delivered = 0
    last: dict = {}
    for _ in range(times):
        last = counters.rewake()
        if last["wake"] == 1:
            delivered += 1
    return {
        "cap": cap,
        "attempts": times,
        "delivered": delivered,
        "last_wake": last["wake"],
        "last_stopped": last["stopped"],
        "stop_continuations": counters.stop_continuations,
    }


def summarize_stop(cap: int, times: int) -> dict:
    counters = Counters(cap)
    continued = 0
    last: dict = {}
    for _ in range(times):
        last = counters.stop_block()
        if last["continued"] == 1:
            continued += 1
    return {
        "cap": cap,
        "attempts": times,
        "continued": continued,
        "last_overridden": last["overridden"],
        "last_turn_ended": last["turn_ended"],
        "last_zero_disables": last["zero_disables"],
        "rewake_streak": counters.rewake_streak,
    }


def shared_var_two_counters() -> dict:
    cap = resolve_cap(None)
    counters = Counters(cap)
    for _ in range(8):
        counters.rewake()
    stop_after_rewakes = counters.stop_continuations
    for _ in range(8):
        counters.stop_block()
    return {
        "var": VAR_NAME,
        "cap": cap,
        "shared_counter": 0,
        "rewake_streak": counters.rewake_streak,
        "stop_continuations": counters.stop_continuations,
        "stop_after_rewakes": stop_after_rewakes,
    }


def stop_resets_on_tool_call() -> dict:
    held = Counters(DEFAULT_CAP)
    for _ in range(8):
        held.stop_block()
    before = held.stop_continuations
    sibling = Counters(DEFAULT_CAP)
    for _ in range(8):
        sibling.stop_block()
    ninth = sibling.stop_block()
    reset = held.stop_tool_call()
    nxt = held.stop_block()
    return {
        "before_reset": before,
        "ninth_overridden_without_tool": ninth["overridden"],
        "ninth_turn_ended": ninth["turn_ended"],
        "after_tool_call": reset["stop_continuations"],
        "rewake_streak_after_tool": reset["rewake_streak"],
        "next_continued": nxt["continued"],
        "next_n": nxt["n"],
        "next_overridden": nxt["overridden"],
    }


def rewake_tool_call_unverified() -> dict:
    counters = Counters(DEFAULT_CAP)
    for _ in range(3):
        counters.rewake()
    seen = counters.rewake_tool_call()
    return {
        "applied": seen["applied"],
        "tool_call_resets": seen["tool_call_resets"],
        "row_break_rule": seen["row_break_rule"],
        "counter_untouched": 1 if counters.rewake_streak == 3 else 0,
    }


def stop_exit0_when_active() -> dict:
    """指南让脚本在 stop_hook_active 为 true 时 exit 0。这是作者的选择。"""
    return {
        "stop_hook_active": 1,
        "hook_exit": 0,
        "continued": 0,
        "turn_ended": 1,
        "counts_as_block": 0,
    }


def input_fields() -> dict:
    return {
        "stop_has_stop_hook_active": 1,
        "asyncrewake_stop_hook_active": "unverified",
    }


def warnings() -> dict:
    return {
        "stop_guide_describes_warning": 1,
        "stop_exact_ui_string": "unverified",
        "asyncrewake_warning_text": "unverified",
    }


def docs_lag() -> dict:
    return {
        "changelog_names_rewake_cap": 1,
        "env_names_rewake": 0,
        "stop_input_names_rewake": 0,
        "guide_block_cap_names_rewake": 0,
        "env_names_stop": 1,
        "env_names_subagentstop": 1,
        "env_names_teammateidle": 0,
        "zero_disables_in_stop_sentence": 1,
        "zero_disables_rewake": "unverified",
        "subagentstop_lifecycle": 0,
        "tool_reset_sentence": "stop_input",
    }


def versions() -> dict:
    return {
        "page_head": "2.1.333",
        "published_at": "2026-11-30T22:30:49Z",
        "draft": 0,
        "prerelease": 0,
        "rewake_added_line": 0,
        "wake_cap_since": "2.1.333",
        "stop_cap_since": "2.1.143",
        "missing_script_fix": "2.1.287",
        "runtime_version_probe": RUNTIME_VERSION_PROBE,
    }


def async_only_command() -> dict:
    return {
        "command": 1,
        "http": 0,
        "mcp_tool": 0,
        "prompt": 0,
        "agent": 0,
    }


def onfailure_background() -> dict:
    return {"onfailure_effect_async": 0, "onfailure_effect_asyncrewake": 0}


def self_check() -> dict:
    text = Path(__file__).read_text(encoding="utf-8")
    banned = ("ur" + "llib", "re" + "quests", "so" + "cket.", "ht" + "tp.client")
    hit = 1 if any(token in text for token in banned) else 0
    return {
        "network_import": hit,
        "network": NETWORK,
        "claude_invoked": CLAUDE_INVOKED,
        "model_invoked": MODEL_INVOKED,
        "read_process_env": READ_PROCESS_ENV,
    }


def main() -> None:
    stderr_hook = run_local(EXIT2_STDERR)
    stdout_hook = run_local(EXIT2_STDOUT)
    quiet_hook = run_local(EXIT0)

    expect(
        "idle_async_exit2",
        deliver("async", stderr_hook["exit"], 1, stderr_hook["reminder"]),
        {
            "exit": 2,
            "idle": 1,
            "blocked": 0,
            "immediate_wake": 0,
            "waits_for_interaction": 1,
            "timeout_enforced": 0,
            "claude_waited": 0,
            "action_already_completed": 1,
        },
    )
    expect(
        "idle_asyncrewake_exit2",
        deliver("asyncrewake", stderr_hook["exit"], 1, stderr_hook["reminder"]),
        {
            "exit": 2,
            "idle": 1,
            "blocked": 0,
            "immediate_wake": 1,
            "waits_for_interaction": 0,
            "timeout_enforced": 1,
            "reminder": "stderr",
            "action_already_completed": 1,
        },
    )
    expect(
        "idle_asyncrewake_exit0",
        deliver("asyncrewake", quiet_hook["exit"], 1, quiet_hook["reminder"]),
        {
            "exit": 0,
            "immediate_wake": 0,
            "waits_for_interaction": 1,
            "timeout_enforced": 1,
            "blocked": 0,
        },
    )
    expect(
        "idle_asyncrewake_stdout_reminder",
        deliver("asyncrewake", stdout_hook["exit"], 1, stdout_hook["reminder"]),
        {"exit": 2, "immediate_wake": 1, "reminder": "stdout"},
    )
    expect(
        "sync_pretooluse_exit2",
        sync_exit2("PreToolUse"),
        {
            "blocked": 1,
            "tool_already_ran": 0,
            "immediate_wake": 0,
            "cap_applied": 0,
        },
    )
    expect(
        "sync_posttooluse_exit2",
        sync_exit2("PostToolUse"),
        {
            "blocked": 0,
            "tool_already_ran": 1,
            "stderr_to_claude": 1,
            "immediate_wake": 0,
            "cap_applied": 0,
        },
    )
    expect(
        "sync_stop_exit2",
        sync_exit2("Stop"),
        {"continued": 1, "blocks_tool": 0, "immediate_wake": 0, "uses_continuation_cap": 1},
    )
    expect(
        "sync_teammateidle_exit2",
        sync_exit2("TeammateIdle"),
        {"stays_working": 1, "cap_applied": 0, "named_in_env": 0, "immediate_wake": 0},
    )
    expect(
        "rewake_default_eight",
        summarize_rewake(resolve_cap(None), 9),
        {
            "cap": 8,
            "attempts": 9,
            "delivered": 8,
            "last_wake": 0,
            "last_stopped": 1,
            "stop_continuations": 0,
        },
    )
    expect(
        "stop_default_eight",
        summarize_stop(resolve_cap(None), 9),
        {
            "cap": 8,
            "attempts": 9,
            "continued": 8,
            "last_overridden": 1,
            "last_turn_ended": 1,
            "last_zero_disables": 0,
            "rewake_streak": 0,
        },
    )
    expect(
        "shared_var_two_counters",
        shared_var_two_counters(),
        {
            "var": VAR_NAME,
            "cap": 8,
            "shared_counter": 0,
            "rewake_streak": 8,
            "stop_continuations": 8,
            "stop_after_rewakes": 0,
        },
    )
    expect(
        "stop_tool_call_resets",
        stop_resets_on_tool_call(),
        {
            "before_reset": 8,
            "ninth_overridden_without_tool": 1,
            "ninth_turn_ended": 1,
            "after_tool_call": 0,
            "rewake_streak_after_tool": 0,
            "next_continued": 1,
            "next_n": 1,
            "next_overridden": 0,
        },
    )
    expect(
        "rewake_tool_call_unverified",
        rewake_tool_call_unverified(),
        {
            "applied": 0,
            "tool_call_resets": "unverified",
            "row_break_rule": "unverified",
            "counter_untouched": 1,
        },
    )
    expect(
        "rewake_raised_cap",
        summarize_rewake(resolve_cap("12"), 13),
        {
            "cap": 12,
            "attempts": 13,
            "delivered": 12,
            "last_wake": 0,
            "last_stopped": 1,
        },
    )
    expect(
        "stop_raised_cap",
        summarize_stop(resolve_cap("12"), 13),
        {
            "cap": 12,
            "attempts": 13,
            "continued": 12,
            "last_overridden": 1,
            "last_turn_ended": 1,
            "last_zero_disables": 0,
        },
    )
    expect(
        "stop_cap_zero",
        summarize_stop(resolve_cap("0"), 9),
        {
            "cap": 0,
            "attempts": 9,
            "continued": 9,
            "last_overridden": 0,
            "last_turn_ended": 0,
            "last_zero_disables": 1,
        },
    )
    expect(
        "rewake_cap_zero",
        Counters(resolve_cap("0")).rewake(),
        {
            "wake": "unverified",
            "stopped": "unverified",
            "zero_disables": "unverified",
            "attempts": 0,
            "cap": 0,
        },
    )
    expect("stop_exit0_when_active", stop_exit0_when_active(), {
        "stop_hook_active": 1,
        "hook_exit": 0,
        "continued": 0,
        "turn_ended": 1,
        "counts_as_block": 0,
    })
    expect(
        "input_fields",
        input_fields(),
        {"stop_has_stop_hook_active": 1, "asyncrewake_stop_hook_active": "unverified"},
    )
    expect(
        "warnings",
        warnings(),
        {
            "stop_guide_describes_warning": 1,
            "stop_exact_ui_string": "unverified",
            "asyncrewake_warning_text": "unverified",
        },
    )
    expect(
        "docs_lag",
        docs_lag(),
        {
            "changelog_names_rewake_cap": 1,
            "env_names_rewake": 0,
            "stop_input_names_rewake": 0,
            "guide_block_cap_names_rewake": 0,
            "env_names_stop": 1,
            "env_names_subagentstop": 1,
            "env_names_teammateidle": 0,
            "zero_disables_in_stop_sentence": 1,
            "zero_disables_rewake": "unverified",
            "subagentstop_lifecycle": 0,
            "tool_reset_sentence": "stop_input",
        },
    )
    expect(
        "async_only_command",
        async_only_command(),
        {"command": 1, "http": 0, "mcp_tool": 0, "prompt": 0, "agent": 0},
    )
    expect(
        "onfailure_background",
        onfailure_background(),
        {"onfailure_effect_async": 0, "onfailure_effect_asyncrewake": 0},
    )
    expect(
        "versions",
        versions(),
        {
            "page_head": "2.1.333",
            "published_at": "2026-11-30T22:30:49Z",
            "draft": 0,
            "prerelease": 0,
            "rewake_added_line": 0,
            "wake_cap_since": "2.1.333",
            "stop_cap_since": "2.1.143",
            "missing_script_fix": "2.1.287",
            "runtime_version_probe": 0,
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
            "read_process_env": 0,
        },
    )
    expect(
        "counters",
        {
            "exec_calls": EXEC_CALLS,
            "claude_invoked": CLAUDE_INVOKED,
            "model_invoked": MODEL_INVOKED,
            "network": NETWORK,
            "runtime_version_probe": RUNTIME_VERSION_PROBE,
            "read_process_env": READ_PROCESS_ENV,
        },
        {
            "exec_calls": 3,
            "claude_invoked": 0,
            "model_invoked": 0,
            "network": 0,
            "runtime_version_probe": 0,
            "read_process_env": 0,
        },
    )

    print(
        f"network={NETWORK} claude_invoked={CLAUDE_INVOKED} "
        f"model_invoked={MODEL_INVOKED} runtime_version_probe={RUNTIME_VERSION_PROBE} "
        f"read_process_env={READ_PROCESS_ENV}"
    )
    if FAILS:
        print("result=fail")
        for item in FAILS:
            print(item)
        raise SystemExit(1)
    print("result=pass")


if __name__ == "__main__":
    main()
