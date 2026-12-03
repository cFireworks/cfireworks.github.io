---
title: "别把打断这一轮当成还能走 Stop：用户中断本来就不进停轮闸，2.1.335 起要听的是 Interrupt"
date: 2026-12-03 10:00:00
updated: 2026-12-03 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - Interrupt
  - Stop hook
  - 控制环
description: "不要把「谁打断了这一轮」或中断后的收尾挂在 Stop 上。用户中断本来就不走 Stop；API 错误走 StopFailure；SessionEnd 是会话终止。2.1.335 起，一轮被打断时要听的是 Interrupt。"
draft: false
---

有人在 `Stop` 里做收尾：记一笔日志，发一条通知，甚至 exit 2 想把这一轮续上。然后在终端里按停，以为这只钩子照样会跑。

参考页早就写了另一句。主代理正常说完，才走 `Stop`。停下来的原因是用户中断，这只钩子不跑。API 错误改走 `StopFailure`。2.1.335 之后，这一空缺有了专门的事件名：`Interrupt`。changelog 写它在一轮被打断时开火，并说明是一个人、另一个会话，还是系统停下了它。

不要把「谁打断了这一轮」，或中断之后的收尾，挂在 `Stop` 上。想续轮，仍然走 `Stop`。被打断之后先去听 `Interrupt`。今天的 Hooks reference 还没有这只事件的专节。运行时已经写在 changelog 里。事件表还停在 `SessionEnd`，不能据此以为 2.1.335 也还没有它。

我在 2026-12-03 08:30:58（Asia/Shanghai）打开了 [Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，300596 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67389 字节）、[changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1539925 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，53063 字节）和 [llms.txt](https://code.claude.com/docs/llms.txt)（53423 字节）。同一轮用已认证的 GitHub 连接核对了 releases 列表和 tag [v2.1.335](https://github.com/anthropics/claude-code/releases/tag/v2.1.335)。列表按最新在前，第一页第一条就是这个 tag。`published_at` 是 `2026-12-03T00:17:36Z`，北京时间 2026-12-03 08:17:36。不是 draft，也不是 prerelease。tag 端点的正文里有同一句 `Interrupt`。changelog 页首同为 **2.1.335**，日期 December 3, 2026。没有跑 Claude Code，没有配真实 hook。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)记下的 `hooks.md`、`hooks-guide.md`、`changelog.md`、`cli-reference.md`、`llms.txt` 分别是 301809、67396、1522687、53325、53591 字节。今天这五份都变了：参考页少 1213，指南少 7，changelog 变长，CLI 少 262，`llms.txt` 少 168。仓库里没有 12-02 的原始 markdown，少掉的句子是不是只改了别的段落，未核实。我在今天这五份里搜过事件名 `Interrupt`。它出现在 changelog 的 Added，也出现在这条 release 的正文里。参考页、指南、CLI reference、`llms.txt` 都没有这个事件名。

控制环弧 A 在 [11 月 16 日](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/) 把正常停轮和接口报错拆成 `Stop` / `StopFailure`。那天的参考页还没有给中断另点一只事件的名字。[11 月 17 日](https://cfireworks.github.io/2026/11/17/2026-11-17-sessionend/) 写 `SessionEnd` 是会话已经在结束，exit 2 也留不住。昨天写的是托管 `PostToolUse` 的改写形状，版本号是 2.1.334。今天页首已经是 2.1.335。今天新的不是停轮闸本身，是「一轮被打断」有了自己的钩子事件。`/goal` 和八次续轮上限在 [11 月 2 日](https://cfireworks.github.io/2026/11/02/2026-11-02-goal-vs-stop-hook/)，这篇不重写。

<!-- more -->

## 一轮可以有四种停法

```mermaid
flowchart TD
  End{"这一轮怎么停"}
  End -->|主代理正常说完| Stop["Stop：exit 2 可续轮"]
  End -->|API 错误| SF["StopFailure：不能续轮"]
  End -->|用户中断| Gap["Stop 不跑"]
  Gap --> Int["2.1.335 起：Interrupt"]
  Int --> Who{"三种来源，字段名未核实"}
  Who --> Person["person"]
  Who --> Other["another session"]
  Who --> Sys["system"]
  Sys -.-> Stack["会不会叠上 StopFailure：未核实"]
  Int -.-> Undo["exit 2 能否撤销：未核实"]
  End -->|会话退出| SE["SessionEnd：已经在结束"]
```

正常说完走 `Stop`，API 错误走 `StopFailure`，用户中断不走 `Stop`，会话退出走 `SessionEnd`。这四句都在今天的参考页上。`SessionEnd` 结束的是会话。`Interrupt` 是 changelog **2.1.335** 补上的那一条。图上把它接在用户中断后面，用的是参考页已经写明的事实：这种停法不走 `Stop`。changelog 则说，一轮被打断时这只事件会开火，并说明是不是一个人停下的。person、another session、system 是它要区分的三种来源。后两种会不会也跳过 `Stop`，参考页没写。`Esc`、`Ctrl+C`、`Ctrl+Enter`、取消正在跑的工具，会不会每一只都算 “a turn is interrupted”，changelog 没写到按键。未核实。

`another session` 和 `system` 同样由 changelog 点了名。参考页只说用户中断不跑 `Stop`。这两种来源会不会仍走 `Stop`，会不会叠上 `StopFailure` 或 `SessionEnd`，两页都没写成互斥。图上标未核实。尤其是 system：不要把它改口写成接口报错。

exit 2 能不能把已经发生的中断撤销，Exit code 2 表今天没有 `Interrupt` 这一行。`Stop` 能续轮，停在 `Stop` 那一格。

## 四列并排

| 维度 | `Stop` | `StopFailure` | `Interrupt`（2.1.335） | `SessionEnd` |
| --- | --- | --- | --- | --- |
| 何时开火 | 主代理说完。用户中断不跑。API 错误改走旁边那只 | 这一轮因 API 错误结束，替掉 `Stop` | changelog：一轮被打断时开火 | 会话终止 |
| 来源怎么区分 | 不负责回答「谁打断的」。用户中断时它不来 | matcher 是 `error`。11 月 16 日写过，今天不重列 | changelog 承诺区分 person、another session、system。字段名未核实 | `reason`：`clear` / `resume` / `logout` / `prompt_input_exit` / `other`。没有 `interrupted`，也没有 `completed` |
| 参考页今天有没有专节 | 有 `### Stop` | 有 `### StopFailure` | 没有专节，事件表没有这一行，三种节奏没写它，Exit code 2 表也没有 | 有 `### SessionEnd` |
| 能不能决策 / 续轮 | 能。exit 2、`decision: "block"`、`additionalContext` 可续轮 | 不能。输出和退出码被丢掉，除了 `terminalSequence` | 未核实。不要从 `Stop` 推论 | 不能。exit 2 只把 stderr 给用户看。JSON 会被丢掉 |
| 从哪一版能依赖 | 用户中断不走这只，不是 2.1.335 新说的 | 11 月 16 日已按当时参考页写。首见不在这里重写 | **2.1.335**（December 3, 2026） | 11 月 17 日已写。今天的 `reason` 表仍是那一组 |

指南的事件表同样止于 `SessionEnd`。Limitations 里仍是这一句：`Stop` hooks fire whenever Claude finishes responding, not only at task completion. They don't fire on user interrupts. API errors fire StopFailure instead。指南没有把 `Interrupt` 写进这句话。

三种节奏今天仍是：per session 为 `SessionStart` 和 `SessionEnd`；per turn 为 `UserPromptSubmit`、`Stop` 和 `StopFailure`；每次工具调用为 `PreToolUse` 和 `PostToolUse`（`EndConversation` 除外）。per turn 那一行没有 `Interrupt`。这是参考页滞后，不是三种节奏已经改写完。

## 最容易写错的几条缝

用户中断不走 `Stop`，不是 2.1.335 新说的。今天参考页 `### Stop` 的开篇仍是：

> Runs when the main Claude Code agent has finished responding. Does not run if the stoppage occurred due to a user interrupt. API errors fire StopFailure instead.

2.1.335 新的是专门的 `Interrupt` 事件。changelog **2.1.335** 的 Added 原文是：

> Added an `Interrupt` hook event that fires when a turn is interrupted and says whether a person, another session or the system stopped it

以这句说明运行时已经增加了事件。参考页的事件表、生命周期开篇和 Exit code 2 表都还没有它。读参考页时，不要因为表还没有这一行，就认为 2.1.335 的运行时也没有。

changelog 只保证它会说明三种来源：person（一个人）、another session（另一个会话）、system（系统）。具体输入字段名，今天参考页没有。不要把 `reason`、`source`、`via`、`isAborted`、`interrupted_by` 写成官方字段。夹具若要区分来源，只能用自己的标签，并标明那不是运行时 schema。

exit 2 能不能拦住或撤销中断，未核实。`decision: "block"` 和 `additionalContext` 同样未核实。Exit code 2 表里，`Stop` 的 Can block? 是 Yes，效果是 Prevents Claude from stopping, continues the conversation。`StopFailure` 是 No。`SessionEnd` 是 No，Shows stderr to user only。表上没有 `Interrupt`。`Stop` 能把一轮续上，不等于 `Interrupt` 也能把已经打断的一轮救回来。更稳妥的用法是：中断已经发生，这只事件首先是「这一轮为什么停下来」的通知。

支持哪些 hook type，有没有 matcher，默认超时是多少，未核实。参考页把五种 type 都支持的事件、以及只支持 command / http / mcp_tool 的事件，分成两份名单。两份名单里都没有 `Interrupt`。名单里没有，不能读成「五种都不能用」，也不能读成「五种都能用」。matcher 表同样没有这一行。有没有 matcher，未核实。

「只会走 `Interrupt`，不会同时走 `StopFailure` / `SessionEnd`」不能扩到所有中断来源。参考页核实的是：用户中断不跑 `Stop`；API 错误走 `StopFailure`。changelog 核实的是：打断时 `Interrupt` 会开火，并区分三种来源。system 停下的那一次会不会有时仍走 `StopFailure`，未核实。another session 具体指 Remote Control、云会话、队友会话还是 SDK 宿主，未核实。system 包不包括 API 超时、自动压缩、宿主断线、后台任务到期，未核实。子代理被打断走 `Interrupt` 还是只走 `SubagentStop`，未核实。[11 月 19 日](https://cfireworks.github.io/2026/11/19/2026-11-19-subagentstart-vs-subagentstop/) 不在这里重写。

参考页里其它带 interrupt 的句子，都是旧契约，用来对照「以前没有这只事件」。它们不是 2.1.335 才出现的。

`UserPromptSubmit` 有一小节：按 `Esc` 或在钩子还在检查提示时打断会话，检查会停，提示到不了 Claude。若同一时刻钩子已经挡住提示，则提示保持被挡。这是提示检查被打断，不是 `Interrupt` 事件。

`PermissionRequest` 的决策里，`deny` 可以带 `interrupt: true`，用来停下 Claude。那是权限决策上的一个布尔字段。

[PostToolUse after an interrupt](https://code.claude.com/docs/en/hooks#posttooluse-after-an-interrupt) 讲的是工具调用中途被打断之后，事后钩子还跑不跑、`Ctrl+Enter` / `Enter` / `Esc` 各给多少时间。[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/) 写过事前事后。工具事后钩子怎么收尾，和今天这只事件不是同一回事。

`PostToolUseFailure` 的 `is_interrupt` 表示失败是不是以 abort 的形式到达。参考页写：取消正在跑的工具不会开火这只失败钩子，中断信息走工具结果。[11 月 15 日](https://cfireworks.github.io/2026/11/15/2026-11-15-posttoolusefailure/) 不重写。

`SessionEnd` 的 `reason` 今天仍是 `clear`、`resume`、`logout`、`prompt_input_exit`、`other`，外加一行已删除的 `bypass_permissions_disabled`。没有 `interrupted`。会话退出和「一轮被打断」是两只闸。11 月 17 日已经写过：`SessionEnd` 拦不住结束。今天回指即可。

同版本还有别的改动，这里只点一句，避免抄错名字。mod 的 `session.stop` 新增了 `source` 和 `via`，说的是谁发出了 Stop、它怎么到达。那是 mod 事件，不是 Hooks reference 里的 `Interrupt`。自托管 runner 上有一条修复：post-session 钩子现在通常能拿到 `completed` 或 `interrupted`。那是 runner 上的 post-session 结束原因。不要把它写成 `SessionEnd` 多了这两个 `reason`，也不要把它当成 `Interrupt` 的字段文档。

更早版本会不会把未知事件名 `Interrupt` 当成警告，页上没有点名。11 月 26 日对 `PreSkillShellCommand` 写过版本门，那句警告原文只属于那只事件。不要照抄到 `Interrupt` 上。未核实。升级到 2.1.335 之后再依赖这只事件。

## 中断之后的收尾挂在这边

中断后的日志、告警、审计，不要只挂在 `Stop` 上。用户一按停，那只钩子按参考页就不会来。2.1.335 起应同时配置 `Interrupt`。matcher、hook type、超时和输入字段等参考页补上专节之后再收紧。在那之前，按「通知」来用，不要先写一套字段解析。

想续轮、想催模型继续，仍然走 `Stop`、`SubagentStop` 或 `/goal`。能不能靠挂在 `Interrupt` 上把已经打断的一轮救回来，未核实。先不要把续轮逻辑挪过去。

接口报错继续走 `StopFailure`。限流、鉴权失败、过载，仍是 11 月 16 日那只事件。不要改口写成 `Interrupt`。

会话退出的清理继续走 `SessionEnd`。`/clear`、交互式 `/resume`、`prompt_input_exit` 都在它的 `reason` 表里。不要和「这一轮被打断」混用。

读 Hooks reference 时，先看 changelog 的版本，再看事件表。表上还没有 `Interrupt`，只说明文档还没补上。

## 夹具走的是文档，不是 Claude

`python3 demos/interrupt-hook-event/run_demo.py` 在本地把上面这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。同一行之前是 `network=0`、`claude_invoked=0`、`model_invoked=0`、`runtime_version_probe=0`、`exec_calls=0`。没有跑 Claude Code，没有调用模型，没有把脚本放进 settings。

来源标签是夹具自己的键。changelog 没给字段名，脚本里也不编。载荷只有这一只键。

```python
LABEL = "fixture_stopped_by"


def interrupt_payload(label: str) -> dict:
    """只放夹具标签。不抄 Stop、SessionEnd 或 mod session.stop 的字段名。"""
    return {LABEL: label}
```

`user_interrupt` 在 `2.1.335` 上用 `interrupt_payload("person")`，`stop_scheduled` 仍是 0。更早的 `2.1.334` 不调度 `Interrupt`。按键级别、exit 2 能不能撤销、`StopFailure` 会不会叠上来，函数里都标 `unverified`。

| 夹具 | 断言 |
| --- | --- |
| `agent_finished` | 只调度 `Stop`。`interrupt_scheduled=0`。`stop_failure_scheduled=0`。exit 2 续轮只记在 `Stop` 上 |
| `user_interrupt_2_1_335` | `stop_scheduled=0`。`interrupt_scheduled=1`。`fixture_stopped_by=person`。`label_is_official_field=0`。`exit2_undo_simulated=0` |
| `user_interrupt_2_1_334` | 用户中断仍不调度 `Stop`。`interrupt_scheduled=0`。未知事件警告 `unverified`，不抄 `PreSkillShellCommand` 的警告原文 |
| `another_session` | 调度 `Interrupt`，标签与 `person` 不同。`Stop` 是否同来为 `unverified`，不模拟。具体指哪种会话，未核实 |
| `system` | 调度 `Interrupt`。`equals_stopfailure=unverified`。不演示它一定等于或不等于 `StopFailure` |
| `api_error` | 调度 `StopFailure`，不调度 `Stop`。不把它画成 `Interrupt`。`interrupt_scheduled=unverified` |
| `session_exit` | 调度 `SessionEnd`，`reason=prompt_input_exit`。`drawn_as_interrupt=0`。`reason` 表没有 `interrupted` / `completed` |
| `exit2_on_interrupt` | `exit2_row_in_reference=0`。`exit2_can_undo=unverified`。`copied_from_stop=0` |
| `reference_gap` | 页首 `2.1.335`。changelog 有这只事件。参考页专节、事件表、三种节奏、Exit code 2 行都是 0。指南、CLI、`llms.txt` 也没有事件名 |
| `not_this_event` | `PermissionRequest.interrupt`、`is_interrupt`、事后钩子、mod 的 `session.stop`、runner 的 post-session，都不是这只事件。子代理被打断走哪只，`unverified` |

`another_session` 和 `system` 的标签跟 `person` 三值互不相同。键名都是 `fixture_stopped_by`。调度器不往这份载荷里放 `reason`、`source`、`via`。

## 先问这一轮是怎么停的

控制环里，「一轮怎么停下来」现在要先问是说完、报错，还是被打断。说完走 `Stop`，那里还能续轮。报错走 `StopFailure`，结局改不了。被打断时，不要再去 `Stop` 里找钩子。2.1.335 起，听 `Interrupt`。它会说明是人、另一个会话，还是系统停下的。字段名今天还没写上参考页。exit 2 能不能把中断撤销，未核实。会话已经在结束，仍走 `SessionEnd`。

## 扩展阅读

* [Hooks reference](https://code.claude.com/docs/en/hooks)
* [Stop](https://code.claude.com/docs/en/hooks#stop)
* [StopFailure](https://code.claude.com/docs/en/hooks#stopfailure)
* [SessionEnd](https://code.claude.com/docs/en/hooks#sessionend)
* [Exit code 2 behavior per event](https://code.claude.com/docs/en/hooks#exit-code-2-behavior-per-event)
* [Automate actions with hooks](https://code.claude.com/docs/en/hooks-guide)
* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.335](https://github.com/anthropics/claude-code/releases/tag/v2.1.335)
* [别把接口报错当成正常停轮](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/)
* [别把收工闸挂在会话结尾](https://cfireworks.github.io/2026/11/17/2026-11-17-sessionend/)
* [别让干活的模型自己判收工](https://cfireworks.github.io/2026/11/02/2026-11-02-goal-vs-stop-hook/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)

## 讨论

你的中断日志是挂在 `Stop` 上，还是已经准备了 `Interrupt`？我没有生产环境的 hook 配置。夹具按 2026-12-03 08:30:58 打开的参考页和 changelog 模拟，不探测本机 Claude Code 版本。
