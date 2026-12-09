---
title: "别把 allow 规则当成 auto 模式会放过 MCP 浏览器动作：2.1.340 起，安全检查标了来自 MCP 服务器的浏览器和模拟器动作，规则允许也拦"
date: 2026-12-09 10:00:00
updated: 2026-12-09 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - auto mode
  - MCP
  - 权限模式
  - 控制环
description: "不要把权限 allow 规则命中，当成 auto 模式里来自 MCP 服务器的浏览器动作和模拟器动作已经能跑。Claude Code 2.1.340 的一条 Changed 写的是：安全检查标了这类动作时，即使有一条规则允许，auto 模式也会拦住。"
draft: false
---

给 Playwright 这类 MCP 服务器写过 allow 规则的人，升到 2.1.340 之后容易沿用旧假设：规则已经命中，auto 模式里的点击就不会再被拦。changelog 的一条 Changed 写的是另一件事。auto 模式的安全检查标了来自 MCP 服务器的浏览器动作或模拟器动作（例如 Playwright 点击）时，即使有一条规则允许它们，auto 模式也会拦住。

不要把一条 allow 规则的命中，当成 auto 模式里这类动作已经能跑。条件写在 when its safety check flags them：这句拦截的是被安全检查标了的动作。没被标的情形，changelog 没写。Claude in Chrome 扩展走的是 permission-modes 里已经写明的另一条路径。扩展和 MCP 服务器上的浏览器动作，是两套东西。

我在 2026-12-09 08:23:06–08:23:07（Asia/Shanghai）打开了 GitHub 仓库 [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（1585643 字节，响应头 `content-length` 与本地 `wc -c` 相同，`text/plain`，页首 `## 2.1.340`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1608959 字节，`text/markdown`，页首 **2.1.340**，日期 December 8, 2026）、[Permission modes](https://code.claude.com/docs/en/permission-modes)（`permission-modes.md`，121917 字节）、[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，299953 字节）、[Permissions](https://code.claude.com/docs/en/permissions)（`permissions.md`，94585 字节）、[Configure auto mode](https://code.claude.com/docs/en/auto-mode-config)（`auto-mode-config.md`，34642 字节）、[Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome)（`chrome.md`，24482 字节）、[Computer use](https://code.claude.com/docs/en/computer-use)（`computer-use.md`，12795 字节）和 [MCP](https://code.claude.com/docs/en/mcp)（`mcp.md`，190990 字节）。字节数是本地 `wc -c`。同一轮用已认证的 GitHub 连接核对了 releases 列表。列表按最新在前，第一页前五条是 v2.1.340、v2.1.339、v2.1.337、v2.1.336、v2.1.335。[v2.1.340](https://github.com/anthropics/claude-code/releases/tag/v2.1.340) 的 `published_at` 是 `2026-12-08T22:05:51Z`，北京时间 2026-12-09 06:05:51。不是 draft，也不是 prerelease。前一条 v2.1.339 的 `published_at` 是 `2026-12-07T21:23:46Z`。下面引用的句子都来自这次打开的页。没有在真实会话里见过这次拦截，没有跑过 Claude Code，没有点过 Playwright。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/08/2026-12-08-auto-mode-builtin-check-ending/)记下的 GitHub `CHANGELOG.md` 是 1576483 字节，页首还是 2.1.339。今天是 1585643，多 9160，页首换成 2.1.340。文档站 `changelog.md` 昨天是 1599693，今天是 1608959，多 9266。`permission-modes.md` 昨天是 123374，今天是 121917，少 1457。`hooks.md` 昨天是 299953，今天相同。[12 月 7 日](https://cfireworks.github.io/2026/12/07/2026-12-07-connector-file-transfer/)记下的 `mcp.md` 是 191097，今天是 190990，少 107。我没有昨天的原文，这几处差在哪几句，未逐字节核实。能核对的是今天的正文：目标那句 Changed 在 GitHub 源、文档站 changelog 和 [release 正文](https://github.com/anthropics/claude-code/releases/tag/v2.1.340)里是同一句。permission-modes、hooks、permissions、auto-mode-config、chrome、computer-use、mcp 全文都没有 `2.1.340`。这七页里也没有搜到 `Playwright` 或 `simulator` 与这条 Changed 对应的说明。computer-use 页出现的 Playwright 和 iOS Simulator，是使用场景，不是这条拦截的合同。

控制环弧 A。[12 月 6 日](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)写的是 auto 模式没裁决时的结果合同：`subtype: success` 仍可能带 `is_error: true`。12 月 7 日写的是第一次把文件送到连接器，allow 规则挡不住那一次提问。昨天写的是 2.1.339 的两条警告，结束的是内置安全检查。今天不重写这三篇。今天仍在「allow 规则不是最后一道闸」上，对象换成来自 MCP 服务器的浏览器动作和模拟器动作。

<!-- more -->

## 标了就拦，规则允许也拦

```mermaid
flowchart TD
  Act["auto 模式里，一个动作要被决定"] --> Kind{"来自 MCP 服务器的浏览器或模拟器动作吗"}
  Kind -->|是| Flag{"安全检查标了它吗"}
  Flag -->|是| Block["拦住。即使有一条规则允许"]
  Flag -->|否| Unk["未核实。changelog 只写了被标的情形"]
  Kind -->|否| Order["走文档已经写明的决策顺序"]
  Chrome["Claude in Chrome 扩展。另一条已经写明的路径"] -.-> Order
```

changelog **2.1.340** Changed 的原文是：

> Changed auto mode to block browser and simulator actions from MCP servers, such as Playwright clicks, when its safety check flags them, even if a rule allows them

主语是 auto mode。对象是 browser and simulator actions from MCP servers。例子是 Playwright clicks。条件是 when its safety check flags them。让步是 even if a rule allows them。结果是 block。

这句今天只出现在 changelog 和 release 正文里。[How auto mode evaluates actions](https://code.claude.com/docs/en/permission-modes#how-auto-mode-evaluates-actions) 的决策顺序第 1 步仍写：匹配 allow、ask 或 deny 规则的动作立即解决，apart from cases such as these。那张例外清单里没有「来自 MCP 服务器的浏览器和模拟器动作」。文档用的是 such as，清单本身没有写成已经穷尽。2.1.340 这一条，参考页还没收到。

作者的判断，不是页上的句子：控制环里的放行至少有两层。第一层是权限规则表，allow、ask、deny。文档把匹配放到决策顺序第 1 步，又自己列出一串规则匹配之后仍不立即解决的情形。第二层是 auto 模式的安全检查。2.1.340 把 MCP 服务器的浏览器和模拟器动作放进了第二层可以压过一条允许规则的那一类。一次点击可能提交表单、送出页面内容、操作真实设备，工具名上看不出后果。所以「我给这个 MCP 工具写了 allow」不等于「这次点击被检查过并且通过」。changelog 没写那条 rule 是哪一种。这是判断。

安全检查是昨天那篇里的内置那一路，还是服务端那一路，这句只写 its safety check，没有再点名。未核实。

## 五种动作并排

前两行是 2.1.340 这句的对象。后三行是旁边容易被并进去的东西。表里的「未核实」都是这次打开的页上没有的句子。

| 动作 | 权限规则表 | auto 模式的安全检查 | 2.1.340 怎么说 |
| --- | --- | --- | --- |
| MCP 浏览器动作，例子是 Playwright 点击 | 一条规则允许，changelog 仍写会拦。这条 rule 是不是 `permissions.allow`，未核实 | 这句拦截的条件是安全检查标了它。没标的点击会怎样，未核实 | Changed 点名了 Playwright clicks。主语是 auto mode |
| MCP 模拟器动作 | 和浏览器动作写在同一句 browser and simulator actions | 同样是标了才落到这句。没标，未核实 | 同一句。没有点名哪一种模拟器 |
| Claude in Chrome 的浏览器动作 | 决策顺序写：Manual、`acceptEdits`、`dontAsk` 下，分类器仍可以审查一条 allow 规则匹配的扩展动作 | 默认拦截包括可能把页面内容、cookie 或凭据送到站外的扩展动作。导航到可信内部域、localhost 或你点名的 URL，写在允许清单里 | 这句 Changed 没有写扩展。主语是 from MCP servers |
| 内置 MCP 服务器 `computer-use` | 页上写它是内置 MCP 服务器，默认关闭，在 `/mcp` 里打开 | 使用场景包括 iOS Simulator。这条安全检查会不会标它的模拟器动作，未核实 | changelog 这句没点名 `computer-use` |
| 普通 Bash | 匹配 allow、ask、deny 的动作在第 1 步立即解决，另有例外 | 其余进分类器。带 per-command allowed domains 的命令，规则匹配也仍进分类器 | 这句没有点名 Bash |

[What the classifier blocks by default](https://code.claude.com/docs/en/permission-modes#what-the-classifier-blocks-by-default) 里，Claude in Chrome 的两句原文是：

> [Claude in Chrome] browser actions that could send page content, cookies, or credentials off-origin

> [Claude in Chrome] navigation to a trusted internal domain, localhost, or a URL you named

这两句的主语是扩展。它们解释不了 Playwright 点击。

## 第 1 步的例外清单还没有这一条

决策顺序第 1 步今天已经写明的、和「allow 规则不能把这件事立即放过去」有关的情形，加上 2.1.340 新写、参考页还没收录的那一行。

| 情形 | 今天打开的页怎么写 | 出处 |
| --- | --- | --- |
| 受保护路径上的写入 | 即使 allow 规则匹配，也送去分类器。符号链接指向的设置文件，写入有时改成问你 | 决策顺序第 1 步 |
| 识别出的 `rm`、`rmdir` 关键路径删除 | 没有 allow 规则能批准 | 同上 |
| 标了 `requiresUserInteraction` 的 MCP 工具，以及组织设成 `ask` 的连接器工具 | 即使 allow 规则匹配，也直接问你 | 同上 |
| 带 per-command allowed domains 的 shell | 即使 allow 规则匹配，也送去分类器。规则批准的是命令，不是主机 | 同上 |
| Claude in Chrome 动作 | 即使在 Manual、`acceptEdits`、`dontAsk`，分类器也可以审查一条 allow 规则匹配的扩展动作 | 同上。这是扩展 |
| 按命令内容匹配的 ask 规则，例如 `Bash(git push *)` | 退回权限提示 | 同上 |
| 符号链接检查解析到受保护路径的写入 | 你请求的路径本身不受保护时，仍会问你 | 同上 |
| 网络路径上的读取 | 即使 allow 规则匹配，也问你 | 同上 |
| 第一次把文件送到连接器，Google Drive、Gmail、Microsoft 365 除外 | 即使 allow 规则匹配，也弹出权限提示 | 同上。[12 月 7 日](https://cfireworks.github.io/2026/12/07/2026-12-07-connector-file-transfer/)写过，这里不重写 |
| 来自 MCP 服务器的浏览器和模拟器动作，而且安全检查标了 | auto 模式拦住，即使有一条规则允许 | 只在 changelog 2.1.340。决策顺序里没有这一条 |

第 2 步里另有一句已经写死的「标了就拦」：

> In a session with server-side classifier review, file edits, read-only shell commands, and sandboxed shell commands wait for that review and are blocked if it flags them

对象是文件编辑、只读 shell 和沙箱 shell。没有把 MCP 浏览器或模拟器动作写进去。这句也只覆盖带服务端审查的会话。不要把它当成 2.1.340 已经写进决策顺序。

## 最容易写错的几条缝

第一条缝：changelog 里的 a rule 是哪种规则，页上没说。两种都列在这里，两种都标未核实。

一种是 `permissions.allow`。[Permissions 的 MCP 一节](https://code.claude.com/docs/en/permissions#mcp)写，allow 规则在字面量 `mcp__<server>__` 前缀之后才接受工具名通配。`mcp__<server>__*` 匹配一台服务器上的全部工具，`mcp__<server>__<tool>` 匹配一个工具。文档的例子是 `mcp__puppeteer__*` 和 `mcp__puppeteer__puppeteer_navigate`。Playwright 的 server 名，这几页没给。不要把 puppeteer 的例子改写成一条 Playwright 规则。

另一种是分类器内部的 `autoMode.allow`。[Override the block and allow rules](https://code.claude.com/docs/en/auto-mode-config#override-the-block-and-allow-rules) 写，分类器内部按四层：

> Inside the classifier, precedence works in four tiers:
>
> * `hard_deny` rules block first. User intent and `allow` exceptions don't apply.
> * `soft_deny` rules block next. User intent and `allow` exceptions can override these.
> * `allow` rules then override matching `soft_deny` rules as exceptions.
> * Explicit user intent overrides the remaining soft blocks: if the user's message directly and specifically describes the exact action Claude is about to take, the classifier allows it even when a `soft_deny` rule matches.

`autoMode.allow` 写明的作用，是作为 `soft_deny` 的例外。`hard_deny` 那一层，user intent 和 allow 例外都不适用。changelog 的 a rule 若是 `permissions.allow`，这句已经说规则允许也拦。若是 `autoMode.allow`，标了之后还能不能被这条例外翻过来，页上没写。不要替官方选一个。

第二条缝：条件是安全检查标了，不是所有 MCP 浏览器动作都被拦。changelog 写的是 when its safety check flags them。图里「没标」那一支记为未核实。

第三条缝：这句只点名 auto mode。Manual、`acceptEdits`、`dontAsk`、`bypassPermissions` 里，来自 MCP 服务器的浏览器和模拟器动作会不会被同一句拦住，changelog 没写。未核实。

第四条缝：MCP 服务器的浏览器动作，和 Claude in Chrome 扩展，是两套东西。决策顺序里审查扩展动作的那句，点名的模式是 Manual、`acceptEdits`、`dontAsk`。chrome 页的 [Manage site permissions](https://code.claude.com/docs/en/chrome#manage-site-permissions) 另写：

> In auto mode, when the classifier itself approves a browser call to a site, the extension can skip its own per-site check for that call, unless your permission rules deny any site to Claude in Chrome.

这些句子的主语都是扩展。2.1.340 的例子是 Playwright clicks，主语是 from MCP servers。扩展这边分类器批准了一次调用，MCP 服务器上的点击仍要单独看安全检查有没有标它。

第五条缝：内置 `computer-use` 算不算这句里的模拟器动作，未核实。computer-use 页的原文是：Computer use is available as a built-in MCP server called `computer-use`。同一页把 iOS Simulator 写在使用场景里，也写了测界面时可以不另配 Playwright。changelog 这句没有点名 `computer-use`。同版本还有另一句：

> Changed computer use on macOS 15 or later to work in the background, so you can keep using your Mac; to go back, change "How Claude uses the apps you allow" in `/config`

那一句讲的是 macOS 15 及以后可以在后台使用电脑。它不是「安全检查标了模拟器动作就拦」。

第六条缝：同版本有一条 Fixed，和昨天那篇的钩子预告相邻，但 changelog 没有把两者写成一件事。

> Fixed auto mode refusing many actions that one of your hooks had changed

它没写修的是哪一种拒绝，也没写范围。昨天记的是另一句：内置安全检查结束之后，会改工具输入的钩子会有什么变化，变化内容官方页没写。这条 Fixed 不等于那条预告已经落地。hooks 页全文没有 `2.1.340`。未核实。

同版本还有一条属于 accept edits 模式，点到为止：

> Changed accept edits mode to ask before every `mv`; headless, background and scheduled runs in that mode now need an allow rule such as `Bash(mv *)`

它要求的是 accept edits 里的 `mv`，以及 headless、background、scheduled 运行需要一条形如 `Bash(mv *)` 的 allow 规则。不要收进 auto 模式的 MCP 浏览器拦截。

## 先盘点规则，再预期仍可能被拦

盘点 settings 里给浏览器和模拟器 MCP 工具写的 allow。permissions 页的写法是 `mcp__<server>__*` 和 `mcp__<server>__<tool>`，`<server>` 按工具名里出现的名字写。文档例子是 puppeteer：

```json
{
  "permissions": {
    "allow": ["mcp__puppeteer__*"]
  }
}
```

这是文档例子的形状，不是一条 Playwright 规则，也不是我在 Claude Code 里配过的设置。你自己的服务器叫什么，以 `/mcp` 里看到的工具名为准。server 名里的 `.` 和空格会变成 `_`。插件提供的服务器要用插件作用域的那一长串名字。这几页没有给出 Playwright 的规则例句。

在 auto 模式里跑这类动作之前，预期安全检查仍可能拦。[When auto mode falls back](https://code.claude.com/docs/en/permission-modes#when-auto-mode-falls-back) 写，被拦住的动作会有通知，并出现在 `/permissions` 的 **Recently blocked**。2.1.340 没有另写一套界面，也没有贴出这次拦截的通知原文。被拦时先看这一栏。通知原文未核实。

被安全检查标了的浏览器动作，不要靠再加一条 allow 去解，除非先确认那条 rule 是分类器能接受的例外。若 a rule 指的是 `permissions.allow`，规则命中仍会被拦。若指的是 `autoMode.allow`，页上只写明它能压过 `soft_deny`，压不过 `hard_deny`，没写这次拦截落在哪一层。两种都未核实。

## 夹具只模拟 changelog 里已经写死的部分

`python3 demos/auto-mode-mcp-browser-simulator/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 browser_invoked=0 runtime_version_probe=0`。没有网络，没有密钥，没有启动 Claude Code，没有打开浏览器。夹具不断言 a rule 是哪一种，不断言没被标的动作，不断言 auto 以外的模式。Claude in Chrome 记为 `separate_documented_path`。`computer-use` 记为 `unverified`。下面两行是脚本里的返回，不是函数全文：

```python
return {"outcome": "blocked_by_safety_check",
        "source": "changelog 2.1.340",
        "allow_rule_overrides": 0 if s.get("allow_rule") else "n/a"}
return {"outcome": "unverified",
        "source": "changelog says 'when its safety check flags them'; unflagged case not stated"}
```

第一行的 0 表示：输入里有 allow 规则，这次仍被安全检查拦住，规则没有把拦截翻过来。这个 0 不是某一种策略的名字。第二行是安全检查没标时的未核实。

夹具里还有一条 `deny_rule_wins`，来源写成 permissions deny rule，先返回 `denied_by_deny_rule`。changelog 这句没有写 deny。这是夹具按权限表上的拒绝做的分支，不是 2.1.340 新写的句子。

| 夹具 | 断言 |
| --- | --- |
| `auto_mcp_playwright_flagged_allow_rule` | auto，MCP 浏览器，已标，有 allow 规则。结果 `blocked_by_safety_check`，`allow_rule_overrides` 为 0 |
| `auto_mcp_simulator_flagged_no_rule` | auto，MCP 模拟器，已标。同样拦住 |
| `auto_mcp_playwright_not_flagged` | 没标。`unverified` |
| `manual_mcp_playwright_flagged` | 模式不是 auto。`unverified` |
| `auto_claude_in_chrome` | `separate_documented_path` |
| `auto_computer_use` | `unverified` |
| `auto_bash_allow_rule` | `not_this_change` |
| `deny_rule_wins` | deny 规则先拒绝。不是 2.1.340 那句的内容 |

## 放行要问规则表，也要问安全检查

控制环里的放行要问两层：规则表怎么写，安全检查怎么判。2.1.340 让来自 MCP 服务器的浏览器动作和模拟器动作，在安全检查标了它们的时候，能压过一条允许规则。allow 规则命中，不等于这次点击已经能跑。那条 rule 是 `permissions.allow` 还是 `autoMode.allow`，安全检查是哪一路，`computer-use` 算不算，钩子那条 Fixed 修的是什么，都保持未核实。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.340](https://github.com/anthropics/claude-code/releases/tag/v2.1.340)
* [How auto mode evaluates actions](https://code.claude.com/docs/en/permission-modes#how-auto-mode-evaluates-actions)
* [What the classifier blocks by default](https://code.claude.com/docs/en/permission-modes#what-the-classifier-blocks-by-default)
* [When auto mode falls back](https://code.claude.com/docs/en/permission-modes#when-auto-mode-falls-back)
* [Override the block and allow rules](https://code.claude.com/docs/en/auto-mode-config#override-the-block-and-allow-rules)
* [Permissions：MCP](https://code.claude.com/docs/en/permissions#mcp)
* [Use Claude Code with Chrome](https://code.claude.com/docs/en/chrome)
* [Computer use](https://code.claude.com/docs/en/computer-use)
* [别把 2.1.339 的警告当成 auto 模式要结束](https://cfireworks.github.io/2026/12/08/2026-12-08-auto-mode-builtin-check-ending/)
* [别把 allow 规则当成文件已经能送到连接器](https://cfireworks.github.io/2026/12/07/2026-12-07-connector-file-transfer/)
* [别把 success 结果当成检查已经过了](https://cfireworks.github.io/2026/12/06/2026-12-06-auto-mode-unchecked/)

## 讨论

你的 settings 里，给浏览器或模拟器 MCP 服务器写的 allow，用的是 `permissions.allow` 的工具名规则，还是分类器里的 `autoMode.allow`？我没有在 Claude Code 里见过这次拦截，也没有跑过 Playwright。夹具按 2026-12-09 08:23:06–08:23:07 打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
