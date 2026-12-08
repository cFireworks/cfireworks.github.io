---
title: "别把 2.1.339 的警告当成 auto 模式要结束：要结束的是内置安全检查，接手的是服务端检查；会改工具输入的钩子另有一条预告"
date: 2026-12-08 10:00:00
updated: 2026-12-08 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - auto mode
  - hooks
  - 权限模式
  - 控制环
description: "不要把 2.1.339 的警告读成 auto 模式要没了。changelog 写的是 auto mode 的内置安全检查要结束，取代它的是服务端检查。这条警告写明的会话，是直连 Anthropic 或经过 gateway、并且没有拿到服务端检查的会话。会改工具输入的钩子另有一条预告，变化内容官方页没写。"
draft: false
---

升到 2.1.339 之后，auto 模式里可能出现一条警告，说 auto 模式的内置安全检查要结束了。写了 PreToolUse 改写钩子的人，还可能看到另一条，讲这些钩子在那之后会怎样。第一反应容易是「auto 模式要取消了」，或者「我的钩子要失效了」。

结束的是内置检查，也就是 Claude Code 自己的分类器请求。接手的是服务端检查。第一条警告写明的会话范围，是直连 Anthropic 或经过 gateway、并且没有拿到这场服务端检查的会话。第二条警告讲的是：内置检查结束之后，会改工具输入的 hooks 会有什么变化。changelog 没有给出两条警告的界面原文，也没有写出 hook 的变化内容，也没有结束日期。这些读不到的地方标未核实。

我在 2026-12-08 08:39:01–08:39:02（Asia/Shanghai）打开了 GitHub 仓库 [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（1576483 字节，`text/plain`，页首 `## 2.1.339`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1599693 字节，这次返回的是 markdown，不是 HTML）、[Permission modes](https://code.claude.com/docs/en/permission-modes)（`permission-modes.md`，123374 字节）、[Errors](https://code.claude.com/docs/en/errors)（`errors.md`，656511 字节）、[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，299953 字节）、[Auto mode classifier request charges](https://code.claude.com/docs/en/auto-mode-classifier-billing)（`auto-mode-classifier-billing.md`，7948 字节）、[LLM gateway protocol](https://code.claude.com/docs/en/llm-gateway-protocol)（`llm-gateway-protocol.md`，56843 字节）和 [Environment variables](https://code.claude.com/docs/en/env-vars)（`env-vars.md`，194728 字节）。字节数是本地 `wc -c`。同一轮用已认证的 GitHub 连接核对了 releases 列表。列表按最新在前，第一页前五条是 v2.1.339、v2.1.337、v2.1.336、v2.1.335、v2.1.334。没有 v2.1.338。两份 changelog 里也没有 2.1.338 这个字符串。不要补一个中间版本。[v2.1.339](https://github.com/anthropics/claude-code/releases/tag/v2.1.339) 的 `published_at` 是 `2026-12-07T21:23:46Z`，北京时间 2026-12-08 05:23:46。不是 draft，也不是 prerelease。文档站 changelog 页首是 **2.1.339**，日期 December 7, 2026。下面引用的句子都来自这次打开的页。没有在真实会话里见过这两条警告，没有跑过 Claude Code。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/07/2026-12-07-connector-file-transfer/)记下的文档站 `changelog.md` 是 1582739 字节，页首还是 2.1.337。今天是 1599693，页首换成 2.1.339。多出来的是不是只有这一版，我没有昨天的原文，未逐字节核实。`permission-modes.md` 昨天是 122963，今天是 123374，多 411。`errors.md` 昨天是 657285，今天是 656511，少 774。`env-vars.md` 昨天是 194814，今天是 194728，少 86。[12 月 6 日](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)记下的 `hooks.md` 是 299973，今天是 299953，少 20。这几处差在哪几句，未逐字节核实。能核对的是今天的正文：两条 Added 在 GitHub 源和文档站 changelog 里是同一句；`permission-modes.md` 全文没有 `CLAUDE_CODE_AUTO_MODE_SERVER=0`；`errors.md` 全文没有这个变量名；`env-vars.md` 仍写着 Set to `0` to stop asking the server。

控制环弧 A 前天写的是 auto 模式没裁决时的结果合同：`subtype: success` 仍可能带 `is_error: true`。昨天写的是第一次把文件送到连接器的权限闸。今天不重写这两条。今天钉的是 2.1.339 新增的两条警告：哪一路检查要结束，以及会改工具输入的钩子在那之后被预告了什么。前天问的是检查有没有给出裁决。今天问的是哪一路检查在起作用，以及这一路还能存在多久。

<!-- more -->

## 内置检查要结束，服务端检查接手

```mermaid
flowchart TD
  Act["auto 模式里，一个动作要被检查"] --> Srv{"服务端审查这场会话吗"}
  Srv -->|是| Verdict["服务端的裁决决定这个动作"]
  Srv -->|否| Own["回退到 Claude Code 自己的分类器请求。这是内置检查。2.1.339 说它要结束"]
  Own --> Api{"是交互式终端，且 API 已停止接受回退请求"}
  Api -->|是| Human["没有检查在跑。这个动作由你批准"]
  Api -->|否| Stay["内置检查仍在。结束日期未核实"]
  Hook["PreToolUse 在服务端审查后用 updatedInput 改了输入，且没有 permissionDecision"] -.-> Deny["可能以没有裁决拒绝。审查过的是 Claude 写出的那份"]
  Verdict -.-> Hook
```

[Server-side classifier review](https://code.claude.com/docs/en/permission-modes#server-side-classifier-review) 的开头是：

> In auto mode, Claude Code can ask the server to check the actions that the decision order sends for review, as part of the session's model requests, in place of sending its own classifier requests.

服务端审查到的动作，由它的裁决决定。原文是 its verdicts decide them。服务端不审查这场会话时，常见原因是 gateway 或 proxy 丢掉了审查请求或结果，或平台、地区、凭据还没有服务端检查。这时 Claude Code can fall back to its own classifier requests。这一路就是 changelog 说要结束的内置检查。

服务端对某个动作没有给出裁决时，Claude Code 拒绝该动作，而不是不审查就放行。hook 或 mod 在服务端审查之后改了动作的输入，Claude Code 也可能以「没有裁决」拒绝。直连 Anthropic 的交互式终端和 VS Code 会话里，拒绝文案包含 `a hook changed this call's input after auto mode reviewed it`。

changelog **2.1.339** Added 的两条原文是：

> Added a warning that auto mode's built-in safety check is ending, in sessions that connect to Anthropic directly or through a gateway and don't get the server-side check that replaces it

> Added a warning about what will change for hooks that edit tool input after auto mode's built-in safety check ends, for sessions that connect to Anthropic directly or through a gateway

第一句的主语是 built-in safety check，替换它的是 server-side check。第二句的主语是 hooks that edit tool input，时间点是内置检查结束之后。两句都没有把 auto mode 本身写成要结束。警告在界面上的完整文案，changelog 和这几页都没有贴出来。未核实。

同版本还有一条 Changed，和一条 Improved，都点到为止：

> Changed auto mode to ask you in more cases, instead of refusing, when its safety check can't run: about actions, and about new hosts that sandboxed commands try to reach

> Improved switching to auto mode during a reply when connected to Anthropic directly: fewer of its remaining edits and commands ask for approval

Changed 说的是检查跑不了时，更多改成问你，而不是拒绝。它没有写内置检查的结束日期，也不等于第二条 hook 警告。Improved 说的是直连时，回复进行中切到 auto，剩下的编辑和命令里更少会再要批准。

## 三路检查并排

「两者都没有」这一列，按 billing 页只覆盖一种已经写明的情况：服务端检查没到达交互式终端会话，并且 API 已经停止接受 Claude Code 的回退分类器请求。其它表面在 API 停收之后会怎样，页上没写。未核实。

| 维度 | 服务端检查 | 内置检查，Claude Code 自己的分类器请求 | 两者都没有 |
| --- | --- | --- | --- |
| 谁裁决 | 服务端的裁决决定动作 | 回退到自己的分类器请求。服务端不审查这场会话时可以走到这里 | 交互式终端里，每个要检查的动作由你批准。提示是 `Auto mode can't check actions in this session, so this one needs your approval` |
| 是否额外计费 | 检查作为会话自身模型请求的一部分，不额外收费 | 通知表示这场会话不符合免计费，改用自己的分类器请求。这些请求计入 token usage，除非 API 已停止接受。Pro、Max、Ultra、Team 不会看到这条通知 | 这一列的前提就是 API 已停止接受回退请求。没有可计费的分类器请求在跑 |
| hook 用 `updatedInput` 改输入之后，审查的是哪一份 | 服务端审查的是 Claude 写出的输入，不是 hook 返回的。改过的调用可能以没有裁决被拒 | 官方页没有写内置检查看的是改写前还是改写后。未核实 | 这一列没有检查在跑。改写之后会不会再被某一路看，未核实 |
| 2.1.339 怎么说 | 这是取代内置检查的那一路。第一条警告针对没拿到它的直连或 gateway 会话 | 第一条：内置安全检查要结束。第二条：结束之后，会改工具输入的 hooks 会有变化。变化内容没写 | 两条 Added 没有单独点名这一格。同版本的 Changed 另说：检查跑不了时，更多改成问你而不是拒绝 |
| 结束日期 | 页上没写服务端检查要结束。未核实 | 只写了 ending，没有日期。未核实 | 回退请求停收之后，交互式终端已经改由人批准。内置检查哪一天停，仍未核实 |

billing 页的通知原文是：

```text
We're changing auto mode to no longer charge for classifier requests in Claude Code. However, this session isn't eligible.
```

`/status` 的 **Auto mode server** 行，服务端检查在决定动作时是 `Enabled`，会话已经回退之后是 `Disabled`。gateway 协议页写着：服务端检查没到达交互式终端时，Claude Code 会在一部分自己的分类器请求的 `metadata.user_id` 里加上 `"fallback_check":1`。API 已经停止接受这些请求时，返回 `400`，`error.details.error_code` 是 `auto_mode_gateway_check_retired`，然后请开发者批准该动作。

## 最容易写错的几条缝

第一条缝：结束的是内置检查，不是 auto 模式。changelog 的措辞是 auto mode's built-in safety check is ending，the server-side check that replaces it。把警告读成「auto 模式要没了」，是把被替换的那一路当成了整个模式。

第二条缝：两条警告的会话范围并不相同。第一条写了 and don't get the server-side check。第二条只写 for sessions that connect to Anthropic directly or through a gateway，没有把「没拿到服务端检查」再写一遍。不要把第一句的限定抄到第二句上。Bedrock、Google Cloud's Agent Platform、Microsoft Foundry 两句都没有点名。permission-modes 把这三家和 Claude Platform on AWS 写在同一条里：从 v2.1.278 起默认会请求服务端审查。它们拿不到服务端检查时会不会弹出 2.1.339 的警告，changelog 没写。未核实。

第三条缝：第二条警告和 hooks 页的当前行为不是同一件事。[PreToolUse `updatedInput` in auto mode](https://code.claude.com/docs/en/hooks#pretooluse-updatedinput-in-auto-mode) 写的是服务端审查会话里现在会发生什么：

> When your hook returns `updatedInput` with no `permissionDecision` in auto mode, Claude Code can deny the changed call. The server reviewed the input Claude wrote, not the input your hook returned.

拒绝之后，Claude 可以重新发出改过的调用，让服务端再审。如果下一次原样重复改过的输入，hook 仍会运行：它可以拒绝，或送去权限提示；它返回的任何 `updatedInput` 都会被丢弃，所以执行的是服务端审查过的那份。errors 写明，这条拒绝不是判定动作不安全。同一响应里后面的调用还可能被拒，文案是 `another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged`。

在显示那段文案的会话里，settings 或插件 hooks 文件里的 `command` hook，可以改 Bash、PowerShell、Monitor、Edit、Write、NotebookEdit 而不触发这个拒绝。如果同一响应里更早的某个调用被任何 hook 改过，或 Bash 命令要求在沙箱外运行，拒绝仍可能出现。hooks 页还写：除非 Claude 在回复里告诉你 auto mode couldn't check the call，否则不必为了这条拒绝去改钩子。这是当前这条拒绝的处置，不是 2.1.339 预告的「结束之后会怎样」。变化内容官方页没有写。未核实。

[12 月 2 日](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/) 写的是托管 PostToolUse 改输出。今天是 PreToolUse 的 `updatedInput` 改输入。两件不要混。

作者的判断，不是页上的句子：控制环里「谁来检查」正在从客户端搬到服务端。服务端那一路，页上写死了，审查的是模型响应里 Claude 写出的输入。内置检查那一路会不会看到 hook 改完之后的输入，hooks 页没有写。所以两路检查下，hook 改输入不是一个已经写明的同一份合同。对写 PreToolUse 改写钩子的人，第二条警告是在提醒：不要把「钩子改完的输入会被检查」当成默认。这是判断。不要把它写成「hooks 页已经公布了结束后的新行为」。

第四条缝：今天的 permission-modes 全文没有 `CLAUDE_CODE_AUTO_MODE_SERVER=0`，errors 全文没有这个变量名。检索的是今天打开的页。相对 12-07 删了哪一句，没有昨天的原文，未逐字节核实。env-vars 仍写着 Set to `0` to stop asking the server。billing 页写，gateway 透传之后如果设过 `=0` 就去掉，并说这个变量是 temporary setting，may be removed in a later release。gateway 协议页仍写着，要关掉审查，启动前设 `=0`。所以 permission-modes 和 errors 今天没有把退回内置检查写成步骤；`=0` 仍能在 env-vars 和 gateway 协议页里读到。不要写成已经失效。

第五条缝：同版本「检查跑不了时更多改成问你而不是拒绝」是另一条 Changed。它覆盖动作，以及沙箱命令想访问的新主机。不要把它收成第二条 hook 警告，也不要收成前天那篇 `auto_mode_unchecked` 的结果合同。

## 先看是哪一路，再盘点改输入的钩子

在 auto 模式里跑 `/status`，看 **Auto mode server** 是 `Enabled` 还是 `Disabled`。`Enabled` 表示服务端检查在决定这场会话的动作。`Disabled` 表示已经回退。回退之后仍是自己的分类器请求，还是交互式终端里改由人批准，要再看 API 是否还接受这些回退请求。协议页写，其中一部分会在 `metadata.user_id` 里带 `"fallback_check":1`。

gateway 要让服务端检查到达会话：请求透传 `anthropic-beta` 头和 `safeguards` 字段，响应里保留 `safeguard_results`，不要改写工具调用的 id。Amazon Bedrock 的 InvokeModel 格式下，转发的是请求体里的 `anthropic_beta`，不是那个头。不要拒绝带 `"fallback_check":1` 的请求。协议页写，一部分拒绝之后，Claude Code 会拒绝正在检查的那个动作。API 返回 `auto_mode_gateway_check_retired` 时，保留 `400`，并把这个 `error_code` 留在 `error.details.error_code` 或错误信息里。Claude Code 然后请开发者批准该动作。

写 PreToolUse 改写钩子的人，盘点哪些钩子返回 `updatedInput` 而不带 `permissionDecision`。在服务端审查的会话里，这些改动可能让调用以没有裁决被拒。直连的交互终端和 VS Code 会带上那句 hook changed。`command` hook 对 Bash、PowerShell、Monitor、Edit、Write、NotebookEdit 有一条例外，例外在「同一响应里更早的调用已被改过」或「Bash 要求沙箱外运行」时仍会破。内置检查结束之后这些钩子会怎样，不要按今天的例外去外推。

不要把内置检查当成长期可依赖的回退。2.1.339 已经在警告它要结束，结束日期未核实。`CLAUDE_CODE_AUTO_MODE_SERVER=0` 今天仍能让客户端停止请求服务端，billing 页同时把它写成临时设置。需要检查继续工作的路径，是让服务端检查到达这场会话，不是把回退分类器请求当成会一直在的合同。

## 夹具只模拟文档里已经写死的部分

`python3 demos/auto-mode-builtin-check-ending/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。没有网络，没有密钥，没有启动 Claude Code。夹具不模拟两条警告的界面原文。`HOOK_CHANGED_TEXT` 就是 errors 里那句 hook changed。下面两行是两支的返回，不是函数全文。服务端审查但不在直连终端或 VS Code，以及 `command` hook 的例外，在脚本里更早返回：

```python
return {"server_reviewed_what_runs": 0, "denial": "can_deny_no_verdict", "text": HOOK_CHANGED_TEXT}
return {"server_reviewed_what_runs": "unverified", "denial": "unverified_future_change"}
```

第一行的 0 表示会执行的那份不是服务端审查过的那份。这个 0 不是「动作被判不安全」。第二行是内置检查仍在时的未核实。

| 夹具 | 断言 |
| --- | --- |
| `server_reviews_session` | 服务端检查在起作用。分类器请求额外计费记为 0 |
| `server_not_reviewing_fallback_to_own_requests` | 回退到 Claude Code 自己的分类器请求 |
| `gateway_fallback_retired_interactive` | 交互式终端且 API 已停收回退请求。由人批准，提示文案对上 |
| `hook_updated_input_server_review_direct_terminal` | 直连终端、HTTP hook 改了输入。可以没有裁决而拒绝，文案对上 hook changed |
| `command_hook_bash_exempt_in_those_sessions` | 同一种会话里的 `command` hook 改 Bash。不触发这条拒绝 |
| `command_hook_bash_earlier_call_changed` | 同一响应里更早的调用已被改过。例外破掉，仍可能拒绝 |
| `hook_updated_input_builtin_check_future_unverified` | 内置检查仍在。结束后的变化记为未核实 |
| `no_hook_change` | 没有 `updatedInput`。执行的就是审查过的那份，拒绝为 none |

## 检查要问是哪一路，看的是哪一份输入

控制环里的「检查」，要问是哪一路在检查、它审查的是哪一份输入、这一路还能存在多久。2.1.339 结束的是 auto 模式的内置安全检查，接手的是服务端检查。警告不是 auto 模式要取消。会改工具输入的钩子另有一条预告，官方页没有写出变化内容，保持未核实。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.339](https://github.com/anthropics/claude-code/releases/tag/v2.1.339)
* [Server-side classifier review](https://code.claude.com/docs/en/permission-modes#server-side-classifier-review)
* [PreToolUse updatedInput in auto mode](https://code.claude.com/docs/en/hooks#pretooluse-updatedinput-in-auto-mode)
* [a hook changed this call's input after auto mode reviewed it](https://code.claude.com/docs/en/errors#hook-changed-input-after-review)
* [The server returned no safety verdict](https://code.claude.com/docs/en/errors#the-server-returned-no-safety-verdict)
* [Auto mode classifier request charges](https://code.claude.com/docs/en/auto-mode-classifier-billing)
* [Stop approval prompts behind a gateway](https://code.claude.com/docs/en/auto-mode-classifier-billing#stop-approval-prompts-behind-a-gateway)
* [`fallback_check` in `metadata.user_id`](https://code.claude.com/docs/en/llm-gateway-protocol#fallback_check-in-metadata-user_id)
* [Environment variables](https://code.claude.com/docs/en/env-vars)
* [别把 allow 规则当成文件已经能送到连接器](https://cfireworks.github.io/2026/12/07/2026-12-07-connector-file-transfer/)
* [别把 success 结果当成检查已经过了](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)

## 讨论

你的 auto 模式会话里，`/status` 的 **Auto mode server** 现在是 `Enabled` 还是 `Disabled`？写了 PreToolUse `updatedInput` 的钩子，有没有带 `permissionDecision`？我没有在 Claude Code 里见过 2.1.339 的两条警告。夹具按 2026-12-08 08:39:01–08:39:02 打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
