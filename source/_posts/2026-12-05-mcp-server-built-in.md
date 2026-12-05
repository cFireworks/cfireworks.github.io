---
title: "别把钩子里的 MCP 详情只认 name 和 source：2.1.337 起 Desktop 会给自己的服务器打上 built_in，其中有的会跑命令、控电脑"
date: 2026-12-05 10:00:00
updated: 2026-12-05 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - MCP
  - built_in
  - 控制环
description: "不要把 hooks 收到的 MCP 服务器详情，当成只有 name 和 source 两个字段。2.1.337 起，这份详情里多了 built_in。Claude Desktop 会给它自己的服务器打上这个标记，其中有的会跑命令、控制电脑。Hooks reference 和 Agent SDK 的 McpServerProvenance 今天早上仍只写了 name 和 source。这个字段不是 OTEL 的 tool_source sdk_host_builtin_mcp，也不是 /mcp 界面上的 built-in 分组。"
draft: false
---

有人给 `PreToolUse` 写了一只审计钩子。它只读 `mcp_server.name`，或者只按参考页上的 `name` 和 `source` 做判断，想把「用户自己配的 MCP」和「会控电脑的那类服务器」分开。客户端升到 2.1.337 之后，hooks 收到的这份详情里多了 `built_in`。Claude Desktop 会给它自己的服务器打上这个标记，其中有的会跑命令、控制电脑。还按旧字段做判断的钩子，会把这一层漏掉。

不要把 hooks 收到的 MCP 服务器详情，当成只有 `name` 和 `source` 两个字段。2.1.337 起，这份详情里多了 `built_in`。changelog 写的是：Claude Desktop 会给**它自己的服务器**打上这个标记，其中有的会跑命令、控制电脑。`mcp_server` 这个对象从 2.1.274 就在 `PreToolUse`、`PostToolUse`、`PostToolUseFailure`、`PermissionRequest`、`PermissionDenied` 里。今天新的不是这个对象，是对象上多出来的字段。

Hooks reference 和 Agent SDK 的 `McpServerProvenance`，今天早上仍然只写了 `name` 和 `source`。不要把这个字段写成 OTEL 的 `tool_source: "sdk_host_builtin_mcp"`，也不要写成 `/mcp` 界面上的 built-in 分组。那是另外两路信号。信任决策仍然不要只看 `name` 或 `mcp__<server>__` 前缀。`source` 说的是定义从哪来。`built_in` 说的是 Desktop 有没有把它标成自己的服务器。

我在 2026-12-05 08:26:30–08:26:34（Asia/Shanghai）打开了 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1582739 字节）、[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，299973 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67102 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，53015 字节）、[llms.txt](https://code.claude.com/docs/llms.txt)（53423 字节）、[Agent SDK TypeScript](https://code.claude.com/docs/en/agent-sdk/typescript)（`typescript.md`，340212 字节）、[Agent SDK hooks](https://code.claude.com/docs/en/agent-sdk/hooks)（`sdk` 的 `hooks.md`，50085 字节）、[MCP](https://code.claude.com/docs/en/mcp)（`mcp.md`，188913 字节）、[computer use](https://code.claude.com/docs/en/computer-use)（`computer-use.md`，13111 字节）、[monitoring](https://code.claude.com/docs/en/monitoring-usage)（`monitoring-usage.md`，186742 字节）和 [managed settings](https://code.claude.com/docs/en/managed-settings)（`managed-settings.md`，68905 字节）。同一轮用已认证的 GitHub 连接核对了 releases 列表和 tag [v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)。列表按最新在前，第一页第一条就是这个 tag，后面是 v2.1.336、v2.1.335、v2.1.334、v2.1.333。`published_at` 是 `2026-12-04T19:25:32Z`，北京时间 2026-12-05 03:25:32。不是 draft，也不是 prerelease。tag 端点的正文里有同一句 `built_in`。changelog 页首同为 **2.1.337**，日期 December 4, 2026。没有跑 Claude Code，没有打开 Claude Desktop，没有抓过真实 hook JSON。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/04/2026-12-04-admin-console-hooks-statusline/)记下的 `hooks.md`、`hooks-guide.md`、`changelog.md`、`cli-reference.md`、`llms.txt`、`managed-settings.md` 分别是 299797、67529、1565805、53015、53423、67659 字节。今天 hooks 参考页多 176，指南少 427，changelog 变长，CLI 和 `llms.txt` 长度相同，managed settings 多 1246。仓库里没有 12-04 的原始 markdown，多出来或少掉的句子改了哪几段，未核实。我在今天的 `hooks.md`、指南、CLI、`llms.txt`、SDK 类型页、SDK hooks 页、`mcp.md`、`computer-use.md`、`managed-settings.md` 里搜过 `built_in`。这些页都没有这个字段名。monitoring 里有一处 `is_built_in`，写在 `subagent_completed` 上，说的是子代理是不是内置类型，不是 hook 输入。changelog 里这个字段名只出现在 2.1.337 的 Added。

控制环弧 A 昨天写的是 2.1.336：企业控制台里已经存下的 hooks 和 status line 开始进运行时。今天版本号来到 2.1.337。今天新的不是又一个 hook 事件，是已有 `mcp_server` 对象上多出来的字段。[12 月 3 日](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/) 的 `Interrupt` 也是 changelog 先写、参考页还没补。今天同样。SDK hooks 页没有 `mcp_server` 专节，不是今天的来源。同版本还有插件安装、技能后台、Artifacts 允许名单、控制台登录后续和 auto 模式校验，这里不展开。

<!-- more -->

## 先看有没有对象，再看 source，最后才看这个键

```mermaid
flowchart TD
  Call["工具调用进入钩子"] --> Kind{"哪一类事件"}
  Kind -->|"PreToolUse 等五个事件"| Obj{"输入里有 mcp_server"}
  Kind -->|"Elicitation 或 ElicitationResult"| Only["只有 mcp_server_name"]
  Obj -->|没有| Bare["例如 Bash：不能读 built_in"]
  Obj -->|有| Src["先记 source：定义从哪来"]
  Src --> Key{"键 built_in 在不在"}
  Key -->|不在| Miss["记成字段不存在"]
  Key -->|在| Set["Desktop 给自己的服务器打过标记"]
  Side["OTEL tool_source 与 /mcp 分组不进这条判断"] -.-> Call
```

五个带着 `mcp_server` 的事件，是参考页写明的：`PreToolUse`、`PermissionRequest`、`PostToolUse`、`PostToolUseFailure`、`PermissionDenied`。非 MCP 工具没有这个对象。Bash 这类 CLI 自己的工具，连 `name` 都没有地方放，更读不到 `built_in`。

`PreToolUse` input 今天仍是这一段。对 MCP 工具，输入里还有 `mcp_server`，带服务器的 `name`，以及说明定义出处的 `source`。`source` 的取值包括 `plugin`、`sdk`，以及 `user`、`project` 这类配置 scope。[`McpServerProvenance`](https://code.claude.com/docs/en/agent-sdk/typescript#mcpserverprovenance) 列出全部取值，并说明遇到不认识的值该怎么处理。原文接着写：Base trust decisions on `source` rather than on `name` or the `mcp__<server>__` tool-name prefix。这个字段需要 Claude Code v2.1.274 或更高。Agent SDK 写的是 v0.3.274 或更高。

changelog **2.1.337** 的 Added 原文是：

> Added `built_in` to the MCP server details that hooks receive: Claude Desktop sets it on its own servers, some of which run commands or control the computer

这句确认了三件事：字段名叫 `built_in`；它出现在 hooks 收到的 MCP server details 里；Claude Desktop 会给它自己的服务器打上这个标记，其中有的会跑命令、控制电脑。它没有确认 JSON 类型，没有确认缺省是缺这个键还是 `false`，也没有确认 CLI 或非 Desktop 会话会不会出现这个键。这些一律是未核实。changelog 用的是复数 servers。不要收成「只有某一台服务器才会带这个标记」。

参考页和 SDK 类型今天还没写这个字段。以 changelog 和这条 release 为准。形状等参考页补上再写进策略引擎。

## 六路信号并排

| 维度 | `mcp_server.name` / `mcp__` 前缀 | `mcp_server.source` | `mcp_server.built_in` | OTEL `tool_source` | `/mcp` 的 built-in 分组 | 保留名 |
| --- | --- | --- | --- | --- | --- | --- |
| 从哪一版能依赖 | 对象从 **2.1.274** / SDK v0.3.274。前缀的首见版本这篇不重证 | 同一版，跟对象一起出现 | changelog **2.1.337**（December 4, 2026） | 首见版本这篇不重证。monitoring 今天写成闭集 | **2.1.330**（November 20, 2026）修过插件被列进 built-in | 首见版本这篇不重证。`mcp.md` 今天列了名单 |
| 出现在哪 | hook 输入里的名字，以及工具名上的 `mcp__<server>__` | hook 输入。SDK 的 `CanUseTool` 选项 `mcpServer` 也带它 | hooks 收到的 MCP server details。按事件会不会都带、`CanUseTool` 会不会带，未核实 | `tool_decision` / `tool_result` 上的观测属性 | `/mcp` 界面分组 | 加载规则。配置里用了保留名会跳过并警告 |
| 信任决策能不能当依据 | 不能。参考页要求看 `source`，不看名字，也不看前缀 | 能用来判断定义出处。不认识的值当成配置来源，永远不要当成 `sdk` | 只能做「这个键在不在」的存在性判断。缺失不是已核实的「不是 Desktop 自己的服务器」。类型未核实 | 不能拿来当 hook 闸门。`builtin` 是 CLI 自己的工具 | 不能。这是 UI，而且曾经分错过 | 不能代替 `built_in`。它说的是不要自己注册这些名字 |
| 文档今天有没有写全 | `name` 写了。`built_in` 没写 | SDK 把开放集写全了 | changelog 和 release 写了来历。参考页和 `McpServerProvenance` 没写 | monitoring 写了三个值，以及 Desktop 拥有会话的条件 | changelog 2.1.330 写了修完后的分组 | 列出了五则名字 |
| 常见误用 | `name === "computer-use"` 或前缀当唯一闸门 | `source !== "sdk"` 就放行，或把 `sdk` 当成 Desktop 自己的服务器 | 写成 boolean；缺键当成 `false`；抄到 Elicitation 上 | 把 `sdk_host_builtin_mcp` 或嵌套会话退化成 `"mcp"` 的规则抄进 hook | UI 上写着 built-in 就放行或拦截 | 用保留名列表当唯一闸门 |

SDK 类型今天仍是：

```ts
type McpServerProvenance = {
  name: string;
  source: string;
};
```

`CanUseTool` 表格里的 `mcpServer` 也仍是 `{ name: string; source: string }`。非 MCP 工具不带它。两边都要 Agent SDK v0.3.274 或更高。类型定义里没有 `built_in`。这个回调会不会在 2.1.337 的运行时里多出该字段，页上没写。未核实。

`source` 的集合是开放的。遇到不认识的值，当成配置来源，永远不要当成 `sdk`。文档写了这些取值：

* **`sdk`**：你的应用在进程内注册的服务器。只有 SDK host 能注册。配置出来的服务器再怎么改名也不会报 `sdk`。
* **`plugin`**：插件提供的服务器。`name` 是 `plugin:<plugin-name>:<server-name>`。
* **配置 scope**：`user`、`project`、`local`、`dynamic`、`managed`、`enterprise`、`claudeai`、`agent`。`.mcp.json` 报 `project`。应用通过 `mcpServers` 选项传入、又不是进程内 SDK 服务器的，报 `dynamic`。

除了 `sdk` 之外，`name` 是不可信文本，展示前要转义。信任决策看 `source`，不看 `name`，也不看前缀。

文档没有写 Desktop 自己的服务器会不会把 `source` 报成 `sdk`。未核实。正因为页上没有把这两件事写成同一个字段，审计钩子不能用「不是 `sdk`」代替「没有 `built_in`」。`source` 回答定义从哪来。`built_in` 回答 Desktop 有没有把它标成自己的服务器。

## 最容易写错的几条缝

`mcp_server` 不是今天才有。参考页把对象的版本门写在 v2.1.274。今天新的是 `built_in`。还在用 2.1.336 或更早客户端时，payload 里没有这个键。那是字段不存在，不是「已经核实不是 built-in」。2.1.337 上如果键仍缺失，缺省到底是省略还是 `false`，changelog 和参考页都没写。未核实。两种版本都先记「键不在」，不要收成布尔否。

不要把 `source: sdk` 直接等同于 Desktop 自己的服务器。`sdk` 的定义是：你的应用在进程内注册的那台，而且只有 SDK host 能注册出这个值。Desktop 给自己的服务器打 `built_in`，是 changelog 另写的一句。两句今天没有互相引用。

OTEL 的 `tool_source` 是 CLI 写死的闭集，出现在 [Tool decision event](https://code.claude.com/docs/en/monitoring-usage#tool-decision-event)，不是 hook 输入：

* `"builtin"`：CLI 自己的工具，例如 Bash、Edit。
* `"mcp"`：一般 MCP 服务器。
* `"sdk_host_builtin_mcp"`：内嵌在 Claude Desktop 里的进程内服务器，而且只在 Desktop **拥有** 的会话里。拥有的条件是：从它自己的入口启动（`claude-desktop`、`claude-desktop-3p` 或 `local-agent`），并且不是嵌套子会话。嵌套会话，包括 Claude Code 自己拉起来的，会把这些服务器报成 `"mcp"`。

这是观测属性。嵌套会话里 hook 的 `built_in` 会不会仍被打上，monitoring 没写，hooks 参考页也没写。未核实。不要把这条退化规则抄到 hook 字段上。CLI 的 `"builtin"` 更不是 MCP 的 `built_in`：那些工具没有 `mcp_server` 对象。

`/mcp` 界面上的 built-in 分组是另一路。2.1.330（November 20, 2026）的原文是：Fixed `/mcp` listing plugin servers as built-in: they now stand under "Plugin MCPs", `--mcp-config` and built-in servers under "Other MCPs", and a server's page names its plugin。修完之后，插件服务器在 Plugin MCPs 下，`--mcp-config` 和内置服务器在 Other MCPs 下。这是 UI 分组，而且曾经把插件服务器也标成内置。不要拿来做 hook 里的信任判断，也不要把它写成 2.1.337 的修法。

保留名写在 [Configuration warnings](https://code.claude.com/docs/en/mcp#configuration-warnings)。Claude Code 保留内置服务器的名字，包括 `workspace`、`claude-in-chrome`、`computer-use`、`Claude Preview`、`Claude Browser`。配置里如果用了保留名，加载时会跳过并警告。`claude mcp add` 会拒绝。`Claude Preview` 和 `Claude Browser` 都指向桌面应用预览窗用的那台内置服务器。这是「不要自己注册这些名字」。它不能代替 hook 里的 `built_in`，因为信任决策本来就不该只看 `name`。

[computer use](https://code.claude.com/docs/en/computer-use) 写了一台名为 `computer-use` 的内置 MCP 服务器。默认关闭，要在 `/mcp` 里启用。能力表里有一行：Can run commands on your computer，对应 Terminal、iTerm、VS Code、Warp，以及其他终端和 IDE。这一页用来理解 changelog 那句「有的会跑命令、控电脑」。它不是字段的全部外延，也不是今天的教程。我没有在 `/mcp` 里启用过它。哪些 Desktop 服务器会被打上 `built_in`，changelog 没有列名单。未核实。

`Elicitation` 和 `ElicitationResult` 没有 `mcp_server` 对象。[11 月 25 日](https://cfireworks.github.io/2026/11/25/2026-11-25-elicitation-vs-elicitationresult/) 写过这两只事件的分工，这里不重写。今天的参考页仍是：`Elicitation` 收到 `mcp_server_name`、`message`，以及可选的 `mode`、`url`、`elicitation_id`、`requested_schema`。`ElicitationResult` 收到 `mcp_server_name`、`action`，以及可选的 `mode`、`elicitation_id`、`content`。不要把 `built_in` 写到这两类事件上。

`PermissionRequest` 也带着 `mcp_server`。[11 月 5 日](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/) 和 [11 月 24 日](https://cfireworks.github.io/2026/11/24/2026-11-24-notification/) 写过这只事件和通知的分工，闸门时机不在这里重写。需要拦 MCP 工具时，仍走 `PreToolUse` / `PermissionRequest` 的既有决策。`PostToolUse` 是调用已经发生之后。[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/) 写过事前事后。昨天的企业控制台投放路径、`disableAllHooks`、`allowedAdminConsoleOrgUUIDs`，也不是今天这个输入字段。

## 审计钩子升到 2.1.337 之后

升到 2.1.337 之后，审计钩子除了记 `source`，还要显式读 `built_in`。键不在时，记「字段不存在」。旧客户端根本没有这个键。新客户端上缺省是省略还是 `false`，今天没写。两种都不要收成「一定不是 Desktop 自己的服务器」。

不要用 `name === "computer-use"` 或那份保留名列表当唯一闸门。名字不在名单里，说明不了这台服务器没有 `built_in`。名字在名单里，也说明不了 hook 里这个键在。Desktop 自己的服务器名单，changelog 没有列全。不要把 hook 逻辑写成「`source !== "sdk"` 就放行」，也不要写成「`/mcp` 上写着 built-in 就放行」。

看观测时分开记。嵌套会话里，Desktop 自己的服务器在 OTEL 上可能只是 `"mcp"`。那条规则写在 monitoring，不写在 hook 输入上。两路日志不要自动对账。

在真实 Desktop 会话里抓到一条 hook JSON 之前，不要把字段类型写进策略引擎。先按 changelog 做存在性判断。类型等参考页补上。下面这段是夹具里的模拟，不是抓包。`desktop-own-server` 不是文档里的名字。`built_in` 的值用字符串 `set` 表示 changelog 那句 sets it，不是已核实的 boolean：

```json
{
  "hook_event_name": "PreToolUse",
  "tool_name": "mcp__desktop-own-server__click",
  "mcp_server": {
    "name": "desktop-own-server",
    "source": "<undocumented>",
    "built_in": "set"
  }
}
```

## 夹具只模拟文档里已经写死的部分

`python3 demos/mcp-server-built-in/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。没有跑 Claude Code，没有打开 Desktop，没有把脚本放进 settings。

| 夹具 | 断言 |
| --- | --- |
| `bash_no_mcp_server` | `Bash` 没有 `mcp_server`。`read_built_in=0`。状态是 `no_object` |
| `pre_337_name_and_source_only` | `2.1.336`。有 `name` / `source`，键缺失记成 `absent`。旧钩子把缺失当成「不是 Desktop 自己的服务器」 |
| `desktop_mark_set` | `2.1.337`。占位名，值是 `set`。不把占位 `source` 当成 `sdk`。旧钩子因为名字不在保留名里，把标记漏掉。`only_computer_use_counts=0` |
| `same_name_without_mark` | 名字是 `computer-use`，`source` 是 `user`，键不在。新钩子仍是 `absent`。旧钩子靠保留名把它当成 Desktop 自己的服务器 |
| `plugin_ui_group_ignored` | `source: plugin`。旁边的 `ui_group=built-in` 不抄进钩子。键缺失仍是 `absent` |
| `sdk_source_is_separate` | `source: sdk` 且键不在。`source_is_sdk=1`，`sdk_equated_with_built_in=0` |
| `elicitation_name_only` / `elicitation_result_name_only` | 状态是 `name_only`，`read_built_in=0`。前一条即使误放了带标记的对象，也不读 |
| `boolean_mark_refused` | 值是 boolean 时拒绝，状态是 `refused_boolean` |
| `otel_attribute_not_consulted` | payload 上另放了 `tool_source`。`otel_consulted=0`，`nested_rule_applied=0`。这不是两路信号在真实会话里的对应关系 |
| `object_without_inventing_field_*` | 另外四个带着对象的事件只放了 `name` / `source`。`claimed_built_in_on_all_events=0` |

## 闸门要问到字段，不能停在参考页的旧形状

控制环里的闸门，不但要问事件名，还要问输入对象上到底多了哪些字段、文档有没有跟上。hooks 里的 MCP 服务器详情，从 2.1.337 起不再只有 `name` 和 `source`。`source` 仍是定义出处。`built_in` 是 Desktop 给自己的服务器打的标记，其中有的会跑命令、控电脑。参考页和 SDK 类型今天早上还没写上这个字段。OTEL 的 `sdk_host_builtin_mcp` 和 `/mcp` 上的 built-in 分组，继续走它们自己的契约。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)
* [PreToolUse input](https://code.claude.com/docs/en/hooks#pretooluse-input)
* [McpServerProvenance](https://code.claude.com/docs/en/agent-sdk/typescript#mcpserverprovenance)
* [Configuration warnings](https://code.claude.com/docs/en/mcp#configuration-warnings)
* [Let Claude use your computer from the CLI](https://code.claude.com/docs/en/computer-use)
* [Tool decision event](https://code.claude.com/docs/en/monitoring-usage#tool-decision-event)
* [别把企业控制台里已经存下的 hooks 当成还没进运行时](https://cfireworks.github.io/2026/12/04/2026-12-04-admin-console-hooks-statusline/)
* [别把打断这一轮当成还能走 Stop](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)
* [别把 elicitation_dialog 当成表单闸](https://cfireworks.github.io/2026/11/25/2026-11-25-elicitation-vs-elicitationresult/)
* [别在事后装闸门](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)

## 讨论

你的 `PreToolUse` 审计钩子，现在是只看 `mcp_server.name`，还是已经把 `built_in` 的「键在不在」单独记下来？我没有在 Claude Desktop 里抓过真实 hook JSON。夹具按 2026-12-05 08:26:30–08:26:34 打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
