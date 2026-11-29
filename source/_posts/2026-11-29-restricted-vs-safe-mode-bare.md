---
title: "别把 `--restricted` 当成命令跑不了：拆的是内置工具，旗标传入的 hooks、plugins、MCP 照样能跑"
date: 2026-11-29 10:00:00
updated: 2026-11-29 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - restricted
  - 评测
  - 控制环
description: "`--restricted` 是评测隔离，不是禁命令。它拆掉内置跑命令的工具和 WebFetch，但旗标传入的 hooks、plugins、MCP 照样能跑；不要和 --safe-mode、--bare 混成一道闸。"
draft: false
---

评测 harness 在共享机器上加上 `--restricted`，常常是想让这一次 `claude` 不要再跑命令，也不要去读这台机器上的 user 和 project 设置。命令行若同时带了 `--settings`、`--plugin-dir` 或 `--mcp-config`，传进去的 hook、plugin、MCP 照样能执行。官方把这句写进了 CLI 说明。

`--restricted`，或进程环境里的 `CLAUDE_CODE_RESTRICTED=1`，是给评测 harness 的进程模式。它拆掉 `WebFetch`，以及内置里会跑命令或代码的工具。内置文件工具限制在工作目录，再加上 Claude Code 自己的一部分文件。设置只加载 managed settings 和 `--settings`。`bypassPermissions` 与新建 cloud session 会被拒绝。要留住某一个被拆掉的工具，得在 `--tools` 里单独写上它的名字。从 v2.1.248 起才有这面旗标。

排障坏配置走 `--safe-mode`。脚本化或 SDK、并且这次不需要钩子，走 `--bare`。三面旗标各管一层。

我在 2026-11-29 08:37（Asia/Shanghai）用 curl 取了 [CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，52878 字节）、[headless](https://code.claude.com/docs/en/headless)（`headless.md`，39181 字节）、[环境变量](https://code.claude.com/docs/en/env-vars)（`env-vars.md`，194278 字节）、[权限模式](https://code.claude.com/docs/en/permission-modes)（`permission-modes.md`，121942 字节）、[错误页](https://code.claude.com/docs/en/errors)（`errors.md`，652432 字节）、[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，301929 字节）和 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1445423 字节）。`cli-reference.md` 与当天早读快照字节相同，和 11 月 28 日那份 52983 字节的快照不同。`headless.md` 与当天早读快照字节相同。changelog 的字节数与 11 月 28 日这篇记录的 1445423 相同，页首没有改版本。同一轮向 GitHub releases/latest 核对，tag 仍是 [v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332)，`published_at` 是 2026-11-25T01:32:14Z，北京时间 2026-11-25 09:32。不是 draft，也不是 prerelease。changelog 页首同为 **2.1.332**，日期 November 25, 2026。没有跑 Claude Code，没有配真实 hook、MCP 或评测作业。

这不是 2.1.332 的新旗标，也不是今天发布的能力。changelog 在 **2.1.248**（August 27, 2026）的 Added 里写了 `--restricted`。2.1.332 的 Added 不改写这面旗标。今天的新闻是文档把边界写清楚了。

[11 月 28 日](https://cfireworks.github.io/2026/11/28/2026-11-28-directoryadded-vs-sessionstart/) 分的是目录怎么加进来：启动 `--add-dir` 归 `SessionStart`，中途 `/add-dir` 才是 `DirectoryAdded`。今天不重写钩子时序。[11 月 3 日](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/) 已经把权限模式和爆炸半径分开。今天这刀切在评测模式这面旗标：它拆的是默认工具集和本机 user、project、local 设置。进程里不因此就没有任何东西能跑命令。

<!-- more -->

## 今天这行改了哪几句

11 月 28 日的 `--restricted` 行还把用途写成：an evaluation harness drives `claude` on a shared machine and Claude Code must not run commands or read that machine's user and project settings。今天这行改成 Restricted mode for evaluation harnesses，并加上一句：Hooks, plugins, and MCP servers you pass with flags can still run commands。

文件工具从 working directories 写成 working directories and some of Claude Code's own files。要留住被拆的工具，句子是 To keep a removed tool, name it individually in `--tools`。loads only managed settings and `--settings`、拒绝 `bypassPermissions`、拒绝新建 cloud session、Requires v2.1.248 or later，这些在昨天的 CLI 行里已经有。

8 月 changelog 的介绍是：removes the built-in tools that run commands or code and `WebFetch` (unless named in `--tools`), keeps file tools inside the working directory, refuses `bypassPermissions`, and ignores user, project and local settings files。那是功能写进来时的说法。现行边界以今天的 CLI 行为准。ignores user, project and local settings files 和 loads only managed settings and `--settings` 对得上「不读 user、project、local」。some of Claude Code's own files 是后来补上的，8 月那行没有。旗标仍能跑命令，也是今天这行才写明的。

`must not run commands` 不再是当前官方表述。共享机器上的评测仍是这面旗标的场景，官方不再用「不能跑命令」概括它。

## 启动之后拆的是哪一层

```mermaid
flowchart TD
  EnvFile["settings 的 env 块写 CLAUDE_CODE_RESTRICTED"] --> Ignore["被忽略，打不开 restricted"]
  Flag["--restricted 或进程里的 CLAUDE_CODE_RESTRICTED=1"] --> Strip["拆掉内置命令或代码工具和 WebFetch"]
  Strip --> Files["文件工具限在工作目录，另有 Claude Code 自己的部分文件"]
  Flag --> Src["只加载 managed settings 与 --settings"]
  Flag --> Deny["拒绝 bypassPermissions 和新的 cloud session"]
  Flag --> Seam["旗标传入的 hooks、plugins、MCP"]
  Seam --> Run["仍能跑命令"]
```

旁路在图的下沿。模式已经打开，内置的命令工具不在了，旗标带进来的入口还能执行。这是 CLI 行自己写的，不是从「评测」两个字推出来的。

## 三面旗标

| 维度 | `--restricted` | `--safe-mode` | `--bare` |
| --- | --- | --- | --- |
| 设计目的 | 评测 harness 的 restricted mode | 关掉定制，排障坏配置 | 脚本化和 SDK，且这次不需要钩子，用来加快启动 |
| 内置跑命令的工具 | 拆掉 built-in tools that run commands or code，以及 `WebFetch`。要留住被拆的某一个，在 `--tools` 里单独点名 | 内置工具照常。Authentication、model selection、permissions 也照常。页上没有点名 Bash | 点名仍有 Bash、file read、file edit。`WebFetch` 未核实 |
| 旗标传入的 hooks / plugins / MCP | 仍能跑命令。原文限定是 you pass with flags | 页上没有和上面那句或 bare 那句对得上的专句。未核实 | `--settings` 传入的 hooks、旗标加载的插件 hooks、Agent SDK hook callbacks 都不跑 |
| user / project / local | 不加载。只加载 managed settings 与 `--settings` | 页上没写成整份跳过。permissions work normally。整份是否不读：未核实 | 仍读 settings files 和其中的 permission rules。`~/.claude/settings.json` 里的 hook 不跑 |
| 托管策略 | managed settings 在加载范围内。里面的 hooks 能不能跑命令：未核实 | 托管政策仍适用，含 policy hooks、status line、file-suggestion。managed plugins、managed skills、managed CLAUDE.md、policy MCP 不加载 | 打开的 bare 节没有这句。未核实 |
| `bypassPermissions` | 拒绝。`setMode` 到这个模式是 no-op。分类器不能放行受保护路径写入 | 页上写 permissions work normally，没有拒绝或放行的专句。未核实 | 打开的 bare 节和 CLI 行没有这句。未核实 |
| 新建 cloud session | 客户端直接拒绝，不联系服务器 | 未核实 | 未核实 |
| 环境变量 | `CLAUDE_CODE_RESTRICTED=1` 等价。settings 的 `env` 块里忽略。v2.1.248+ | `CLAUDE_CODE_SAFE_MODE=1` 等价。直接拉起的子进程会继承 | `CLAUDE_CODE_SIMPLE=1` 等价于 `--bare` |
| 例子 | `claude --restricted -p "query"` | `claude --safe-mode` | `claude --bare -p "query"` |

`--bare` 的 CLI 行还写：用 `--add-dir` 传入的目录，技能仍然加载。headless 补了一句，那个目录的 `.claude/commands/` 和 `.claude/agents/` 仍跳过。这和钩子不是一回事。同一节还写，`--bare` 会在以后的版本里变成 `-p` 的默认。那是预告，不是今天这面旗标的行为。后台任务、系统提醒、OAuth 这几段不在这篇展开。

## `--restricted` 的契约

打开方式只有两条。旗标 `--restricted`，或进程环境 `CLAUDE_CODE_RESTRICTED=1`。环境变量那一行写明：Claude Code ignores this variable in a settings file's `env` block。同一页的 Precedence 说，少数变量是特例，以变量自己那一行为准。settings 的 `env` 块在多数情况下会盖过 shell。这一行把 `CLAUDE_CODE_RESTRICTED` 排除在外。写进 `settings.json`，包括 `--settings` 指向的那份文件，也打不开模式。我没有再打开 settings reference 的忽略名单。若那页和这一行措辞不同，以今天打开的 env-vars 这一行为准。

v2.1.248 之前没有这面旗标。错误页写：更早版本会把它当成 unknown-option。页上没有给出那句报错的全文。夹具只记种类，不编句子。2.1.332 接受这面旗标，是因为它晚于 2.1.248，不是因为 2.1.332 才加入。

被拆的范围，今天的行文就是 `WebFetch` 和 built-in tools that run commands or code。页上没有 Bash、PowerShell、Monitor 这样的名单。我不补。要留住被拆的某一个，在 `--tools` 里写下那个工具自己的名字。`WebFetch` 是行文点了名的，可以单独写它。命令或代码工具那一桶没有成员名单，夹具不挑一个名字去演示「点名恢复」。

文件工具的句子是：Confines built-in file tools to the working directories and some of Claude Code's own files。工作目录外的 `Read` 和 `Write`，按前半句是被限制的。some of Claude Code's own files 没有路径名单。未核实。夹具不放行任何额外路径，也不把「目录外一律拒绝」说成官方连那些自有文件也拒绝。

`bypassPermissions` 在这面旗标下会被拒绝。权限页的原文报错是 `Error: bypassPermissions not supported in restricted mode`。`--dangerously-skip-permissions` 是页上点名的一种打开方式。要保留 bypass，就不要带 `--restricted` 或 `CLAUDE_CODE_RESTRICTED`。hooks 参考里，`setMode` 到 `bypassPermissions` 在 restricted mode 下是 no-op。点到即可。`bypassPermissions` 不会作为 `defaultMode` 被写进设置，这是同一段 NOTE 的后一句，不单属于 restricted。

受保护路径那张表后面有一句：In a session started with `--restricted`，the classifier can't approve protected-path writes。项目 auto memory 与 subagent memory 的 Markdown 例外，原文限定在 a session started without `--restricted`。例子路径是 `~/.claude/projects/<project>/memory/` 和 `.claude/agent-memory/`。整张表不抄。夹具只记 `classifier_approves=0`、`memory_exception_listed=0`，不模拟某条路径写不写得进。

新建 cloud session 的原因写在错误页：新会话会跑在 restricted 进程之外，wouldn't enforce restricted mode。客户端在联系服务器之前就拒绝，不会创建会话。文案是：

```text
Cloud sessions cannot be created from a --restricted session: they would not enforce it.
```

任务继续在本地这个 restricted 会话里跑。若必须建 cloud session，另开一个不带 `--restricted` 的会话再创建。

旗标传入的那条缝，原文是 Hooks, plugins, and MCP servers you pass with flags can still run commands。`--settings`、`--plugin-dir`、`--mcp-config` 都是旗标。user、project、local 设置不在加载范围内，只住在那些文件里的 hook 不会作为已加载的配置跑起来。managed settings 会加载。里面的 hooks 在 restricted 下能不能跑命令，页上没有写死。未核实。夹具不模拟。

模式是否打开，和旗标旁路是否执行，在夹具里是两个函数。`MARKER` 是 `printf 1`。第二个函数只在「已经 restricted、而且入口是旗标传入」时调用。

```python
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
```

```python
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
```

`command_ran=1` 的同时 `command_or_code=0`。内置那一桶是空的，旁路仍然执行了一次本地命令。

## 另外两面不要叠成同一道闸

`--safe-mode` 关掉的是定制：CLAUDE.md、skills、plugins、hooks、MCP servers、custom commands and agents、output styles、workflows、custom themes、custom keybindings、status line and file-suggestion commands、LSP servers、auto memory。内置工具还在。它和 `--bare` 的差别，CLI 行写在 Authentication, model selection, built-in tools, and permissions work normally。托管政策仍适用，包括 policy-configured hooks、status line、file-suggestion。managed plugins、managed skills、managed CLAUDE.md、policy-configured MCP servers 不加载。用途是排障，也包括看一条定制是不是自动模型回退的原因。它设置 `CLAUDE_CODE_SAFE_MODE`。直接拉起的子进程会继承这个变量。

页上没有写 `--safe-mode` 拒绝 `bypassPermissions`，也没有写它拒绝 cloud session。这两格是未核实。旗标传入的 hooks 在 safe mode 下跑不跑，也没有 restricted 或 bare 那种专句。未核实。

`--bare` 跳过 hooks、skills、custom commands、subagents、installed plugins、MCP servers、auto memory、CLAUDE.md 的自动发现，让脚本化调用启动更快。设置文件和权限规则仍会读。`~/.claude/settings.json` 里的 hook，以及项目 `.mcp.json` 里的 MCP，不会跑。今天这页的关键句是：即使用 `--settings` 传入 hooks，或用旗标加载的插件带了 hooks，bare mode 里钩子也不跑。Agent SDK hook callbacks 也不跑。Don't use bare mode for a run that needs these hooks。推荐句收成 scripted and SDK calls that don't need hooks。

bare 留下的工具，页上点了名：Bash、file read、file edit。这和 restricted「拆掉会跑命令的内置工具」是反着的两层。restricted 拆内置命令工具，旗标传入的 hooks 还能跑命令。bare 留着 Bash，钩子即使传入也不跑。

命令行传入的 MCP 在 bare 里仍会连接。那是 headless 写的 only servers supplied on the command line connect。夹具把这一格记成 `mcp_cmdline_connects=1`，不在本地拉起进程，也不把它写成 `command_ran=0`。项目 `.mcp.json` 那一份则是不会跑。

## 用的时候按层问

共享机器上的评测作业，用 `--restricted` 拆掉内置的命令或代码工具和 `WebFetch`，并且不加载本机 user、project、local 设置。它不保证进程里没有任何东西能跑命令。

评测命令还要传 `--settings`、`--plugin-dir` 或 `--mcp-config` 时，先问这些入口会不会把命令能力带回来。

不要把 `CLAUDE_CODE_RESTRICTED=1` 写进 settings 的 `env` 块指望它生效。要开这个模式，用旗标，或放进真正的进程环境。

需要 cloud session，就不要从 restricted 会话里开。客户端会直接拒绝。另开一个不带这面旗标的会话再创建。

要留住 `WebFetch`，在 `--tools` 里写下 `WebFetch`。命令或代码工具的名字，页上没有名单，不要自己补全之后当成官方行为。

排障用 `--safe-mode`。定制关掉，内置工具还在。托管政策里的 hooks 仍可能适用。

脚本化或 SDK、并且不需要钩子，用 `--bare`。需要 `--settings` 里的钩子、插件钩子或 Agent SDK 的 hook callback，就不要用 bare。

三面旗标不要叠着当同一道闸。restricted 拆的是内置工具集和本机设置源。safe mode 拆的是定制。bare 拆的是自动发现，并且连你传进去的钩子也不跑。

## 夹具走的是文档，不是一次真实评测

`python3 demos/restricted-vs-safe-mode-bare/run_demo.py` 在本地把上面这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。同一行之前是 `network=0`、`claude_invoked=0`、`runtime_version_probe=0`。没有跑 Claude Code，没有把脚本放进 settings。本地命令只有 `printf`，环境里只有 `PATH`。

| 夹具 | 断言 |
| --- | --- |
| `process_env_enables` / `flag_enables` | `restricted=1`，`settings_env_applied=0` |
| `settings_env_alone_off` | 只有 settings 的 `env` 块时 `restricted=0` |
| `settings_env_does_not_override_process` | 进程环境已是 `1`，settings 写成 `0` 仍是 `restricted=1` |
| `sources_only_managed_and_settings` | `managed=1`，`settings_flag=1`，`user=0`，`project=0`，`local=0` |
| `tools_stripped` | `command_or_code=0`，`webfetch=0`，`read=1`，`write=1`，`member_list=not_on_page` |
| `tools_names_webfetch` | `--tools WebFetch` 之后 `webfetch=1`，桶仍是 0 |
| `tools_without_webfetch` | 只写 `Read,Write` 时 `webfetch=0` |
| `file_read_outside` / `file_write_outside` | `allowed=0`，`reason=outside_working_directory`，`own_files=not_simulated` |
| `file_prefix_trap` | `/work/repo-extra` 不算在 `/work/repo` 内 |
| `bypass_refused` / `setmode_noop` | `entered=0`，`applied=0`，报错是权限页那句 |
| `cloud_refused` | `created=0`，`contacted_server=0`，文案含 `they would not enforce it` |
| `flag_hook_runs` / `flag_plugin_runs` / `flag_mcp_runs` | `command_ran=1`，`command_or_code=0`。三次之外 `exec_calls=3` |
| `user_hook_not_loaded` | `user_loaded=0`，`command_ran=0` |
| `managed_hooks_not_simulated` | `managed_loaded=1`，`managed_hook_commands=not_simulated` |
| `classifier_restricted` | `classifier_approves=0`，`memory_exception_listed=0` |
| `safe_mode` | `custom_off=1`，`custom_count=15`，`builtin_tools=normal`，`command_or_code_stripped=0`，`policy_hooks=apply`，`flag_passed=not_simulated` |
| `safe_child_inherits` | 子进程 `child_sees=1`，`grandchild=not_simulated` |
| `bare_settings_hook` / `bare_plugin_hook` / `bare_sdk_callback` | `hook_ran=0`，`command_ran=0`，`bash=1` |
| `bare_cmdline_mcp` | `mcp_cmdline_connects=1`，`spawn=not_simulated`，不记成 `command_ran=0` |
| `version_332_not_the_feature` | `introduced=2.1.248`，`is_332_feature=0` |

`hooks.md` 今天是 301929 字节，和 11 月 28 日那篇记录的字节不同。我只核对了 `setMode` 在 restricted mode 下是 no-op 那句。同日还有别的修订，这篇不写。

## 评测隔离拆的是默认工具集

控制环里，「评测隔离」拆的是默认工具集和本机 user、project、local 设置源，不是进程级禁命令。旗标传入的 hooks、plugins、MCP 仍能跑命令。这是今天的 CLI 行自己写上的边界。`--safe-mode` 和 `--bare` 各管定制和启动发现，不要和这面旗标叠成同一道闸。

## 扩展阅读

* [CLI reference：`--restricted` / `--safe-mode` / `--bare`](https://code.claude.com/docs/en/cli-reference#cli-flags)
* [Headless：Start faster with bare mode](https://code.claude.com/docs/en/headless#start-faster-with-bare-mode)
* [环境变量：`CLAUDE_CODE_RESTRICTED`](https://code.claude.com/docs/en/env-vars)
* [权限模式：Restricted mode refuses bypassPermissions](https://code.claude.com/docs/en/permission-modes#restricted-mode-refuses-bypasspermissions)
* [权限模式：Protected paths](https://code.claude.com/docs/en/permission-modes#protected-paths)
* [错误页：不能从 restricted 会话创建 cloud session](https://code.claude.com/docs/en/errors#cloud-sessions-cannot-be-created-from-a-restricted-session)
* [Hooks reference：Permission update entries](https://code.claude.com/docs/en/hooks#permission-update-entries)
* [changelog](https://code.claude.com/docs/en/changelog) / [release v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332) / [v2.1.248 所在 changelog](https://code.claude.com/docs/en/changelog)
* [别把权限模式当成隔离](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/)
* [别把启动加目录当成中途钩](https://cfireworks.github.io/2026/11/28/2026-11-28-directoryadded-vs-sessionstart/)

## 讨论

评测命令里是否还带了 `--settings`、`--plugin-dir` 或 `--mcp-config`？带了的话，restricted 拆掉的内置工具并不覆盖这些入口。我没有生产评测作业。夹具按 2026-11-29 08:37 打开的参考页模拟，不探测本机 Claude Code 版本。
