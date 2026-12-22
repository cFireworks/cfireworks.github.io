---
title: "别把写进 sandbox.filesystem.ask 当成访问前会先问你：2.1.354 的沙箱 ask 只拦沙箱命令，提示要等这一轮回复结束才出现，claude -p 里直接拦住不问"
date: 2026-12-22 10:00:00
updated: 2026-12-22 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 沙箱
  - 安全
  - 权限模式
  - 控制环
description: "不要把写进 sandbox.filesystem.ask 当成访问前会先问你。Claude Code 2.1.354 新增这份列表。它只拦沙箱命令。提示要等这一轮回复结束才出现。claude -p、Admin Console 和 parent settings 的条目直接拦住不问。批准之后，deny 规则仍然生效。"
draft: false
---

团队把 `~/Notes` 写进 `sandbox.filesystem.ask`，以为沙箱里的命令碰到这个目录之前，都会先弹出确认。升级到 2.1.354 之后，有人让 Claude 去读笔记。命令先失败。这一轮回复写完，才看到权限提示。另一条流水线用 `claude -p` 跑同一份配置，路径被拦住，屏幕上没有人可以回答。

不要把写进 `sandbox.filesystem.ask` 当成访问前会先问你。changelog 说，这份列表列出沙箱命令在你于提示上允许之前打不开的路径。设置参考把条件写得更窄：提示只在被拦命令的错误点名了这个路径时出现，而且出现在 Claude 这一轮回复结束之后。Claude 自己的文件工具、沙箱外运行的命令、已被 `allowRead` 放开的读取，不经过这份列表。Linux 和 WSL2 上，会话起始目录或加入的工作目录如果在该路径之内或就是该路径，读取仍然放行。`claude -p`、Enterprise Admin Console 和 parent settings 里的条目，拦住，不提问。批准之后，`denyRead`、`denyWrite` 以及 Read、Edit 的 deny 规则仍然拦住。写进 ask，只说明沙箱命令在这条路径上会先被拦住。有没有人被问到、批准后能不能访问，要看访问走哪条路、在哪种模式下运行。

我在 2026-12-22 08:26–08:28（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.354`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 21, 2026）、[v2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)（`published_at` `2026-12-21T19:35:06Z`，北京时间 2026-12-22 03:35:06，`draft` 为 false，`prerelease` 为 false）和前一条 [v2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)（`published_at` `2026-12-18T20:34:55Z`）。截至这一轮，没有更新的版本。同一轮打开了 [Settings reference](https://code.claude.com/docs/en/settings-reference) 的 [sandbox.filesystem.ask](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-ask)、[allowRead](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-allowread)、[sandbox.filesystem.disabled](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-disabled)，以及 [Sandbox reference](https://code.claude.com/docs/en/sandbox-reference)。changelog 那句 Added，在 GitHub `CHANGELOG.md`、文档站和 release 正文里是同一句。Sandbox reference 这一轮没有单独写出 `sandbox.filesystem.ask`。它写的是：沙箱覆盖 Bash、PowerShell、Monitor 里的 shell 命令；Read、Edit、Write 等文件工具跑在沙箱外，走权限规则。没有跑过 Claude Code，没有启动沙箱。夹具是按文档做的本地模拟。

[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写过沙箱默认隐藏常见凭据。[12 月 12 日](https://cfireworks.github.io/2026/12/12/2026-12-12-sandbox-allow-new-repositories/)写过沙箱里新建仓库。[12 月 20 日](https://cfireworks.github.io/2026/12/20/2026-12-20-sandbox-windows-paths/)写过 doctor 与 Windows 写法的沙箱路径。[12 月 18 日](https://cfireworks.github.io/2026/12/18/2026-12-18-mcp-param-rules/)写过 `permissions` 里的 ask，那是工具权限规则。今天不重讲这些。今天只看 2.1.354 新加的沙箱文件系统 ask。

<!-- more -->

## 2.1.354 加了什么

changelog **2.1.354** Added 的原文是：

> Added `sandbox.filesystem.ask`: paths that sandboxed commands can't open until you allow them on a prompt

主语是 sandboxed commands。动作是 can't open until you allow them on a prompt。同一版还有：auto memory 的 `MEMORY.md` 超过 200 行或 25KB 加载上限时，启动警告和 `/status` 会多一行；默认模型换成 Opus 5.6 和 Sonnet 5.6。这两件今天不展开。

[Settings reference](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-ask) 开头两句是：

> List paths that you want to approve before sandboxed commands use them. If a blocked command's error names the path, you see a permission prompt after Claude finishes responding. Requires Claude Code v2.1.354 or later.

条目可以是路径字符串，前缀规则与其他 `sandbox.filesystem` 列表相同；也可以是带 `path` 的对象。可选字段有三个：`access` 写成 `"write"` 时只拦写入；`reason` 是提示里显示的文字，在 project 和 local settings 里被忽略；`yesLasts` 写成 `"session"` 时，去掉「保存批准供以后会话使用」的选项。文档给用户设置的例子是：

```json
{
  "sandbox": {
    "filesystem": {
      "ask": [
        "~/Notes",
        { "path": "~/Reports", "access": "write", "yesLasts": "session" }
      ]
    }
  }
}
```

这一例拦住对 `~/Notes` 的访问，以及对 `~/Reports` 的写入，直到你允许各条路径。通配符表把读取方向的 ask 和 `denyRead`、`allowRead` 放在同一行：末尾 `/**` 可用，其他通配符只在条目完整路径的第一个目录名之后才有效。写入方向的 ask 和 `allowWrite`、`denyWrite` 同一行：只有末尾 `/**` 有效。`sandbox.filesystem.disabled` 为 true 时，文档写明不再执行 `denyRead`、`denyWrite` 和 `ask`。

作者的判断，不是页上的句子：changelog 那句 until you allow them on a prompt，读起来像「先问再开」。设置参考把顺序改成了「先拦，错误点名路径，这一轮回复结束，再提示」。按后一页读，ask 是事后确认，不是访问前的闸门。

## 哪些访问不经过 ask

下面这张表按 2026-12-22 上午打开的设置参考整理。没有在 Claude Code 里跑过这些访问。

| 访问方式 | 是否被 ask 拦 | 是否出现提示 | 依据 |
| --- | --- | --- | --- |
| 沙箱命令读写命中的路径，交互会话，错误点名路径 | 拦 | 这一轮回复结束后出现 | If a blocked command's error names the path, you see a permission prompt after Claude finishes responding |
| Claude 的 Read、Edit 等文件工具 | 不拦 | 不因这份 ask 出现 | Not blocked: Claude's file tools。Sandbox reference：文件工具跑在沙箱外，走权限规则 |
| 沙箱外运行的命令 | 不拦 | 不因这份 ask 出现 | Not blocked: commands outside the sandbox |
| 已被生效的 `allowRead` 放开的读取，条目在该路径或之内 | 不拦 | 不出现 | reads that an applied `allowRead` entry at or inside the path allows |
| Linux 和 WSL2 上，会话起始目录或加入的工作目录，位于该路径或就是该路径 | 读取不拦 | 不出现 | Readable on Linux and WSL2。写入是否同样放行，这一句没写，未核实 |
| `claude -p` 运行 | 拦 | 不出现 | Blocked with no permission prompt: `claude -p` runs |
| Enterprise Admin Console 或 parent settings 的条目 | 拦 | 不出现 | entries from the Enterprise Admin Console or parent settings |
| 被拦命令的错误没有点名路径 | 仍拦 | 不出现 | 提示的条件是 error names the path。什么情况下错误不点名，未核实 |

macOS 上，会话起始目录或加入的工作目录是否同样仍可读，文档只写了 Linux and WSL2，未核实。提示的具体文案、按钮文字，文档只写了 If the permission prompt offers always，其余未核实。

`allowRead` 一节还有一句：用户设置里的 ask 条目拦住读取时，Claude Code 会排除仓库的部分 `allowRead` 条目，例如位于被拦路径或之内的那些。仓库里写了放开读取，用户设置里的 ask 仍可能让这些条目失效。

作者的判断：ask 是「沙箱命令」这一条路上的闸门。Read、Edit 走权限规则，不受这份列表约束。要把文件工具也管住，需要另写 Read、Edit 的 ask 或 deny 规则。

## 批准之后发生什么

设置参考写：

> Your approval lasts for the current session. If the permission prompt offers always, choose it to save an allow rule that you can delete in `/permissions`.

批准默认只覆盖当前会话。提示如果提供 always，选它可以保存一条 allow 规则，之后能在 `/permissions` 里删掉。`yesLasts: "session"` 会去掉保存到以后会话的选项。

批准允许什么，取决于条目写在哪里：

| 条目来源 | 批准后允许什么 |
| --- | --- |
| User settings、managed settings 或 `--settings` | 读取，以及与 `allowWrite` 相同的写入 |
| Project 或 local settings | 没有这个条目时，命令本来就有的访问 |

项目或本地设置里的 ask，批准后不会凭空多出一块写入范围。它只是把这条 ask 拿掉，恢复原先的访问。用户设置、managed settings 或 `--settings` 里的条目，批准后按 `allowWrite` 的方式放开写入。

文档还写：批准之后仍然拦住的，包括 `denyRead`、`denyWrite` 条目，以及 Read、Edit 的 deny 规则。弹出提示，不等于批准后就能访问。旁边如果还有 deny，批准只处理 ask 这一层。

`claude -p` 和 Admin Console、parent settings 的条目，文档写的是拦住且不提问。这一跑里没有提示可答。把 ask 放进 CI 用的配置，作者的判断是：效果接近 deny。

## 一次沙箱访问怎么走

```mermaid
flowchart TD
  Start["沙箱命令访问一条路径"] --> Hit{"命中 sandbox.filesystem.ask？"}
  Hit -->|否| Pass["ask 不拦这次访问"]
  Hit -->|是| Except{"属于不拦的例外？"}
  Except -->|"文件工具、沙箱外命令、已生效的 allowRead 读取、Linux/WSL2 起始目录或工作目录的读取"| Pass
  Except -->|否| Block["拦住这次访问"]
  Block --> Named{"被拦命令的错误点名了这个路径？"}
  Named -->|否| Silent["不出现提示。何种错误不点名，未核实"]
  Named -->|是| Mode{"claude -p，或条目来自 Admin Console / parent settings？"}
  Mode -->|是| NoAsk["拦住，不提问"]
  Mode -->|否| Prompt["Claude 这一轮回复结束后出现提示"]
  Prompt --> Approve{"你批准了吗？"}
  Approve -->|否| Stay["继续拦住"]
  Approve -->|是| Deny{"denyRead、denyWrite 或 Read/Edit deny 仍拦住？"}
  Deny -->|是| Still["批准后仍然拦住"]
  Deny -->|否| Scope{"条目来源"}
  Scope -->|"用户、managed 或 --settings"| Open["允许读，以及与 allowWrite 相同的写"]
  Scope -->|"项目或本地"| Restore["只恢复没有这个条目时本来就有的访问"]
```

图按设置参考的条目画。不是某次真实会话的轨迹。macOS 起始目录那一格没有画进「不拦」，因为文档没有写。

## 两份 ask，管的是两条路

用户设置里可以只写沙箱 ask。下面这份就是文档示例，我没有在 Claude Code 里保存过：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "ask": [
        "~/Notes",
        { "path": "~/Reports", "access": "write", "yesLasts": "session" }
      ]
    }
  }
}
```

如果还要在 Claude 用 Read、Edit 打开 `~/Notes` 之前先问你，需要另写权限规则。下面这份是作者建议的组合，用来说明两者管的是不同的路。我没有实测它在会话里怎么提示：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "ask": ["~/Notes"],
      "denyRead": ["~/Notes/private"]
    }
  },
  "permissions": {
    "ask": ["Read(~/Notes/**)", "Edit(~/Notes/**)"],
    "deny": ["Read(~/Notes/private/**)", "Edit(~/Notes/private/**)"]
  }
}
```

`sandbox.filesystem.ask` 管沙箱命令。`permissions.ask` 管工具调用。`denyRead` 和 Read、Edit 的 deny 在批准之后仍然有效。敏感子路径不要只靠 ask。

[12 月 18 日](https://cfireworks.github.io/2026/12/18/2026-12-18-mcp-param-rules/)写的 ask，是 `permissions.ask` 里的工具规则，例子是 MCP 参数。今天这份 ask 在 `sandbox.filesystem` 下面，对象是路径。名字都叫 ask，列表位置不同，拦住的执行者也不同。

`permissions.ask` 的设置参考写：列出即使在 `acceptEdits` 或 `bypassPermissions` 这类本可直接批准的模式下，仍要先确认的工具用法。沙箱 ask 没有这句。它写的是沙箱命令先被拦住，提示出现在回复结束之后。

## 写进配置之前核对这几条

- 把 ask 只当沙箱命令的暂停确认。它不覆盖 Read、Edit，也不覆盖沙箱外命令。
- 敏感路径同时写 `denyRead`、`denyWrite`，或 Read、Edit 的 deny。批准 ask 不会拆掉这些 deny。
- CI 和 `claude -p` 不要依赖 ask 的提示。文档写这些运行拦住且不提问。
- 批准之后如果仍然失败，先查 deny 规则，再查条目来源。项目或本地设置批准后，只恢复原先就有的访问。
- 用户设置里的 ask 拦住读取时，仓库里位于该路径或之内的部分 `allowRead` 会被排除。仓库放开读取，不等于用户设置里的 ask 已经让路。
- `sandbox.filesystem.disabled` 为 true 时，ask 与 denyRead、denyWrite 一起不再执行。

作者的判断：可靠做法是先问这次访问走哪条路。沙箱命令、文件工具、沙箱外进程，是三件事。再问运行模式。交互会话里，提示也可能要等这一轮结束。非交互运行里，提示可能根本不来。

## 本地模拟按文档条目判定

`python3 demos/sandbox-filesystem-ask/run_demo.py` 是纯本地模拟。它读几份按文档构造的 settings 夹具，输入访问方式、平台、条目来源、运行模式、错误是否点名路径、是否命中 deny，输出是否被 ask 拦、是否会出现提示、批准后是否可访问。断言覆盖上表各行，以及用户设置 ask 排除仓库 `allowRead` 的那一句。macOS 起始目录输出 `unverified`。

我在 2026-12-22 08:28（Asia/Shanghai）连跑两次，最后一行都是 `result=pass`。没有网络。没有运行 Claude Code。没有启动沙箱。这是按文档规则做的本地模拟，不是 Claude Code 实测。

## 写进 ask，只说明沙箱命令会先被拦住

团队把 `~/Notes` 写进 `sandbox.filesystem.ask`，以为每次访问都会先问人。这可以和 Read 工具直接打开笔记同时成立，也可以和 `claude -p` 里拦住却没有提示同时成立。写进 ask，只说明沙箱命令在这条路径上会先被拦住。有没有人被问到、批准后能不能访问，要看访问走哪条路、在哪种模式下运行。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)
* [sandbox.filesystem.ask](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-ask)
* [Sandbox reference](https://code.claude.com/docs/en/sandbox-reference)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)
* [别把项目目录能写当成沙箱里能新建仓库](https://cfireworks.github.io/2026/12/12/2026-12-12-sandbox-allow-new-repositories/)
* [别把写进 settings 的 MCP 参数规则当成已经生效](https://cfireworks.github.io/2026/12/18/2026-12-18-mcp-param-rules/)
* [别把 doctor 没点名当成沙箱路径已经写对本机](https://cfireworks.github.io/2026/12/20/2026-12-20-sandbox-windows-paths/)

## 讨论

你的 `sandbox.filesystem.ask` 写在用户设置、项目设置，还是 managed settings？同一路径上有没有 `denyRead` 或 Read deny？CI 里的 `claude -p` 用的是不是同一份配置？我没有跑过 Claude Code。夹具按 2026-12-22 上午打开的 changelog 和设置参考做本地模拟。
