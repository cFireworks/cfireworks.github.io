---
title: "别把钩子都当成 shell 命令：五种 type 跑法不同，不是每种事件都能用，async 也拦不住"
date: 2026-11-30 10:00:00
updated: 2026-11-30 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - hook types
  - 控制环
description: "钩子不是全是 shell 命令。command、http、mcp_tool、prompt、agent 五种 type 跑法不同，不是每种事件都支持全部五种；async: true 只属于 command，而且拦不住已经发生的动作。"
draft: false
---

有人把 `PreToolUse` 写成 prompt hook，等模型回一句 `ok: false`，就以为 `rm` 会被拦住。有人给 `Setup` 配了 `mcp_tool`，启动日志里工具一次都没被调用。还有人在 command hook 上加了 `async: true`，脚本 `exit 2`，命令还是执行了。三份配置都叫钩子。跑法、这个事件接不接受这种 type、这次输出能不能当闸，是三件事。

钩子不是全是 shell 命令。`command`、`http`、`mcp_tool`、`prompt`、`agent` 五种 `type` 跑法不同。不是每种事件都支持全部五种。`async: true` 只属于 `command`，而且拦不住已经发生的动作。

我在 2026-11-30 08:35（Asia/Shanghai）用 curl 取了 [Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，301929 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67092 字节）、[changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1445423 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，52878 字节）和 [llms.txt](https://code.claude.com/docs/llms.txt)（53605 字节）。字节数与当天早读记下的 301929、67092、1445423、52878、53605 相同。同一轮向 GitHub releases/latest 核对，tag 仍是 [v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332)，`published_at` 是 2026-11-25T01:32:14Z，北京时间 2026-11-25 09:32。不是 draft，也不是 prerelease。changelog 页首同为 **2.1.332**，日期 November 25, 2026。没有跑 Claude Code，没有配真实 hook。夹具是本地模拟。`llms.txt` 只核对了字节，没有用它改写契约。

这些 type 不在 2.1.332 的 Added 里。页首那一版写的是 MCP skills、`PreSkillShellCommand` 这些条目，没有五种 handler。能对上的记录更早，下面按我打开的 changelog 写。

控制环弧 A 在 11 月把事件几乎走了一遍。[昨天](https://cfireworks.github.io/2026/11/29/2026-11-29-restricted-vs-safe-mode-bare/)切到 `--restricted`：旗标传入的 hooks、plugins、MCP 仍能跑命令。今天打开的 CLI 行还是这句。那句「还能跑」，默认指的是会起进程的 command。今天把 type 分开。事件决定何时开火，type 决定这笔 handler 怎么跑、在这个事件上能不能当闸。不重写昨天那三面旗标，不重写 [Setup 的触发旗标](https://cfireworks.github.io/2026/11/27/2026-11-27-setup-vs-sessionstart/)，也不重写 Stop、PermissionRequest、PermissionDenied 各自的完整契约。

参考页开篇写，hooks 是 user-defined shell commands, HTTP endpoints, MCP tool calls, LLM prompts, or subagents。插件还可以在进程内注册 JavaScript function hooks，那种叫 mod，页面是 [React to events](https://code.claude.com/docs/en/plugins/mods/events)。settings 里这五种和 mods 并存。本文不写 mods。

<!-- more -->

## 开火之后先看 type

```mermaid
flowchart TD
  Fire["事件开火"] --> Match["matcher 与 if"]
  Match --> Kind{"type"}
  Kind --> Cmd["command：起进程，JSON 从 stdin 进"]
  Kind --> Http["http：同一份 JSON 做 POST"]
  Kind --> Mcp["mcp_tool：调已配置的 MCP 工具"]
  Kind --> Prompt["prompt：单轮模型，返回 ok"]
  Kind --> Agent["agent：子代理，实验性"]
  Cmd --> Gate["这事件接不接这种 type，这次输出能不能拦"]
  Http --> Gate
  Mcp --> Gate
  Prompt --> Gate
  Agent --> Gate
  Cmd --> Async["async true 不挡已经完成的动作"]
  Mcp --> SkipMcp["Setup 与 launch 时的 SessionStart 跳过 mcp_tool"]
  Agent --> SkipAgent["PermissionRequest 跳过 agent"]
```

同一次事件里，匹配到的 hooks 并行跑。其中一个返回 deny，不阻止旁边那个继续执行。Hooks guide 的例子是：记日志的 hook 照样把命令写进文件，拦 `rm` 的那个用 exit 2 把工具调用挡住。prompt 或 agent 超过 12 个时，先跑 12 个，其余等有钩子跑完再开始。等待中的 hook，`timeout` 从它开始跑时才计时。changelog **2.1.302**（October 16, 2026）写过同一事件最多 12 个同时跑。**2.1.312**（October 27, 2026）改成每会话最多 24 个，另加最多 12 个等过了事件 timeout 的。今天打开的参考页没有写 24。以参考页这句 12 为准。

同一份 handler 写在多份 settings 里只跑一次。plugin 或 skill 里的副本算另一份，会分开跑。

## 五种对照

| 维度 | command | http | mcp_tool | prompt | agent |
| --- | --- | --- | --- | --- | --- |
| 怎么跑 | shell。JSON 从 stdin 进，靠 exit code 和 stdout | 同一份 JSON 做 POST，`Content-Type` 是 `application/json`。响应 body 用同一套 JSON | 调已配置 server 上的工具。text 按 command 的 stdout 读 | 单轮。默认模型是 Claude Code 用于 background functionality 的那个。可用 `model` 覆盖。具体型号我没有打开 model-config 页 | 子代理，能用 Read、Grep、Glob。最多 50 tool-use turns |
| 默认 timeout | 600 秒。`UserPromptSubmit`、`PreModelSwitch`、`PostModelSwitch` 降到 30 秒，`MessageDisplay` 降到 10 秒。`SessionEnd` 共享 1.5 秒预算，单 hook 设得更长则预算跟着抬，上限 60 秒 | 同 command | 同 command | 30 秒 | 60 秒 |
| 事件 | 参考页 Prompt-based hooks 那一节的每一档都有它。`Setup` 只有它 | 没有 `Setup`，也没有 `SessionStart` | 没有 `Setup`。`SessionStart` 有，launch 时跳过 | 十二个事件五种都接，另加 `PermissionRequest` | 与 prompt 相同，去掉 `PermissionRequest` |
| 用来拦的信号 | `PreToolUse` 上 exit 2，或 exit 0 加上 `permissionDecision: "deny"`。`PermissionRequest` 不把 exit 2 当决定 | 2xx 加 decision JSON | 工具文本里的 decision。`isError: true` 默认不拦 | `ok: false`，效果看事件 | `ok: false` 按同一事件上 prompt 且 `continueOnBlock: true` 来处理 |
| 失败默认 | 多数事件放行。`onFailure: "block"` 从 2.1.295 起能改成拦。后台 command 上这个字段没有效果 | 非 2xx 或连接失败是非阻塞错误。要拦，用 2xx 加 JSON，或 `onFailure: "block"`，也是 2.1.295 | 工具报错或没连上，默认继续。`onFailure: "block"` 从 2.1.328 | 参考页没有把 `onFailure` 写到 prompt 上 | 同上。没有 `continueOnBlock`，不支持 `impossible` |
| async | 只有这里有 `async` 和 `asyncRewake` | 参考页没写 | 没写 | 没写 | 没写 |
| 文档对生产的说法 | 硬闸优先走它，或走 HTTP 的 2xx 加 JSON | header 里的密钥要列进 `allowedEnvVars` | 启动阶段不要靠它。hook 不发起 OAuth | `PermissionRequest` 上拒绝不了。`PermissionDenied` 上输出被丢弃 | experimental，可能改动。生产工作流更建议 command |

十二个五种都支持的事件是：`PermissionDenied`、`PostToolBatch`、`PostToolUse`、`PostToolUseFailure`、`PreToolUse`、`Stop`、`SubagentStop`、`TaskCompleted`、`TaskCreated`、`TeammateIdle`、`UserPromptExpansion`、`UserPromptSubmit`。

只支持 command、http、mcp_tool 的是：`ConfigChange`、`CwdChanged`、`DirectoryAdded`、`Elicitation`、`ElicitationResult`、`FileChanged`、`InstructionsLoaded`、`MessageDisplay`、`Notification`、`PostCompact`、`PostModelSwitch`、`PreCompact`、`PreModelSwitch`、`PreSkillShellCommand`、`SessionEnd`、`StopFailure`、`SubagentStart`、`WorktreeCreate`、`WorktreeRemove`。

## 写错通常错在这几条缝

`Setup` 的支持名单里只有 command。给它配 prompt 或 agent，参考页没有给出报错原文，夹具记 `supported=0`、`ran=0`，不编句子。`SessionStart` 只有 command 和 `mcp_tool`，没有 prompt、agent，也没有 http。

`mcp_tool` 还有第二层。launch 时的 `SessionStart`，包括 `--continue` 和 `--resume`，以及每一次 `Setup`，都发生在 MCP servers 还不能给 hook 用的时候。Claude Code 跳过这些 `mcp_tool`，不调用工具。debug log 记 `mcp_tool hooks are not available for the 'SessionStart' hook event (no MCP client context)`，`Setup` 把事件名换掉。会话中途因为 `/clear` 或 compaction 再次 `SessionStart`，`mcp_tool` 会跑。启动时要准备环境，用 `SessionStart` 上的 `type: "command"`。[11 月 27 日](https://cfireworks.github.io/2026/11/27/2026-11-27-setup-vs-sessionstart/)已经写过 Setup 听哪些旗标。今天只用这一层：`Setup` 只有 command，launch 时的 `SessionStart` 会跳过 `mcp_tool`。

插件捆绑的 server，`server` 字段要写成 `plugin:<plugin-name>:<server-name>`，不是裸 key。`input` 里的字符串可以用 `${tool_input.file_path}` 从 hook JSON 取值。工具返回 `isError: true`，是非阻塞错误，执行继续；要拦住，设 `onFailure: "block"`。`mcp_tool` 上这个字段要 **2.1.328**（November 19, 2026）及以后。答案大到读不出 verdict 时，`PreToolUse` 会拒绝正在检查的那次工具调用；`UserPromptSubmit`、`PostToolUse`、`Stop` 则是非阻塞错误。能拦或能改结果的事件，例如 `PreToolUse`、`Stop`，会等正在连接的 server，最多 `MCP_TIMEOUT`，且不超过 hook 自己的 timeout。`MCP_TIMEOUT` 的秒数我这次没有打开 env-vars 页，不写死。观察类事件，例如 `Notification`、`SessionEnd`，不等。cached 状态的 server 在 hook 调用时再连；那时还没连上，hook 失败。hook 不发起 OAuth，要先用 `/mcp` 认证。

HTTP 的非 2xx 默认也不是闸。POST 的 body 就是 hook JSON。2xx 加空 body，相当于 exit 0 且没有输出。2xx 加 JSON object，按 command 的 JSON schema 解析；要拦工具或拒绝权限，在这份 2xx 里返回 decision 字段。2xx 但 body 不是合法 decision JSON，包括纯文本，是非阻塞错误，这段文本不会加进 Claude 的上下文。非 2xx、连接失败，同样是非阻塞错误，动作继续，除非该 hook 属于失败即拦截，例如 `onFailure: "block"`。command 和 HTTP 的 `onFailure: "block"` 写在 **2.1.295**（October 8, 2026）的 Added 里。

header 里的 `$VAR` 和 `${VAR}`，只有写进 `allowedEnvVars` 的名字会被解析，未列出的变成空字符串。不写 `allowedEnvVars`，插值不工作。参考页 Limit HTTP hooks 还写了 `allowedHttpHookUrls` 和 `httpHookAllowedEnvVars`：名单一旦定义，URL 必须匹配合并后的 allowlist，header 只插值名单上的环境变量。合并规则在 settings reference，我这次没有打开那一页，不展开。

prompt 的响应是 `ok`、`reason`，可选 `impossible`。`ok: false` 时 `reason` 必填。`$ARGUMENTS` 会注入 hook JSON；prompt 里没写这个占位符，input JSON 会附在 prompt 后面。`ok: false` 的效果按事件分，不能收成一律拦住，也不能收成一律继续。

`Stop` 和 `SubagentStop`：reason 回给 Claude 当下一句指令，轮次继续。同时 `impossible: true`，则允许停，轮次结束。

`PreToolUse`：拒绝工具调用。默认轮次结束，reason 作为警告行出现在聊天里。`continueOnBlock: true` 则把 reason 当工具错误回给 Claude，轮次继续，相当于 command 的 `permissionDecision: "deny"`。

`PostToolUse`：默认结束轮次。`continueOnBlock: true` 则回灌 reason 并继续。

`PostToolBatch`、`UserPromptSubmit`、`UserPromptExpansion`：结束轮次，reason 当警告行。这些事件在 `decision: "block"` 时也会结束轮次，不管 `continue`。

`PostToolUseFailure` 和 `TaskCreated`：reason 当工具错误回给 Claude，轮次继续，不管 `continueOnBlock`。

`TaskCompleted` 出现在 `TaskUpdate` 上：Claude 把 reason 当工具结果，轮次继续，不管 `continueOnBlock`。

`TeammateIdle`，以及队友收工时的 `TaskCompleted`：默认让队友闲下来，reason 进它的 transcript。`continueOnBlock: true` 则把 reason 发给队友，并让它继续干活。

`PermissionRequest`：`ok: false` 不会拒绝请求。要从 hook 允许或拒绝，用 command 或 HTTP 返回 decision object。prompt 这一节写的拒绝路径是 command hook 返回 `hookSpecificOutput.decision.behavior: "deny"`。两句都在今天的参考页上。夹具用 command 的 `behavior: "deny"` 演示拒绝，prompt 的 `ok: false` 记成 `denied=0`。[11 月 5 日](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)写过这个事件和 `PreToolUse` 的差别，今天不重写。

`PermissionDenied`：`ok: false` 没有效果，拒绝已经发生。该事件只读 `hookSpecificOutput.retry`。prompt 和 agent 设不了它，输出会被丢弃。command 可以交 `retry: true`。参考页写，这只是告诉模型可以重试，Claude Code 不撤销这次拒绝。分类器没有给出 verdict 时，`retry: true` 会被忽略。[11 月 14 日](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/)写过 retry 本身。今天只保留 prompt 和 agent 交不出这个字段这一条。

agent 是实验性的，行为可能改，生产工作流更建议 command hooks。它多轮，默认 timeout 60 秒，没有 `continueOnBlock`，不支持 `impossible`。`ok: false` 时，按同一事件上 prompt 且 `continueOnBlock: true` 来处理。支持的事件与 prompt 相同，但排除 `PermissionRequest`。配了 agent，Claude Code 跳过它，权限流照常走。

changelog 里没有单独一行 Added agent hooks。**2.1.0**（January 7, 2026）的 Added 写的是插件开始支持 prompt 与 agent hook types，此前插件只支持 command。**2.1.118**（April 23, 2026）的 bug fix 里出现过 agent-type hooks 在 `Stop`、`SubagentStop` 以外的事件上报错。那是修复，不是首发声明。首发版本未核实，不编。

prompt 能对上的首次 Added 是 **2.0.30**（October 30, 2025）的 prompt-based stop hooks。**2.0.41**（November 14, 2025）给 prompt-based stop hooks 加了 `model` 参数。今天的参考页把 `model` 写成 prompt 和 agent 的通用字段。2.0.41 那一行没有把其他事件上的 prompt hook 也算进去。那些事件的 `model` 是不是同一天加上的，未核实。

HTTP 在 **2.1.63**（February 28, 2026）的 Added：可以 POST JSON 到 URL，收回 JSON，而不是跑 shell。`mcp_tool` 首次出现在 **2.1.118** 的 Changed，不是 Added 标题下：Hooks can now invoke MCP tools directly via `type: "mcp_tool"`。我按这行引用。更早的 Added 行没有搜到。有的摘录把它算进 Added，以今天打开的 changelog 为准。

async 同样没有单独的 Added 行。**2.1.23**（January 29, 2026）已经有一条修复：headless streaming 结束时，还在等的 async hooks 没有被取消。首发版本未核实。参考页写这个字段只出现在 `type: "command"` 上。HTTP、`mcp_tool`、prompt、agent 不要写成也能 async。页上没有给出写错 type 时的报错原文，夹具记 `async_available=0`，不编句子。

默认情况下，hook 会挡住 Claude 直到跑完。`async: true` 让 command 在后台跑，Claude 继续干活。参考页写：Async hooks can't block or control Claude's behavior。`decision`、`permissionDecision`、`continue` 没有效果，因为它们要控制的动作已经完成。夹具把 `PreToolUse` 上的 exit 2 和 deny JSON 放在这句下面：动作已经完成，`blocked=0`。一旦异步钩子已在后台跑，不再强制 `timeout`。`asyncRewake` 仍然强制 `timeout`；它在 exit 2 时会叫醒 Claude，会话空闲也叫醒。叫醒不是把已经发生的动作改回去。`onFailure` 对带 `async` 或 `asyncRewake` 的 command 没有效果。

`claude -p` 非交互结束时，仍在跑的 async hook 会被杀掉，outcome 为 `cancelled`。要活过这次进程，得自己再拉完全脱离的进程。夹具只记这条规则，`detach_spawned=0`。异步结果在下一轮对话才交给 Claude。会话空闲就等到下一次用户交互。`asyncRewake` 且 exit 2 是上面那个例外。

脚本自己用 `&` 把进程丢到后台，和配置项 `async: true` 不是同一条路径。参考页另有一节：先打印 decision，再重定向后台进程的 stdio，否则可能出现 `stdio went quiet` 和 `refusing to honor the suspect capture`。点到即可。

## 用的时候按 type 问

要当硬闸，先看这事件支不支持你选的 type，再看这种 type 用什么输出才能拦。

策略性拒绝优先 command，或 HTTP 的 2xx 加 JSON。`PermissionRequest` 不要交给 prompt 或 agent。prompt 的 `ok: false` 拒绝不了。agent 会被跳过。

启动阶段的准备用 `SessionStart` 的 command hook。不要用 `Setup` 的 `mcp_tool`，也不要指望 launch、`--continue`、`--resume` 时的 `mcp_tool` 被调用。

长任务用 async command，并接受它不再是闸。不要把 decision 写进 async hook，指望还能改已经发生的动作。

生产路径不要把实验性 agent hook 当唯一闸。需要更细的决策字段，回到 command 的 Decision control。

HTTP hook 的密钥放 header 时，把变量名写进 `allowedEnvVars`。不写这份名单，插值不工作。

## 夹具走的是文档

`python3 demos/hook-types/run_demo.py` 在本地把上面这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。同一行之前是 `network=0`、`claude_invoked=0`、`model_invoked=0`、`runtime_version_probe=0`。没有跑 Claude Code，没有调用模型，没有把脚本放进 settings。本地进程只有 `python3`，环境里只有 `PATH`。HTTP 是假响应，不打开连接。

调度按事件和 type 分叉。`Setup` 只留下 command。`SessionStart` 留下 command 和 `mcp_tool`，launch 三个阶段仍把 `mcp_tool` 跳过。

```python
def supported_types(event: str) -> set[str]:
    if event == "Setup":
        return {"command"}
    if event == "SessionStart":
        return {"command", "mcp_tool"}
    if event == "PermissionRequest":
        return {"command", "http", "mcp_tool", "prompt"}
```

十二个事件返回全部五种。只支持三种的那一档返回 command、http、`mcp_tool`。完整名单在脚本里。

async 的 command 会把进程跑完，只为读到 exit code。调度结果记成 `claude_waited=0`，`blocked=0`。

| 夹具 | 断言 |
| --- | --- |
| `pretooluse_command_exit2` | `exit=2`，`blocked=1`，`claude_waited=1` |
| `pretooluse_command_async_exit2` | `exit=2`，`blocked=0`，`timeout_enforced=0` |
| `pretooluse_command_async_deny_json` | `decision=deny`，`decision_effect=0` |
| `pretooluse_http_non_2xx` | `blocked=0`，`nonblocking_error=1`，`network=0` |
| `pretooluse_http_2xx_deny` | `blocked=1`，2xx 加 `permissionDecision: "deny"` |
| `pretooluse_http_onfailure_block` | 500 且 `onFailure: "block"` 时 `blocked=1`，`since=2.1.295` |
| `setup_mcp_skipped` | `tool_called=0`，debug 日志点名 Setup |
| `sessionstart_launch_mcp_skipped` | `--continue`、`--resume` 同样 `tool_called=0` |
| `sessionstart_clear_mcp_runs` | `/clear` 与 compaction 时 `tool_called=1` |
| `setup_prompt` / `setup_agent` | `supported=0`，`ran=0`，不编报错句子 |
| `permissionrequest_agent` | `skipped=1`，`permission_flow=unchanged` |
| `permissionrequest_prompt_ok_false` | `denied=0` |
| `permissionrequest_command_deny` | `behavior=deny`，`denied=1` |
| `permissiondenied_prompt_ok_false` | `output_discarded=1`，`retry=0` |
| `stop_prompt_ok_false` | `turn_continues=1`，`reason_fed=1` |
| `stop_prompt_impossible` | `stop_allowed=1` |
| `pretooluse_agent_ok_false` | 按 prompt 且 `continueOnBlock: true`：工具拒绝，轮次继续 |
| `prompt_agent_wave_13` | `cap=12`，`used_session_cap_24=0` |
| `versions` | `is_332_feature=0`，`agent_added_line=0`，`async_added_line=0`，`mcp_tool_heading=Changed` |

`exec_calls=8`，`tool_calls=6`。八次本地 `python3` 之外不再起进程。六次工具调用都是夹具里的计数，没有连接 MCP。

## 挂钩子先问 type

控制环里，挂钩子先要问 type。事件是开火点。type 是这笔 handler 的跑法，也决定这次输出能不能当闸。command 的 exit 2 能挡住还没发生的 `PreToolUse`。同一条 exit 2 放进 `async: true`，动作已经完成。prompt 的 `ok: false` 在 `Stop` 上是把 reason 送回去继续干，在 `PermissionRequest` 上拒绝不了。`Setup` 只接 command。launch 时的 `mcp_tool` 不会被调用。

## 扩展阅读

* [Hooks reference](https://code.claude.com/docs/en/hooks)
* [Hook handler fields](https://code.claude.com/docs/en/hooks#hook-handler-fields)
* [Prompt-based hooks](https://code.claude.com/docs/en/hooks#prompt-based-hooks)
* [Agent-based hooks](https://code.claude.com/docs/en/hooks#agent-based-hooks)
* [Run hooks in the background](https://code.claude.com/docs/en/hooks#run-hooks-in-the-background)
* [HTTP response handling](https://code.claude.com/docs/en/hooks#http-response-handling)
* [Automate actions with hooks](https://code.claude.com/docs/en/hooks-guide)
* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.332](https://github.com/anthropics/claude-code/releases/tag/v2.1.332)
* [别把 `--restricted` 当成命令跑不了](https://cfireworks.github.io/2026/11/29/2026-11-29-restricted-vs-safe-mode-bare/)
* [别把日常开聊当成 CI 准备闸](https://cfireworks.github.io/2026/11/27/2026-11-27-setup-vs-sessionstart/)
* [别把 PermissionRequest 当成 PreToolUse](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)
* [别把 PermissionDenied 当成放行](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/)

## 讨论

你这份钩子的 type 是哪一种，事件接不接它，输出是 exit 2、2xx JSON，还是 `ok: false`？我没有生产环境的 hook 配置。夹具按 2026-11-30 08:35 打开的参考页模拟，不探测本机 Claude Code 版本。
