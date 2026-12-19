---
title: "别把「MCP 技能 GA」当成你的会话已经能用上它：2.1.353 起正式可用，但 claude -p、SDK 和部分云会话仍不支持，Team/Enterprise 要到 1 月 21 日才默认打开"
date: 2026-12-19 10:00:00
updated: 2026-12-19 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - MCP
  - Skills
  - 安全
  - 控制环
description: "不要把「MCP 技能 GA」当成你的会话已经能用上它。Claude Code 2.1.353 的 changelog 只写 Skills from MCP servers are now generally available。GA 说的是发布状态。会话能不能用、加载时谁把关、它和本地技能是不是一回事，要以文档当前列出的条件为准。"
draft: false
---

你把一套本地技能搬到 MCP 服务器上。`SKILL.md` 里写了 `allowed-tools: Read Grep`，正文还有一行 `!` 命令，用来先把只读清单跑出来。早上升级到 2.1.353，changelog 的 Changed 下有一句：Skills from MCP servers are now generally available。你在 CI 里用 `claude -p` 跑同一套流程，`/` 列表里没有 `docs:pdf` 这种名字。

不要把「MCP 技能 GA」当成你的会话已经能用上它。GA 说的是功能的发布状态。它不回答三件实际问题：这个会话能不能用，加载时谁来把关，以及它和本地技能、插件技能是不是一回事。文档当前仍写：`claude -p`、GitHub Actions、Agent SDK，以及 `claude --cloud`、Slack、scheduled tasks 等启动的云会话不支持；Team/Enterprise 用 `/login` 时，组织打开之前是关闭的，2027-01-21 才默认打开；云厂商要管理员打开。MCP 技能还会忽略 11 个 frontmatter 字段、`!` 命令、`@` 文件引用和两个占位符。服务器可以随时改内容。升级看到 GA，先对照自己的会话形态和技能写法，再决定要不要依赖它。

我在 2026-12-19 08:27（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.353`，第一条就是这句）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 18, 2026，这句在 Changed 下）、[v2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)（`published_at` `2026-12-18T20:34:55Z`，北京时间 2026-12-19 04:34:55，`draft` 为 false，`prerelease` 为 false）和前一条 [v2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352)（`published_at` `2026-12-17T18:35:15Z`）。同一轮打开了 [MCP](https://code.claude.com/docs/en/mcp) 的 [Use skills from MCP servers](https://code.claude.com/docs/en/mcp#use-skills-from-mcp-servers)，以及 [Skills](https://code.claude.com/docs/en/skills) 的 [Skills from MCP servers](https://code.claude.com/docs/en/skills#skills-from-mcp-servers)。changelog 那句在 GitHub `CHANGELOG.md`、文档站和 release 正文里是同一句。两份文档页都没有标出版本号。GA 这句没有说明这些条件是否改变。下文以文档当前列出的条件为准。没有跑过 Claude Code。夹具是本地模拟。

[10 月 12 日](https://cfireworks.github.io/2026/10/12/2026-10-12-skills-over-mcp-same-channel/)写过 Skills over MCP 扩展本身：技能身份是主机给服务器的标签加上 URI，名字只是标签。今天不重讲协议。只看可用性和等价性。

<!-- more -->

## GA 是发布状态

changelog **2.1.353** 里，和这次有关的原文只有一句：

> Skills from MCP servers are now generally available

更早的两条还带着 beta。**2.1.332** 写的是 Added skills from MCP servers (beta)。**2.1.347** 写的是云厂商上的 beta，并且点名 `claude -p` 不在里面：

> Added skills from MCP servers (beta) on Bedrock, Vertex, Foundry and other clouds, though not in `claude -p`, if an admin sets `disableDirectMcpSkills` to `false` in managed settings

**2.1.337** 修过一次启动时被限流后技能消失。2.1.353 把标注从 beta 改成 generally available。文档仍按登录方式、套餐、会话类型、连接方式分开写可用性。

作者的判断，不是页上的句子：「GA」是厂商对功能成熟度的说法。「可用」由会话条件决定。GA 之后文档仍列出不支持的场景，两者可以同时成立。读者容易把前者读成后者。

## 第一问：这个会话能不能用

[MCP skill availability](https://code.claude.com/docs/en/mcp#mcp-skill-availability) 开头是：

> When you sign in with `/login` on a Pro, Max, or Ultra plan, MCP skills are on. With `/login` on a Team or Enterprise plan, they're off until your organization turns them on. On January 21, 2027, MCP skills turn on by default for Team and Enterprise plans. On a cloud provider such as Amazon Bedrock, MCP skills are off until your administrator turns them on.

同一段还写：API key 或 Console 登录时打开；long-lived token 也打开。这些登录方式下，claude.ai connectors 不加载。

[Where MCP skills are supported](https://code.claude.com/docs/en/mcp#where-mcp-skills-are-supported) 先列能用的地方：VS Code、Desktop 本地会话、终端，以及 claude.ai/code 或 Desktop、手机应用启动的云会话。下面这张表按文档当前列出的条件整理，没有在 Claude Code 里跑过。

| 条件 | 文档当前怎么写 |
| --- | --- |
| Pro / Max / Ultra，`/login` | 打开 |
| Team / Enterprise，`/login` | 组织打开之前关闭；2027-01-21 起默认打开 |
| API key 或 Console 登录 | 打开。组织使用零数据保留或客户管理密钥时关闭；关掉 product feedback 时也关闭 |
| 云厂商，例如 Amazon Bedrock | 默认关闭，要管理员把 `disableDirectMcpSkills` 设为 `false` |
| `claude -p`、GitHub Actions、Agent SDK | 不支持 |
| `claude --cloud`、Slack、scheduled tasks、claude.ai project threads、self-hosted | 不支持 |
| 自定义 `ANTHROPIC_BASE_URL`、`apiKeyHelper`、`ANTHROPIC_AUTH_TOKEN` | 不支持。云厂商另看 endpoint：经 Claude apps gateway，或 `ANTHROPIC_BEDROCK_BASE_URL` 一类变量指向代理、LLM 网关时，仍关闭 |
| HIPAA 组织；零数据保留组织的云会话 | 不支持 |
| 模型 | 需要 Fable，或 Claude Opus 4.8、Sonnet 5、Haiku 5.5 及以后 |
| 连接 | 非云厂商时，需要直连 Anthropic，并且 feature flag fetching 打开 |

版本门槛也写在同一节前面：MCP 技能需要 Claude Code v2.1.331 或以后；claude.ai connectors 上的技能需要 v2.1.347 或以后。

作者的判断：对团队来说，真正的时间点不是 2.1.353，而是 2027-01-21。那天 Team/Enterprise 默认打开。个人用户则要先确认自己的自动化（`-p`、SDK）不在支持范围内。

2.1.353 的 GA 是否改了任何可用性条件，例如 Team/Enterprise 的默认值、`-p` 是否开始支持，未核实。文档页没有版本号。我没有在 2.1.353 的会话里见过这些开关。

## 第二问：加载时谁把关

[Approvals for MCP skills](https://code.claude.com/docs/en/mcp#approvals-for-mcp-skills) 按模式分开写：

> When Claude tries to load an MCP skill in auto mode, the classifier replaces most prompts and decides without reading the skill. In Manual or acceptEdits mode, you see a prompt.

终端里如果出现 Allow this version，选它之后，在技能文件变化之前可以跳过提示和分类器。要撤掉这次批准，去 `/permissions` 删规则。有 ask 规则，或选了 Restrict to Always ask 时，每次加载都要批准，auto、plan、`bypassPermissions` 也一样。

同一节还有一句：

> When you type a skill's command at the prompt or send it over Remote Control, the skill can load without approval.

手输命令可以不经审批。deny 规则仍能挡住手输命令。页上的例子是：deny `Skill(mcp__docs__*)` 屏蔽该服务器的技能，包括手输命令；deny `Skill(docs:pdf)` 只屏蔽一个；ask `Skill(mcp__docs__*)` 每次询问。allow `Skill(mcp__docs__*)` 批准所有版本，但只对 user/local 范围添加的服务器和 managed 服务器有效，对 connectors、`.mcp.json` 服务器、插件服务器无效。deny 规则不影响普通资源读取。

[Security scanning for MCP skills](https://code.claude.com/docs/en/mcp#security-scanning-for-mcp-skills) 只覆盖部分连接器：claude.ai 上添加的第三方 Directory connectors，以及 Enterprise 保持安全扫描打开时的 custom connectors。原文接着写：

> Anthropic doesn't scan skills from other connectors or servers, including Directory servers added with `claude mcp add`.

> Skills can direct Claude to run code. Servers can change skills at any time. Add only servers you trust.

扫描、审批、权限规则，各自覆盖一部分连接器和加载路径。服务器改内容这件事，页上写成随时可以发生。

未核实的有四处：

- 「Allow this version」按什么判定版本，页上没有写是否按文件摘要。
- 服务器更新技能后，已批准版本的审批何时失效。页上只写 until the skill's files change。
- MCP 技能在 auto 模式下，分类器具体看什么。页上写 decides without reading the skill。
- 2.1.353 的 GA 是否改了审批或扫描的范围。

## 第三问：和本地技能是不是一回事

[Features Claude Code ignores in MCP skills](https://code.claude.com/docs/en/skills#features-claude-code-ignores-in-mcp-skills) 的原文是：

> Because the server supplies the content, you can't use these features of local skills in an MCP skill:

- Frontmatter fields: `allowed-tools`, `disallowed-tools`, `hooks`, `model`, `effort`, `context`, `agent`, `background`, `shell`, `paths`, and `metadata`
- `!` commands
- `@` file references
- `${CLAUDE_PROJECT_DIR}` and `${CLAUDE_SESSION_ID}` substitution

Skills 页后面还有一句：Claude Code ignores `allowed-tools` in a skill from an MCP server。本地技能里，`allowed-tools` 用来让列出的工具在这次调用里少问一次权限。MCP 技能里这个字段不起作用。`hooks`、`disallowed-tools` 同样被忽略。正文里的 `!` 命令不会按本地技能那样注入执行。

[Choose between plugin skills and MCP skills](https://code.claude.com/docs/en/mcp#choose-between-plugin-skills-and-mcp-skills) 给作者的选择是：内容对所有用户相同，放插件；内容取决于用户账号（组织、角色、设置），由服务器提供。同一个技能不要两边都放，否则可能出现两次。页上还写：插件技能可以用 `allowed-tools` 和 `!` 命令，MCP 技能不行。

作者的判断，不是页上的句子：MCP 技能把分发从「装到本机」变成「从服务器读」。好处是内容可以跟账号走。代价是内容不再由本机控制：服务器能随时改，本地技能用来约束行为的 `allowed-tools`、`hooks` 等字段在这里不起作用。它更像远程加载的说明，承担不了带权限声明的本地技能那份工作。

下面这份本地 `SKILL.md` 是按文档字段构造的例子。我没有把它装进 Claude Code，也没有把它放到 MCP 服务器上：

```markdown
---
name: pdf
description: Extract text from a PDF and summarize it.
allowed-tools: Read Grep
disallowed-tools: Bash
hooks:
  PreToolUse:
    - matcher: Bash
      hooks:
        - type: command
          command: ./scripts/deny-write.sh
---

先跑只读清单：

!`python3 ${CLAUDE_PROJECT_DIR}/scripts/list-pdfs.py`

再读 @report.pdf，按上面的清单总结。会话号是 ${CLAUDE_SESSION_ID}。
```

同一份内容如果改由 MCP 服务器提供，按 Skills 页当前列出的忽略项：`allowed-tools`、`disallowed-tools`、`hooks` 这三行不生效；`!` 那一行不按本地技能注入；`@report.pdf` 不按本地文件引用展开；两个占位符不做替换。`name` 和 `description` 仍是技能自己的字段。技能加载之后，Claude 仍可能去调工具、跑命令，那些调用走会话自己的权限规则。

## 一次加载要过几道门

按文档当前列出的条件，一次「使用 MCP 技能」可以画成下面这样。任一环节为否，技能就不可用。图是按文档推的，不是一次真实会话的轨迹。

```mermaid
flowchart TD
  Req["一次使用 MCP 技能的请求"] --> Sess{"会话类型支持吗"}
  Sess -->|"否：claude -p、GitHub Actions、Agent SDK、claude --cloud 等"| No["技能不可用"]
  Sess -->|是| Plan{"登录、套餐、组织开关允许吗"}
  Plan -->|"否：Team/Enterprise 用 /login 且组织未打开；云厂商管理员未打开"| No
  Plan -->|是| Conn{"连接方式支持吗"}
  Conn -->|"否：自定义 ANTHROPIC_BASE_URL、apiKeyHelper、ANTHROPIC_AUTH_TOKEN，或网关、代理"| No
  Conn -->|是| Gate{"审批或规则放行吗"}
  Gate -->|"deny 命中，或扫描拦住"| No
  Gate -->|"ask、Manual 提示、auto 分类器，或手输命令"| Load["加载技能内容"]
  Load --> Ignore["忽略本地特性：11 个 frontmatter 字段、! 命令、@ 引用、两个占位符"]
```

手输命令可以跳过审批，deny 仍然有效。分类器在 auto 模式里具体看什么，图上不画，因为未核实。

## 本地、插件和 MCP，不是同一种技能

| 维度 | 本地技能 | 插件技能 | MCP 技能 |
| --- | --- | --- | --- |
| 分发位置 | 本机目录，例如 `~/.claude/skills/` | 随插件安装到本机 | 从已连接的 MCP 服务器读取 |
| 内容谁控制 | 本机文件 | 插件包 | 服务器。页上写可以随时改 |
| frontmatter 约束 | `allowed-tools`、`hooks` 等按本地规则生效，另有托管设置例外 | 页上写可以用 `allowed-tools` | 11 个字段被忽略 |
| `!` 命令 | 可以注入，受权限检查 | 页上写可以用 | 被忽略 |
| 审批 | 走技能调用和权限模式 | 走技能调用和权限模式 | 另有 MCP 技能审批、扫描、组织开关 |
| 适用会话 | 本机交互和部分自动化，仍受各自限制 | 装上插件的会话 | 文档列出的会话类型；`-p`、SDK、部分云会话不支持 |
| 名字 | 技能名 | `plugin:skill` 一类 | `<server>:<skill>`，例如 `docs:pdf` |

插件和 MCP 那两列的差别，来自 MCP 页的选择说明，以及 Skills 页的忽略项。

## 规则和开关，写成可以核对的片段

要每次确认时，用 ask。要整台服务器的技能都不要，用 deny。下面这份按 MCP 页的例子改写。我没有在 Claude Code 里保存过它：

```json
{
  "permissions": {
    "deny": [
      "Skill(docs:pdf)"
    ],
    "ask": [
      "Skill(mcp__docs__*)"
    ]
  }
}
```

`Skill(mcp__docs__*)` 这种写法需要 Claude Code v2.1.331 或以后。allow 同一条规则时，页上写只对 user/local 范围添加的服务器和 managed 服务器有效。

云厂商要打开，managed settings 里是这一种取值：

```json
{
  "disableDirectMcpSkills": false
}
```

Team/Enterprise 想在 2027-01-21 之后仍保持关闭，连接器一侧由 Owner 选 Keep disabled；其他服务器，包括插件服务器，managed settings 里是另一种取值：

```json
{
  "disableDirectMcpSkills": true
}
```

页上写：若留空，这些服务器的技能会在运行 v2.1.347 及以上的终端、VS Code、本地 Desktop 会话里打开。两处都要改。只改一处，另一类服务器仍按默认走。

## 升级之后按会话核对

- 升级后先看 `/skills` 或 `/` 列表里有没有 `<server>:<skill>`。没有，再看 `/status` 的 Features 行，以及 `claude --debug=mcp`。
- 自动化流程（`claude -p`、Agent SDK、GitHub Actions）不要依赖 MCP 技能。文档把这三类会话列在不支持里。
- 团队管理员记下 2027-01-21。要保持关闭，连接器选 Keep disabled，并把 `disableDirectMcpSkills` 设为 `true`。两处都要改。
- 从本地技能迁移时，检查 `allowed-tools`、`hooks`、`!` 命令是否承担了约束作用。承担了，就不能原样搬到 MCP 服务器上。
- 只连接信任的服务器。需要每次确认时用 ask 规则。手输命令可以不经审批，deny 仍要单独写。

## 夹具按文档条件判断 11 种会话

`python3 demos/mcp-skills-ga/run_demo.py` 在本地按文档条件判断 11 种会话能不能用 MCP 技能，并列出被忽略的本地特性。GA 不作为任何一条判断的输入。我在 2026-12-19 08:27（Asia/Shanghai）跑过这条命令，连跑两次，最后一行都是 `result=pass`。没有网络，没有启动 Claude Code。夹具不代表真实 Claude Code 行为。文档页没有标版本号，夹具也不判断 GA 是否改变了这些条件。

判断函数先看会话类型，再看连接方式、合规、云厂商、套餐。节选如下：

```python
if s["session"] in ("print", "sdk", "github_actions"):
    return False, "claude -p、GitHub Actions、Agent SDK 不支持"
if s["session"] in ("cloud_cli", "slack", "scheduled", "project_thread", "self_hosted"):
    return False, "claude --cloud、Slack、scheduled tasks 等启动的云会话不支持"
if s.get("gateway") or s.get("custom_base_url"):
    return False, "经网关、代理或自定义 ANTHROPIC_BASE_URL 连接时不支持"
```

| 夹具输入 | 夹具结果 |
| --- | --- |
| 个人 Max，终端交互会话 | 可用 |
| 同一账号，CI 里跑 `claude -p` | 不可用 |
| 同一账号，Agent SDK 脚本 | 不可用 |
| `claude --cloud` 启动的云会话 | 不可用 |
| claude.ai/code 启动的云会话 | 可用 |
| Team `/login`，组织没动过设置，今天 | 不可用 |
| Team `/login`，2027-01-21 之后，组织没动过设置 | 可用 |
| Team `/login`，2027-01-21 之后，组织选择保持关闭 | 不可用 |
| Bedrock，管理员没设置 | 不可用 |
| Bedrock，管理员设 `disableDirectMcpSkills: false` | 可用 |
| Max 套餐，经 LLM 网关连接 | 不可用 |

11 条会话判断之后，夹具再核对忽略项一共 15 条：11 个 frontmatter 字段，加上 `!` 命令、`@` 文件引用和两个占位符。样例会话是按文档构造的，不是真实会话抓取的。

## GA 回答的是功能准备好了吗

你把本地技能搬上服务器，又在 changelog 里看到 GA。CI 里的 `claude -p` 没有列出那些技能，和 GA 可以同时成立。GA 回答的是「功能准备好了吗」。它不回答「你这里能用吗」，也不回答「它还是你熟悉的那个技能吗」。先对照会话形态和技能写法，再决定要不要依赖它。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)
* [Use skills from MCP servers](https://code.claude.com/docs/en/mcp#use-skills-from-mcp-servers)
* [Skills from MCP servers](https://code.claude.com/docs/en/skills#skills-from-mcp-servers)
* [MCP 技能跟资源走，名字不是身份](https://cfireworks.github.io/2026/10/12/2026-10-12-skills-over-mcp-same-channel/)

## 讨论

你现在的会话是终端、`claude -p`，还是 `claude --cloud`？`/` 列表里有没有 `<server>:<skill>`？本地技能里的 `allowed-tools` 和 `!` 命令，搬到 MCP 服务器之后还承担约束吗？我没有跑过 Claude Code。夹具按 2026-12-19 08:27（Asia/Shanghai）打开的文档，把 11 种会话各判了一遍。
