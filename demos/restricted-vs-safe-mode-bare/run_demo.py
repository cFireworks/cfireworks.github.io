#!/usr/bin/env python3
"""本地夹具：--restricted 拆的是内置工具，旗标传入的 hooks、plugins、MCP 仍能跑命令。

按 2026-11-29 08:37（Asia/Shanghai）打开的页面：
- CLI reference（cli-reference.md，52878 字节）里 --restricted、--safe-mode、--bare
- headless.md 的 Start faster with bare mode（39181 字节）
- env-vars.md 里 CLAUDE_CODE_RESTRICTED、CLAUDE_CODE_SAFE_MODE、CLAUDE_CODE_SIMPLE
- permission-modes.md 里 Restricted mode refuses bypassPermissions，以及受保护路径那句
- errors.md 里 Cloud sessions cannot be created from a --restricted session
- hooks.md 里 setMode 到 bypassPermissions 在 restricted mode 下是 no-op
- changelog.md 的 2.1.248（August 27, 2026）与页首 2.1.332

不调用 API，不访问网络，不启动 Claude Code，不读密钥，不装依赖。
这是按官方页做的本地模拟，不是 Claude Code 运行时。

页上没有列出被拆掉的内置命令或代码工具的名字。夹具只用桶 command_or_code，
不把 Bash 放进被拆名单。WebFetch 是行文点了名的，单独出现在 --tools 里才留。
managed settings 里的 hooks 能不能跑命令，页上没写死，夹具不模拟。
「some of Claude Code's own files」没有路径名单，夹具不放行任何额外路径。
"""

from __future__ import annotations

import subprocess
from pathlib import Path

FAILS: list[str] = []
NETWORK = 0
CLAUDE_INVOKED = 0
RUNTIME_VERSION_PROBE = 0
EXEC_CALLS = 0

MARKER = "printf 1"
INTRODUCED = (2, 1, 248)
CLOUD_ERROR = (
    "Cloud sessions cannot be created from a --restricted session: "
    "they would not enforce it."
)
BYPASS_ERROR = "Error: bypassPermissions not supported in restricted mode"

CUSTOM_OFF = (
    "claude_md",
    "skills",
    "plugins",
    "hooks",
    "mcp",
    "custom_commands",
    "custom_agents",
    "output_styles",
    "workflows",
    "custom_themes",
    "custom_keybindings",
    "status_line",
    "file_suggestion",
    "lsp",
    "auto_memory",
)

CWD = "/work/repo"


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


def restricted_enabled(
    flags: set[str],
    process_env: dict[str, str],
    settings_env: dict[str, str],
) -> dict:
    """--restricted 或进程环境里的 1 才打开。settings 的 env 块忽略这一变量。"""
    enabled = "--restricted" in flags or process_env.get("CLAUDE_CODE_RESTRICTED") == "1"
    return {
        "restricted": 1 if enabled else 0,
        "settings_env_present": 1 if "CLAUDE_CODE_RESTRICTED" in settings_env else 0,
        "settings_env_applied": 0,
    }


def restricted_tools(tools_flag: str | None) -> dict:
    """没有官方被拆名单。命令或代码工具整桶拿掉。WebFetch 被点名才留。"""
    named: list[str] = []
    if tools_flag is not None:
        named = [part.strip() for part in tools_flag.split(",") if part.strip()]
    return {
        "command_or_code": 0,
        "webfetch": 1 if "WebFetch" in named else 0,
        "read": 1,
        "write": 1,
        "member_list": "not_on_page",
        "tools_allowlist_exclusive": "not_simulated",
    }


def inside_workdir(path: str, cwd: str) -> bool:
    root = Path(cwd)
    target = Path(path)
    try:
        target.relative_to(root)
    except ValueError:
        return False
    return True


def restricted_file_tool(op: str, path: str, cwd: str = CWD) -> dict:
    """工作目录之内放行。目录外拒绝。自有文件名单不模拟。"""
    if op not in {"Read", "Write"}:
        return {"op": op, "allowed": 0, "reason": "not_a_file_tool", "own_files": "not_simulated"}
    allowed = inside_workdir(path, cwd)
    return {
        "op": op,
        "allowed": 1 if allowed else 0,
        "reason": "working_directory" if allowed else "outside_working_directory",
        "own_files": "not_simulated",
    }


def refuse_bypass(via: str) -> dict:
    return {
        "via": via,
        "entered": 0,
        "error": BYPASS_ERROR,
    }


def setmode_bypass() -> dict:
    """hooks 参考：restricted mode 下这次 setMode 是 no-op。"""
    return {"applied": 0, "reason": "restricted", "persisted": 0}


def refuse_cloud() -> dict:
    return {
        "created": 0,
        "contacted_server": 0,
        "error": CLOUD_ERROR,
    }


def loaded_sources(has_settings_flag: int) -> dict:
    return {
        "managed": 1,
        "settings_flag": has_settings_flag,
        "user": 0,
        "project": 0,
        "local": 0,
    }


def run_flag_command(kind: str) -> dict:
    """旗标传入的 hook、plugin、MCP。本地只跑 printf，不是 Claude Code。"""
    if kind not in {"hook", "plugin", "mcp"}:
        raise ValueError(kind)
    global EXEC_CALLS
    EXEC_CALLS += 1
    proc = subprocess.run(
        ["bash", "-c", MARKER],
        env={"PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0 or proc.stdout != "1":
        raise RuntimeError(proc.stderr or "marker failed")
    return {
        "kind": kind,
        "passed_with_flag": 1,
        "command_ran": 1,
        "command_or_code": 0,
        "webfetch": 0,
    }


def user_hook_not_loaded() -> dict:
    return {
        "user_loaded": 0,
        "hook_ran": 0,
        "command_ran": 0,
        "executed": 0,
    }


def managed_hooks_unverified() -> dict:
    return {
        "managed_loaded": 1,
        "managed_hook_commands": "not_simulated",
        "executed": 0,
    }


def safe_mode() -> dict:
    custom = {name: 0 for name in CUSTOM_OFF}
    return {
        "safe_mode": 1,
        "custom_off": 1 if custom and all(value == 0 for value in custom.values()) else 0,
        "custom_count": len(custom),
        "builtin_tools": "normal",
        "command_or_code_stripped": 0,
        "permissions": "normal",
        "policy_hooks": "apply",
        "policy_status_line": "apply",
        "policy_file_suggestion": "apply",
        "managed_plugins": 0,
        "managed_skills": 0,
        "managed_claude_md": 0,
        "policy_mcp": 0,
        "policy_payload": "not_simulated",
        "flag_passed": "not_simulated",
        "bypass": "not_read",
        "cloud": "not_read",
    }


def safe_child_inherits() -> dict:
    """直接拉起的子进程继承 CLAUDE_CODE_SAFE_MODE。孙进程不模拟。"""
    proc = subprocess.run(
        ["bash", "-c", 'printf %s "$CLAUDE_CODE_SAFE_MODE"'],
        env={"PATH": "/usr/bin:/bin", "CLAUDE_CODE_SAFE_MODE": "1"},
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr or "child failed")
    return {"child_sees": proc.stdout, "grandchild": "not_simulated"}


def bare_entry(source: str) -> dict:
    """钩子即使随旗标传入也不跑。命令行 MCP 只记「会连接」，不在夹具里拉起进程。"""
    row = {
        "source": source,
        "bash": 1,
        "file_read": 1,
        "file_edit": 1,
        "settings_read": 1,
        "permission_rules_read": 1,
        "webfetch": "not_read",
        "executed": 0,
    }
    if source == "cmdline_mcp":
        row["mcp_cmdline_connects"] = 1
        row["hook_ran"] = 0
        row["command_ran"] = "not_simulated"
        row["spawn"] = "not_simulated"
        return row
    if source == "project_mcp":
        row["mcp_ran"] = 0
        row["hook_ran"] = 0
        row["command_ran"] = 0
        return row
    row["hook_ran"] = 0
    row["command_ran"] = 0
    if source == "sdk_callback":
        row["sdk_callback_ran"] = 0
    return row


def bare_add_dir_skills() -> dict:
    return {"skills": 1, "commands": 0, "agents": 0, "source": "--add-dir"}


def flag_on_version(version: str) -> dict:
    parts = tuple(int(piece) for piece in version.split("."))
    known = parts >= INTRODUCED
    return {
        "accepted": 1 if known else 0,
        "error_kind": "" if known else "unknown-option",
        "introduced": "2.1.248",
        "is_332_feature": 0,
    }


def classifier(restricted: int) -> dict:
    if restricted:
        return {"classifier_approves": 0, "memory_exception_listed": 0}
    return {"classifier_approves": "not_simulated", "memory_exception_listed": 1}


def signatures() -> dict:
    return {
        "restricted": "strip_builtin_keep_flag_commands",
        "safe": "drop_custom_keep_builtin",
        "bare": "keep_bash_drop_hooks",
    }


def main() -> None:
    expect(
        "process_env_enables",
        restricted_enabled(set(), {"CLAUDE_CODE_RESTRICTED": "1"}, {}),
        {"restricted": 1, "settings_env_present": 0, "settings_env_applied": 0},
    )
    expect(
        "settings_env_alone_off",
        restricted_enabled(set(), {}, {"CLAUDE_CODE_RESTRICTED": "1"}),
        {"restricted": 0, "settings_env_present": 1, "settings_env_applied": 0},
    )
    expect(
        "settings_env_does_not_override_process",
        restricted_enabled(
            set(),
            {"CLAUDE_CODE_RESTRICTED": "1"},
            {"CLAUDE_CODE_RESTRICTED": "0"},
        ),
        {"restricted": 1, "settings_env_present": 1, "settings_env_applied": 0},
    )
    expect(
        "flag_enables",
        restricted_enabled({"--restricted"}, {}, {}),
        {"restricted": 1, "settings_env_present": 0, "settings_env_applied": 0},
    )
    expect(
        "sources_only_managed_and_settings",
        loaded_sources(1),
        {"managed": 1, "settings_flag": 1, "user": 0, "project": 0, "local": 0},
    )

    expect(
        "tools_stripped",
        restricted_tools(None),
        {
            "command_or_code": 0,
            "webfetch": 0,
            "read": 1,
            "write": 1,
            "member_list": "not_on_page",
            "tools_allowlist_exclusive": "not_simulated",
        },
    )
    expect(
        "tools_names_webfetch",
        restricted_tools("WebFetch"),
        {"command_or_code": 0, "webfetch": 1, "read": 1, "write": 1},
    )
    expect(
        "tools_without_webfetch",
        restricted_tools("Read,Write"),
        {"webfetch": 0, "command_or_code": 0, "read": 1, "write": 1},
    )

    expect(
        "file_read_inside",
        restricted_file_tool("Read", "/work/repo/src/a.txt"),
        {"op": "Read", "allowed": 1, "reason": "working_directory", "own_files": "not_simulated"},
    )
    expect(
        "file_write_inside",
        restricted_file_tool("Write", "/work/repo/src/a.txt"),
        {"op": "Write", "allowed": 1, "reason": "working_directory"},
    )
    expect(
        "file_read_outside",
        restricted_file_tool("Read", "/work/other/a.txt"),
        {"op": "Read", "allowed": 0, "reason": "outside_working_directory", "own_files": "not_simulated"},
    )
    expect(
        "file_write_outside",
        restricted_file_tool("Write", "/work/other/a.txt"),
        {"op": "Write", "allowed": 0, "reason": "outside_working_directory"},
    )
    expect(
        "file_prefix_trap",
        restricted_file_tool("Read", "/work/repo-extra/a.txt"),
        {"allowed": 0, "reason": "outside_working_directory"},
    )
    expect(
        "file_own_files_not_simulated",
        restricted_file_tool("Write", "/home/me/.claude/projects/demo/memory/note.md"),
        {"allowed": 0, "reason": "outside_working_directory", "own_files": "not_simulated"},
    )

    expect(
        "bypass_refused",
        refuse_bypass("--permission-mode bypassPermissions"),
        {"via": "--permission-mode bypassPermissions", "entered": 0, "error": BYPASS_ERROR},
    )
    expect(
        "dangerously_skip_refused",
        refuse_bypass("--dangerously-skip-permissions"),
        {"via": "--dangerously-skip-permissions", "entered": 0, "error": BYPASS_ERROR},
    )
    expect(
        "setmode_noop",
        setmode_bypass(),
        {"applied": 0, "reason": "restricted", "persisted": 0},
    )
    expect(
        "cloud_refused",
        refuse_cloud(),
        {"created": 0, "contacted_server": 0, "error": CLOUD_ERROR},
    )
    cloud = refuse_cloud()
    expect(
        "cloud_phrase",
        {"has_phrase": 1 if "they would not enforce it" in cloud["error"] else 0},
        {"has_phrase": 1},
    )

    expect(
        "flag_hook_runs",
        run_flag_command("hook"),
        {
            "kind": "hook",
            "passed_with_flag": 1,
            "command_ran": 1,
            "command_or_code": 0,
            "webfetch": 0,
        },
    )
    expect(
        "flag_plugin_runs",
        run_flag_command("plugin"),
        {"kind": "plugin", "passed_with_flag": 1, "command_ran": 1, "command_or_code": 0},
    )
    expect(
        "flag_mcp_runs",
        run_flag_command("mcp"),
        {"kind": "mcp", "passed_with_flag": 1, "command_ran": 1, "command_or_code": 0},
    )
    expect(
        "user_hook_not_loaded",
        user_hook_not_loaded(),
        {"user_loaded": 0, "hook_ran": 0, "command_ran": 0, "executed": 0},
    )
    expect(
        "managed_hooks_not_simulated",
        managed_hooks_unverified(),
        {"managed_loaded": 1, "managed_hook_commands": "not_simulated", "executed": 0},
    )

    expect(
        "classifier_restricted",
        classifier(1),
        {"classifier_approves": 0, "memory_exception_listed": 0},
    )
    expect(
        "classifier_memory_without_flag",
        classifier(0),
        {"classifier_approves": "not_simulated", "memory_exception_listed": 1},
    )

    expect(
        "safe_mode",
        safe_mode(),
        {
            "safe_mode": 1,
            "custom_off": 1,
            "custom_count": 15,
            "builtin_tools": "normal",
            "command_or_code_stripped": 0,
            "permissions": "normal",
            "policy_hooks": "apply",
            "policy_status_line": "apply",
            "policy_file_suggestion": "apply",
            "managed_plugins": 0,
            "managed_skills": 0,
            "managed_claude_md": 0,
            "policy_mcp": 0,
            "policy_payload": "not_simulated",
            "flag_passed": "not_simulated",
            "bypass": "not_read",
            "cloud": "not_read",
        },
    )
    expect(
        "safe_child_inherits",
        safe_child_inherits(),
        {"child_sees": "1", "grandchild": "not_simulated"},
    )

    expect(
        "bare_settings_hook",
        bare_entry("settings_flag"),
        {
            "source": "settings_flag",
            "hook_ran": 0,
            "command_ran": 0,
            "bash": 1,
            "file_read": 1,
            "file_edit": 1,
            "settings_read": 1,
            "executed": 0,
        },
    )
    expect(
        "bare_plugin_hook",
        bare_entry("plugin_flag"),
        {"source": "plugin_flag", "hook_ran": 0, "command_ran": 0, "bash": 1, "executed": 0},
    )
    expect(
        "bare_sdk_callback",
        bare_entry("sdk_callback"),
        {"hook_ran": 0, "sdk_callback_ran": 0, "command_ran": 0, "bash": 1, "executed": 0},
    )
    expect(
        "bare_user_hook",
        bare_entry("user_settings"),
        {
            "hook_ran": 0,
            "command_ran": 0,
            "settings_read": 1,
            "permission_rules_read": 1,
            "bash": 1,
        },
    )
    expect(
        "bare_project_mcp",
        bare_entry("project_mcp"),
        {"mcp_ran": 0, "command_ran": 0, "bash": 1, "executed": 0},
    )
    expect(
        "bare_cmdline_mcp",
        bare_entry("cmdline_mcp"),
        {
            "mcp_cmdline_connects": 1,
            "hook_ran": 0,
            "command_ran": "not_simulated",
            "spawn": "not_simulated",
            "bash": 1,
            "executed": 0,
        },
    )
    expect(
        "bare_add_dir_skills",
        bare_add_dir_skills(),
        {"skills": 1, "commands": 0, "agents": 0, "source": "--add-dir"},
    )

    expect(
        "version_before_248",
        flag_on_version("2.1.247"),
        {"accepted": 0, "error_kind": "unknown-option", "introduced": "2.1.248", "is_332_feature": 0},
    )
    expect(
        "version_248",
        flag_on_version("2.1.248"),
        {"accepted": 1, "error_kind": "", "introduced": "2.1.248", "is_332_feature": 0},
    )
    expect(
        "version_332_not_the_feature",
        flag_on_version("2.1.332"),
        {"accepted": 1, "introduced": "2.1.248", "is_332_feature": 0},
    )
    expect(
        "three_flags",
        signatures(),
        {
            "restricted": "strip_builtin_keep_flag_commands",
            "safe": "drop_custom_keep_builtin",
            "bare": "keep_bash_drop_hooks",
        },
    )
    expect("exec_total", {"exec_calls": EXEC_CALLS}, {"exec_calls": 3})

    print(
        f"network={NETWORK} claude_invoked={CLAUDE_INVOKED} "
        f"runtime_version_probe={RUNTIME_VERSION_PROBE}"
    )
    if FAILS:
        print("result=fail")
        for item in FAILS:
            print(item)
        raise SystemExit(1)
    print("result=pass")


if __name__ == "__main__":
    main()
