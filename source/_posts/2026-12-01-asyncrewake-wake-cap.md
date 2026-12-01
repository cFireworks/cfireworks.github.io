---
title: "别把 asyncRewake 的 exit 2 当成无限叫醒：连醒 8 次就停，改的是同一个 STOP_HOOK_BLOCK_CAP"
date: 2026-12-01 10:00:00
updated: 2026-12-01 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - asyncRewake
  - 控制环
description: "不要把 asyncRewake 的 exit 2 当成可以无限叫醒 Claude。连续叫醒在 8 次后停，改上限的是已经管着 Stop / SubagentStop 的 CLAUDE_CODE_STOP_HOOK_BLOCK_CAP。"
draft: false
---

有人给后台检查配了 `asyncRewake`。脚本一失败就 `exit 2`，指望 Claude 立刻回来修。第一次确实会醒。脚本很快又带着 2 退出，会不会一醒再醒，直到有人来打断？

2.1.333 的答案是：这种连续叫醒会在 8 次后停。改这个数字的，是已经管着 Stop / SubagentStop 的同一个环境变量 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。

不要把 `asyncRewake` 的 exit 2 当成可以无限叫醒 Claude。普通 `async: true` 在会话空闲时会等到下一次用户交互。`asyncRewake` 在 exit 2 时，即使空闲也会立刻叫醒。叫醒有上限。今天的环境变量页和 Hooks reference 仍只写 Stop / SubagentStop。不能据此以为 `asyncRewake` 没有上限。

我在 2026-12-01 08:29:32–08:29:33（Asia/Shanghai）打开了 [Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，301923 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67454 字节）、[changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1481433 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，52878 字节）、[llms.txt](https://code.claude.com/docs/llms.txt)（53591 字节）和 [环境变量](https://code.claude.com/docs/en/env-vars)（`env-vars.md`，194199 字节）。同一轮向 GitHub `releases/latest` 核对，tag 是 [v2.1.333](https://github.com/anthropics/claude-code/releases/tag/v2.1.333)，`published_at` 是 `2026-11-30T22:30:49Z`，北京时间 2026-12-01 06:30:49。不是 draft，也不是 prerelease。tag 端点读到同一组字段。changelog 页首同为 **2.1.333**，日期 November 30, 2026。没有跑 Claude Code，没有配真实 hook。夹具是本地模拟。`llms.txt` 和 CLI reference 只核对了字节，没有用它们改写契约。CLI 的字节数与[昨天](https://cfireworks.github.io/2026/11/30/2026-11-30-hook-types/)记下的 52878 相同。昨天文章记下的 `hooks.md`、`hooks-guide.md`、`changelog.md`、`llms.txt` 分别是 301929、67092、1445423、53605 字节。今天这四份的字节数变了。我没有做逐字节 diff，下面的契约以这次打开的句子为准。

昨天那篇的版本号是 2.1.332。今天打开的页首已经是 2.1.333。控制环弧 A 刚写完五种 hook type，其中点过两句：`async: true` 只属于 command，拦不住已经完成的动作；`asyncRewake` 仍强制 timeout，exit 2 在空闲时也会叫醒。昨天停在「能叫醒」。今天补的是上限。

`asyncRewake` 不是 2.1.333 新加的字段。我在 changelog 里搜这个名字，只有 **2.1.287** 和 **2.1.333** 两行，没有 “Added asyncRewake”。今天新的是连续叫醒上限。

<!-- more -->

## 空闲时谁会醒，醒了几次会停

```mermaid
flowchart TD
  Fire["事件开火"] --> Kind{"command hook"}
  Kind --> Sync["同步"]
  Kind --> Plain["async true"]
  Kind --> Rewake["asyncRewake"]
  Sync --> SyncIdle["空闲时这条已经结束"]
  Plain --> Wait["exit 2 也等到下次交互"]
  Rewake --> Code{"exit code"}
  Code -->|2| Now["立刻叫醒"]
  Code -->|其他| Wait2["等到下次交互"]
  Now --> Streak["叫醒计数"]
  Streak --> Ninth["默认第 9 次不再叫醒"]
  StopEv["Stop / SubagentStop"] --> Cont["另一条续轮计数"]
  Cont --> Override["默认第 9 次拦截被覆盖"]
  Var["CLAUDE_CODE_STOP_HOOK_BLOCK_CAP"] -.-> Streak
  Var -.-> Cont
```

图上的「第 9 次」按默认 8 来画。把变量设成比 8 大的数，两条线都往后挪。changelog 对 `asyncRewake` 用的词是 changes it。设为 `0` 只在 Stop / SubagentStop 的条目里写了会关掉上限，图上不画叫醒那一侧。

事件开火之后，先看这笔 handler 是不是 command。`async` 和 `asyncRewake` 都在 [Command hook fields](https://code.claude.com/docs/en/hooks#command-hook-fields) 里。后台那一节写，`async: true` 只出现在 `type: "command"` 上。HTTP、`mcp_tool`、prompt、agent，我没有读到这两个字段。昨天已经写过这四种不要写成也能 async。今天不重写五种 type。

同步 command 会让 Claude 等到它结束。会话空闲时，这条路径已经走完，不是再把 Claude 叫起来。

普通 `async: true` 在后台跑，Claude 继续干活。跑起来之后不再强制 `timeout`。输出在下一轮对话才交给 Claude。会话空闲，就等到下一次用户交互。exit 2 也不例外。`decision`、`permissionDecision`、`continue` 没有效果，要控制的动作已经完成。`onFailure` 对带 `async` 或 `asyncRewake` 的 command 没有效果。

`asyncRewake` 也在后台跑，并且仍然强制 `timeout`。字段说明写：exit code 2 时叫醒 Claude。hook 的 stderr，若 stderr 为空则用 stdout，作为 system reminder 交给 Claude，让它能对长时间后台失败作出反应。[Limitations](https://code.claude.com/docs/en/hooks#limitations) 写了空闲时的例外：带 `asyncRewake` 的 hook 以 exit code 2 退出时，即使会话空闲也会立刻叫醒。其他退出码仍走到下一次用户交互。叫醒不是把已经发生的动作改回去。

叫醒计数和续轮计数是两条。默认都是前 8 次会叫醒或续轮，第 9 次停住。改数字的变量同名。Stop / SubagentStop 走的是续轮。后台检查在空闲会话里把 Claude 叫起来，是 `asyncRewake` 那一条。

## 同是 exit 2，四列分开看

| 维度 | 同步 command 的 exit 2 | `async: true` 的 exit 2 | `asyncRewake` 的 exit 2 | Stop / SubagentStop 的拦截 |
| --- | --- | --- | --- | --- |
| 已经发生的动作 | 看事件。`PreToolUse` 拦的是还没执行的工具调用。`PostToolUse` 上工具已经跑完，stderr 交给 Claude | 不挡。动作已经完成 | 不挡。叫醒不把动作改回去 | 拦的是这一轮结束，不撤销已经发生的工具调用 |
| 空闲时立刻叫醒 | 同步 hook 会让 Claude 等到结束 | 不叫醒。等到下一次用户交互 | exit 2 立刻叫醒。其他退出码仍等待 | 续轮。会话是要停 |
| 今天文档写的上限 | 退出码表没有写连续次数上限 | 没有写叫醒上限 | changelog 写连续 8 次后停。上限章节没写它 | Stop input：连续续轮 8 次后，下一次拦截被覆盖。环境变量页把 SubagentStop 也点了名 |
| 上限从哪一版开始 | 未核实 | 未核实 | **2.1.333**（November 30, 2026） | **2.1.143**（May 15, 2026） |
| 改上限的变量 | 参考页没写 | 参考页没写 | changelog 写这个变量 changes it | 同一个变量。设为 `0` 关掉上限，写在 Stop / SubagentStop 的条目里 |
| 参考页写全了吗 | 按事件写了 exit 2 的效果 | 写了不挡，也写了空闲时等待 | 叫醒写了。连续 8 次只在 changelog | Stop 的 8 次、`stop_hook_active`、调用工具重置，写在 Stop input 和指南 |

[Exit code 2 behavior per event](https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event) 把同步 exit 2 按事件拆开。`PreToolUse` 拦住工具调用。`PostToolUse` 拦不住，工具已经跑完。`Stop` 不让 Claude 停，对话继续。`SubagentStop` 不让子代理停。`TeammateIdle` 不让队友闲下来。这几行用来对照。`asyncRewake` 的 exit 2 不在这张表里，它写在后台 Limitations，那是叫醒。

## 最容易写错的几条缝

`asyncRewake` 不是今天才出现的字段。**2.1.287**（October 1, 2026）有一条修复：脚本文件缺失时，带 `asyncRewake` 的 hook 反复用 “found issues” 叫醒，后来只报告一次。那条修的是缺文件。快速 exit 2 的循环是 2.1.333 才写上的。字段的 Added 行我没有搜到。首发版本未核实，不编。

今天 changelog **2.1.333** 的 Fixed 是这句：

> Fixed an `asyncRewake` hook that keeps exiting quickly with code 2 waking Claude in an endless loop; wakes now stop after 8 in a row (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` changes it)

修的是快速反复 exit 2 造成的无限叫醒。叫醒在连续 8 次后停。页上没有写「慢一点的 exit 2 就不受这 8 次约束」。这条例外我不补。怎样才算把 in a row 断开，changelog 没写。未核实。

Stop 的 8 次是旧契约。[Stop input](https://code.claude.com/docs/en/hooks#stop-input) 今天仍这样写：stop hooks 连续续轮八次之后，下一次拦截会被覆盖，轮次结束。连续续轮计数在 Claude 每次调用工具时重置。提高上限，设 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。`stop_hook_active` 为 `true`，表示 Claude Code 已经因为 stop hook 在续轮。用 `additionalContext` 给建议时，同样走这套循环保护。

「调用工具就重置」只出现在 Stop input。不要写到 `asyncRewake` 头上。SubagentStop 自己那一节没有把这句再写一遍。环境变量页点了 SubagentStop 的名，点的是可以拦住结束的次数，不是工具调用重置。夹具不把重置套到 SubagentStop 上，也不套到 `asyncRewake` 上。

[Hooks guide](https://code.claude.com/docs/en/hooks-guide#stop-hook-hits-the-block-cap) 的 “Stop hook hits the block cap” 仍只写 Stop。Claude 一直工作却停不下来，然后轮次以警告结束，大意是 Stop hook 连续拦截太多次。覆盖条件写的是：连续拦截八次，且中间 Claude 没有工具调用。指南建议读 `stop_hook_active`，为 `true` 时提前 exit 0，让 Claude 停下来。这句警告没有加引号。我把它当成指南的转述，不当成可以复制的 UI 原文。`asyncRewake` 撞上限时用户或 Claude 会看到什么，这几页没写。未核实。

环境变量页今天的原文把主语限定在两种事件上：

> Maximum number of consecutive times a Stop or SubagentStop hook may block the turn from ending before Claude Code overrides it and ends the turn anyway (default: 8). Set to `0` to disable the cap.

「Set to `0` to disable the cap」写在 Stop / SubagentStop 的描述里。2.1.333 只说这个变量 changes it。设为 `0` 会不会也关掉 `asyncRewake` 的叫醒上限，未核实。这句不套到 `asyncRewake` 上。

变量名叫 `STOP_HOOK_BLOCK_CAP`。参考页的上限章节也只点名 Stop / SubagentStop。运行时行为以 changelog 2.1.333 为准：它也改 `asyncRewake` 的叫醒上限。参考页还没改。看环境变量页时，不要因为条目没写 `asyncRewake`，就以为后台叫醒没有上限。

[11 月 16 日](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/)和 [11 月 2 日](https://cfireworks.github.io/2026/11/02/2026-11-02-goal-vs-stop-hook/)写的是 Stop 这一轮怎么停。exit 2 和 `decision: "block"` 都是续轮。上限从 2.1.143 就有。changelog 那行写：连续拦截会永远循环的问题修掉了，八次之后轮次带着警告结束。不要写成 2.1.333 才给 Stop 加上限。今天不重写 Stop 事件本身。

[11 月 18 日](https://cfireworks.github.io/2026/11/18/2026-11-18-teammateidle/)写过：`TeammateIdle` 上 exit 2 才留得住，`continue: false` 是放它闲下来。那是另一处 exit 2。今天的环境变量条目没有点它的名。不把它写成 2.1.333 这条上限里的一员。

[11 月 19 日](https://cfireworks.github.io/2026/11/19/2026-11-19-subagentstart-vs-subagentstop/)写过子代理开工和收工。SubagentStop 的上限是旧契约，环境变量页点了名。今天不重写那两只事件。

## 配后台检查时

后台检查要在空闲时叫醒 Claude，用 command hook 的 `asyncRewake`，并接受连续 exit 2 会在 8 次后停。不要假定它能一直叫到问题消失。

```json
{
  "type": "command",
  "command": "/path/to/check.sh",
  "asyncRewake": true
}
```

这是字段形状，不是我放进 settings 里跑过的配置。脚本失败时用 exit 2，把原因写到 stderr。stderr 为空，参考页写会改用 stdout。

不要用同步 hook 的 exit 2 思维去写 `asyncRewake`。它不是闸。已经发生的动作拦不住。要拦还没执行的 `PreToolUse`，用同步 command。

不要把 Stop hook 的 `stop_hook_active` 照搬到 `asyncRewake` 脚本里当官方字段。Stop input 写了这个字段。`asyncRewake` 的输入里有没有同名或同类字段，我打开的页没写。未核实。

真要提高上限，改 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。先想清楚这会同时影响 Stop / SubagentStop 的续轮上限。两条计数不共享，数字是同一份。

看环境变量页时，不要因为条目只写了 Stop / SubagentStop，就认为 `asyncRewake` 没有上限。运行时句子在 changelog 2.1.333。参考页滞后。

## 夹具走的是文档，不是 Claude

`python3 demos/asyncrewake-wake-cap/run_demo.py` 在本地把上面这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。同一行之前是 `network=0`、`claude_invoked=0`、`model_invoked=0`、`runtime_version_probe=0`、`read_process_env=0`。没有跑 Claude Code，没有调用模型，没有把脚本放进 settings。夹具不读取进程里的 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。本地进程只有三次 `python3`，用来读 exit code。连续次数是调度器重放同一份结果。

两条计数放在同一个对象里。上限来自同一个参数，streak 各记各的。`cap == 0` 时，Stop 按环境变量页关掉上限。`asyncRewake` 直接返回未核实，一次都不模拟。

```python
class Counters:
    """同一个上限数字，两条计数。不共享 streak。"""

    def __init__(self, cap: int) -> None:
        self.cap = cap
        self.rewake_streak = 0
        self.stop_continuations = 0
```

| 夹具 | 断言 |
| --- | --- |
| `idle_async_exit2` | 空闲，`immediate_wake=0`，`waits_for_interaction=1`，`blocked=0`，`timeout_enforced=0` |
| `idle_asyncrewake_exit2` | 空闲，`immediate_wake=1`，`reminder=stderr`，`timeout_enforced=1`，`blocked=0` |
| `idle_asyncrewake_exit0` | `immediate_wake=0`，仍 `waits_for_interaction=1` |
| `idle_asyncrewake_stdout_reminder` | stderr 为空，`reminder=stdout`，仍然叫醒 |
| `rewake_default_eight` | `delivered=8`，第 9 次 `last_wake=0`，`stop_continuations=0` |
| `stop_default_eight` | `continued=8`，第 9 次 `last_overridden=1`，`rewake_streak=0` |
| `shared_var_two_counters` | 变量名相同，`shared_counter=0`，两边 streak 各是 8 |
| `stop_tool_call_resets` | 工具调用后计数归零，下一次拦截 `next_n=1` |
| `rewake_tool_call_unverified` | `tool_call_resets=unverified`，`row_break_rule=unverified` |
| `rewake_raised_cap` / `stop_raised_cap` | 参数 `12`：各放行 12 次，第 13 次停下 |
| `stop_cap_zero` | 9 次都 `continued=1`，`zero_disables=1` |
| `rewake_cap_zero` | `wake=unverified`，`attempts=0` |
| `input_fields` | Stop 有 `stop_hook_active`。`asyncRewake` 为 `unverified` |
| `sync_teammateidle_exit2` | `stays_working=1`，`cap_applied=0` |
| `versions` | `rewake_added_line=0`，叫醒上限 `2.1.333`，Stop 上限 `2.1.143` |

`exec_calls=3`。三次之外不再起进程。

## 先问 exit 2 用在哪一种 handler 上

控制环里的 exit 2 先要问用在哪一种 handler 上。同步 command 的 exit 2 常常是拦一个还没发生的动作。`async: true` 的 exit 2 拦不住，空闲时也不叫醒。`asyncRewake` 的 exit 2 能叫醒空闲会话。连续快速 exit 2 到第 8 次就停，第 9 次不再叫。Stop 的 exit 2 是续轮，上限从 2.1.143 就有。同名变量会改两边的上限。参考页还只写了续轮那一边。设为 `0` 对叫醒上限是否生效，未核实。`asyncRewake` 能叫醒空闲会话，但它不是无限闸。

## 扩展阅读

* [Hooks reference](https://code.claude.com/docs/en/hooks)
* [Command hook fields](https://code.claude.com/docs/en/hooks#command-hook-fields)
* [Run hooks in the background](https://code.claude.com/docs/en/hooks#run-hooks-in-the-background)
* [Limitations](https://code.claude.com/docs/en/hooks#limitations)
* [Stop input](https://code.claude.com/docs/en/hooks#stop-input)
* [Exit code 2 behavior per event](https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event)
* [Stop hook hits the block cap](https://code.claude.com/docs/en/hooks-guide#stop-hook-hits-the-block-cap)
* [环境变量](https://code.claude.com/docs/en/env-vars)
* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.333](https://github.com/anthropics/claude-code/releases/tag/v2.1.333)
* [别把钩子都当成 shell 命令](https://cfireworks.github.io/2026/11/30/2026-11-30-hook-types/)
* [别把停轮 JSON 抄到队友空闲](https://cfireworks.github.io/2026/11/18/2026-11-18-teammateidle/)
* [别把子代理开工当成能拦的闸](https://cfireworks.github.io/2026/11/19/2026-11-19-subagentstart-vs-subagentstop/)
* [别把接口报错当成正常停轮](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/)
* [别让干活的模型自己判收工](https://cfireworks.github.io/2026/11/02/2026-11-02-goal-vs-stop-hook/)

## 讨论

你的后台检查连续 exit 2 时，第 8 次之后还指望它继续叫吗？我没有生产环境的 hook 配置。夹具按 2026-12-01 08:29 打开的参考页和 changelog 模拟，不探测本机 Claude Code 版本。
