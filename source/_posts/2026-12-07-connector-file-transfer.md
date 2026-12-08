---
title: "别把 allow 规则当成文件已经能送到连接器：第一次传输仍会问你，dontAsk 下这次还会失败"
date: 2026-12-07 10:00:00
updated: 2026-12-07 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - MCP
  - 权限模式
  - 连接器
  - 控制环
description: "不要把已经匹配的 allow 规则、auto 模式分类器的放行，或 bypassPermissions，当成文件已经能从这台电脑送到连接器。第一次送到每个支持的连接器（Google Drive、Gmail、Microsoft 365 除外）仍会弹出权限提示。dontAsk 下这次传输会失败。"
draft: false
---

有人在终端或 VS Code 里开一场本地会话，让 Claude 把一份报告附到工单或知识库。settings 里已经写了连接器工具的 allow 规则，有的还开了 auto，甚至 `bypassPermissions`，以为文件会直接送出。官方页现在写明：第一次从这台电脑送到这个连接器时，仍会弹出权限提示。若会话处于 `dontAsk`，这次传输会直接失败。

不要把一条已经匹配的 allow 规则、auto 模式分类器的放行，或 `bypassPermissions`，当成文件已经能从这台电脑送到连接器。第一次送到每个支持的连接器（Google Drive、Gmail、Microsoft 365 除外）仍会问你。`dontAsk` 下这次失败，要换一个权限模式去批准。同台电脑上对这个连接器的后续文件，以及送到那三个例外连接器的每一次上传，不再走这条特殊提示，而是跟着权限模式和规则走。

我在 2026-12-07 08:27:19（Asia/Shanghai）打开了 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1582739 字节）、[MCP](https://code.claude.com/docs/en/mcp)（`mcp.md`，191097 字节）、[Permission modes](https://code.claude.com/docs/en/permission-modes)（`permission-modes.md`，122963 字节）、[Errors](https://code.claude.com/docs/en/errors)（`errors.md`，657285 字节）和 [Environment variables](https://code.claude.com/docs/en/env-vars)（`env-vars.md`，194814 字节）。字节数是本地 `wc -c`。同一轮用已认证的 GitHub 连接核对了 releases 列表和 [releases/latest](https://github.com/anthropics/claude-code/releases/latest)。列表按最新在前，第一页前五条是 v2.1.337、v2.1.336、v2.1.335、v2.1.334、v2.1.333。`releases/latest` 的 tag 是 [v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)，`published_at` 是 `2026-12-04T19:25:32Z`，北京时间 2026-12-05 03:25:32。不是 draft，也不是 prerelease。changelog 页首仍是 **2.1.337**，日期 December 4, 2026。全文没有 file transfer、connector upload、sends a file、uploads to connectors。release 正文里也没有 file transfer。没有跑 Claude Code，没有往连接器传过文件，没有点过这次提示。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)记下的 `changelog.md` 也是 1582739 字节。`permission-modes.md` 昨天是 122148，今天是 122963，多 815。`env-vars.md` 昨天是 195721，今天是 194814，少 907。`errors.md` 昨天记下的是 657430，今天是 657285，少 145。我没有昨天的原文，差在哪几句，未逐字节核实。今天的 `env-vars.md` 里，`CLAUDE_CODE_CHILD_SESSION` 和 `CLAUDE_CODE_FORCE_SESSION_PERSISTENCE` 两行还在，不要把字节变少写成这两则被删掉。[12 月 5 日](https://cfireworks.github.io/2026/12/05/2026-12-05-mcp-server-built-in/)记下的 `mcp.md` 是 188913 字节。今天是 191097，多 2184。那篇检索的是 `built_in`，没有引用「Send files to a connector」。我没有 12-05 的原文可对，多出来的是不是只有这一节，未逐字节核实。今天打开的页上，这一节在。下面引用的句子都来自 08:27:19 打开的页，和写作前的摘录一致。

控制环弧 A 昨天写的是同一条环里，`subtype: success` 也不等于检查已经过了。今天不换最新正式版号，仍是 2.1.337。今天新的不是 changelog 里的一条 Changed，是官方页把另一道闸写清楚了：看起来已经批准，其实第一次把文件从这台电脑送到连接器时还要问人。功能要求写的是 Claude Code v2.1.333 或更高。changelog 里 **2.1.333** 的日期是 November 30, 2026。那一版的条目里同样没有 file transfer。不要把「文档今天补全」写成「v2.1.333 今天才发布」，也不要写成 2.1.337 的发布说明。

<!-- more -->

## 第一次送到这个连接器，允许过了也还要问

```mermaid
flowchart TD
  Ask["本地交互会话请求把文件送到连接器"] --> Req{"使用要求是否都满足"}
  Req -->|否| Stop["要求没满足。文件不送出。这时会不会弹提示，未核实"]
  Req -->|是| Which{"这台电脑上对该连接器是不是第一次，且不是三个例外"}
  Which -->|"否：后续文件，或 Drive / Gmail / M365"| Rules["不再走这条特殊提示。跟着权限模式和规则"]
  Which -->|是| Mode{"当前权限模式"}
  Mode -->|"auto、bypassPermissions、Manual、acceptEdits"| Prompt["弹出权限提示。文件还没送出"]
  Mode -->|dontAsk| Fail["这次传输失败。换一个会问人的模式去批准"]
  Side["allow 规则匹配，或分类器已经放行"] -.-> Prompt
  Hook["dontAsk 下 allow 规则或 PreToolUse 的 allow 也批准不了"] -.-> Fail
```

[File transfer requirements](https://code.claude.com/docs/en/mcp#file-transfer-requirements) 写明，文件传输处于 **beta**，并且先要满足这些要求：

* **会话**：你在终端或 VS Code 里启动的交互式本地会话。
* **版本**：Claude Code v2.1.333 或更高。
* **设置**：feature-flag fetching 打开，Code Mode 关闭，没有自定义 `ANTHROPIC_BASE_URL`。
* **连接器**：在 claude.ai 从 Anthropic Directory 添加的连接器。Google Drive、Gmail、Microsoft 365 使用它们自己的文件工具。
* **文件大小**：最大 499 MiB。

Team / Enterprise 还要请 Owner 在 Organization settings > Connectors 打开 **File uploads to connectors**。Owner 不能用这个开关挡住对 Google Drive、Gmail、Microsoft 365 的上传。超过 499 MiB 时界面怎么失败，这节没写。未核实。非交互的 `claude -p`、云会话、桌面应用里的会话，不在「终端或 VS Code 的交互式本地会话」这句里。这些表面上会不会弹第一次提示，文档没写。未核实。

[Approve files sent to a connector](https://code.claude.com/docs/en/mcp#approve-files-sent-to-a-connector) 的原文是：

> You see a permission prompt before the first file transfer from your computer to each connector other than Google Drive, Gmail, and Microsoft 365, even in auto or `bypassPermissions` mode. In `dontAsk` mode, that transfer fails, so approve it in another permission mode.

> Any other file you send can go without a prompt, as your permission mode and rules allow. That includes files sent in later sessions on the same computer, and every upload to Google Drive, Gmail, and Microsoft 365.

[Actions no mode auto-approves](https://code.claude.com/docs/en/permission-modes#actions-no-mode-auto-approves) 把「从你的电脑到每个支持的连接器的第一次文件传输（三个例外除外）」列进任何模式、包括 `bypassPermissions`，都不会自动批准的清单。auto 模式的决策顺序里还有两句：即使 allow 规则匹配，第一次文件传输仍会弹出权限提示；即使分类器已经放行第一次传输，你仍会看到权限提示。这道闸在分类器和 allow 规则之后。不要写成「auto 模式今天开始审查文件传输」。图里点了最容易被当成「已经不用问」的几种。清单写的是任何模式，包括 `bypassPermissions`。`plan` 也在这句里，这篇不单列。`dontAsk` 是另写的失败。

`dontAsk` 一节把同一次传输列进「An allow rule or PreToolUse hook can't approve these」。errors 目录里的文案是 `No file was sent: the first time that Claude Code sends a file to a connector`。组织策略是另一句：`No file was sent: an organization policy doesn't allow sending files to claude.ai connectors`，以及 `Your organization's settings don't allow sending files to connectors`。两句不要并成「第一次没批准」。

关掉 feature-flag fetching 时，[env-vars](https://code.claude.com/docs/en/env-vars#features-that-need-feature-flag-fetching) 写的是：不能在本地会话里用文件传输。这不是「仍会弹第一次提示」。Code Mode 打开、自定义了 `ANTHROPIC_BASE_URL`、组织不允许上传时，要求没满足。这时的权限提示长什么样，文档没写。未核实。

## 六种看法并排

前四列都是：使用要求已经满足，并且是这台电脑上第一次送到 Directory 里的连接器。后两列不再走这条特殊提示。

| 维度 | 只看 allow 规则 | 只看 auto 分类器放行 | `bypassPermissions` | `dontAsk` | Google Drive / Gmail / Microsoft 365 | 同台电脑的后续文件 |
| --- | --- | --- | --- | --- | --- | --- |
| 会不会走这条特殊提示 | 会。规则匹配也仍弹出 | 会。分类器放行也仍弹出 | 会。这个模式也跳不过 | 不会停下来等你点。这次失败 | 不走。它们用自己的文件工具 | 不走。包括以后的会话 |
| 文件会不会送出 | 提示出现时还没送出 | 提示出现时还没送出 | 提示出现时还没送出 | 不会。文案是 errors 里那句 first time | 跟着权限模式和规则。不是无限制上传 | 跟着权限模式和规则。夹具只用一条匹配的 allow 规则表示可以送出 |
| PreToolUse hook 的 `"allow"` 能不能跳过 | 未核实。总清单没有像危险 `rm` 那样写明 hook | 未核实 | 未核实 | 不能。allow 规则同样不能 | 这条特殊提示不存在。普通规则下 hook 能不能批准，未核实 | 这条特殊提示不存在 |

批准范围除了「同台电脑的后续会话不再走这条特殊提示」，文档没有展开：是不是只批这一次、会不会写进 settings、电脑是按什么标识记住的。这些标未核实。在真实会话里点过这次提示之前，不要把它们写进自动化假设。

## 最容易写错的几条缝

今天新的是文档把合同写清楚，不是一次新版本发布。GitHub 最新正式版仍是 v2.1.337，changelog 页首也是这一版，全文没有 file transfer。功能要求从 v2.1.333 起，那一版的 changelog 日期是 November 30, 2026，条目里同样没有这条。同版本里还写着的「Run in background」、`/plugin install <git address>`、`allowedMcpServers` 不再拦截 Artifacts 服务器，都不是今天的主线。

这道闸在 allow 规则、分类器放行和 `bypassPermissions` 之后仍然要问人。[昨天](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)钉的是 `claude -p` 和 SDK 的结果合同：`success` 仍可能带 `is_error: true`。那条合同不在这里重写。今天是交互式本地会话里的另一层：控制环里「看起来已经批准」的结果，要再问允许的是不是这一次、这一个连接器、这台电脑上的第一次。

`dontAsk` 不是静默放行。mcp 写的是这次传输失败，要换一个权限模式去批准。permission modes 写的是 allow 规则或 PreToolUse hook 的 `"allow"` 批准不了。`dontAsk` 节开头还说，你安装的 mod 仍可能批准一部分本来会提示的调用。第一次文件传输在不在那一部分里，页上没写。未核实。不要把 mod 写成已经能跳过这道闸。

三个例外不是「完全没有权限模型」。Google Drive、Gmail、Microsoft 365 走自己的文件工具，不走这条第一次特殊提示，组织的 **File uploads to connectors** 也挡不住它们。原文的 every upload 仍是 as your permission mode and rules allow。组织把连接器工具设成 `ask`，是 [同一张清单](https://code.claude.com/docs/en/permission-modes#actions-no-mode-auto-approves) 上旁边的另一条，不是今天这道第一次传输闸。[11 月 3 日](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/) 的模式总表和沙箱边界不在这里重写。`bypassPermissions` 跳不过的其它项，近作已经写过，今天只是这张清单又多了一项。

这不是一只新的 hook 事件。[11 月 5 日](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/) 的 `PermissionRequest` 和 [11 月 14 日](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/) 的 `PermissionDenied` 不在这里重写。12 月 5 日的 `built_in`、12 月 4 日控制台里的 hooks，也不是今天这道权限提示。

## 先满足要求，再留一次给人批

不要把 CI 或无人值守会话设成 `dontAsk`，又指望第一次把文件送到 Directory 连接器会成功。要先在会弹提示的模式里批准一次，或换一条不靠这次传输的流程。auto 和 `bypassPermissions` 也不能代替那一次人的批准。

Team / Enterprise 先确认 Owner 打开了 **File uploads to connectors**。不要以为这个开关也能挡住 Drive、Gmail、Microsoft 365。本地会话要保留 feature-flag fetching，关掉 Code Mode，不要自定义 `ANTHROPIC_BASE_URL`。要求没满足时，不要发明提示行为。组织策略不允许，是 errors 里的另一句，不要和「第一次没批准」混成一个分支。

## 夹具只模拟文档里已经写死的部分

`python3 demos/connector-file-transfer/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。没有网络，没有密钥，没有启动 Claude Code。`dontAsk` 的失败分支按今天的两页来写。下面只摘和文档对得上的字段，完整返回在脚本里。文案是 errors 目录里的那句：

```python
if mode == "dontAsk":
    return {
        "outcome": "fail",
        "file_sent": 0,
        "special_first_prompt": 0,
        "error": "No file was sent: the first time that Claude Code sends a file to a connector",
    }
```

会弹出提示的那条返回里，allow 规则或分类器放行若在输入中，对应字段记为 1，`hook_skipped_special_gate` 固定为 0。`dontAsk` 那条里，allow 规则和 hook `"allow"` 即使都在，对应字段也记为 1。这个 1 只表示输入里有它。同一次返回的 `outcome` 仍是 `prompt` 或 `fail`，特殊闸没有被跳过。不要把这个 1 读成「规则已经让文件送出去了」。auto 和 `bypassPermissions` 下 hook 能不能跳过，夹具不编，和表里的「未核实」一致。

| 夹具 | 断言 |
| --- | --- |
| `first_directory_connector_auto_still_prompts` | auto，仍提示，文件未送出 |
| `first_directory_connector_auto_allow_rule_still_prompts` | allow 规则匹配，仍提示 |
| `first_directory_connector_auto_classifier_allows_still_prompts` | 分类器放行，仍提示 |
| `first_directory_connector_bypasspermissions_still_prompts` | `bypassPermissions`，仍提示 |
| `first_directory_connector_dontask_fails` | `dontAsk` 失败，文案对上 first time 那句 |
| `first_directory_connector_dontask_allow_or_hook_still_fails` | allow 规则和 hook `"allow"` 都在，仍失败 |
| `later_file_same_computer_auto_allow_follows_rules` | 同台电脑后续文件，不走特殊提示，allow 规则下送出 |
| `google_drive_first_transfer_no_special_prompt` 等三条 | Drive、Gmail、Microsoft 365 的第一次不走特殊提示 |
| fetching 关闭、Code Mode 打开、自定义 base URL、组织不允许 | 只断言要求没满足、文件没送出，不发明提示 |

## 已经允许，要问允许的是哪一次

控制环里的「已经允许」，要问允许的是不是这一次、这一个连接器、这台电脑上的第一次。allow 规则、分类器放行、`bypassPermissions` 都跳不过这道第一次提示。`dontAsk` 下这次不会悄悄送出，而是失败。三个例外走自己的文件工具，后续文件跟着普通规则走。要求没写到的表面，保持未核实。

## 扩展阅读

* [Send files to a connector](https://code.claude.com/docs/en/mcp#send-files-to-a-connector)
* [Approve files sent to a connector](https://code.claude.com/docs/en/mcp#approve-files-sent-to-a-connector)
* [Permission modes](https://code.claude.com/docs/en/permission-modes)
* [Errors](https://code.claude.com/docs/en/errors)
* [Features that need feature-flag fetching](https://code.claude.com/docs/en/env-vars#features-that-need-feature-flag-fetching)
* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)
* [别把 success 结果当成检查已经过了](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)
* [别把钩子里的 MCP 详情只认 name 和 source](https://cfireworks.github.io/2026/12/05/2026-12-05-mcp-server-built-in/)
* [别把权限模式当成隔离](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/)
* [别把 PermissionRequest 当成 PreToolUse](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)
* [别把 PermissionDenied 当成放行](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/)

## 讨论

你的无人值守会话是不是设成了 `dontAsk`，同时又指望第一次把文件送到 Directory 连接器？我没有在 Claude Code 里点过这次提示，也没有真的传过文件。夹具按 2026-12-07 08:27:19 打开的官方页模拟，不探测本机 Claude Code 版本。
