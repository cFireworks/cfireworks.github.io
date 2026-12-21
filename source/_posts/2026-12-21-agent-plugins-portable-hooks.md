---
title: "别把插件装上当成钩子已经在查：Agent Plugins 1.1 的钩子只有部分客户端会加载，文件经 shell 或 MCP 改动时也不会带 file.modify 画像"
date: 2026-12-21 10:00:00
updated: 2026-12-21 10:00:00
categories:
  - AI Agent
tags:
  - Agent Plugins
  - hooks
  - MCP
  - Skills
  - 安全
description: "不要把插件装上当成钩子已经在查。Agent Plugins 1.1 让插件把 hooks.json 和技能、MCP 配置放在一起。规范允许客户端只支持部分组件类型，不支持的类型必须忽略。钩子在跑时，只看 file.modify 的检查也覆盖不到经 shell 或 MCP 改文件的路径。"
draft: false
---

团队把一份带 linter 钩子的插件装到几家客户端。技能都能打开，MCP 也能连上。有人改完 `src/app.ts`，以为项目检查已经跑过。另一家客户端里，同一份插件的技能也在，钩子却没有被调用。

不要把插件装上当成钩子已经在查。Agent Plugins 1.1（2026-12-16 发布）让插件把 `hooks.json` 和技能、MCP 配置放在一起。规范 §11.2 允许客户端只支持部分组件类型。§11.3 要求客户端忽略不支持的组件类型。2026-12-21 上午看 Compatible Clients 页：列出 Hooks 的只有 Cursor、GitHub Copilot、ChatGPT & Codex、Kiro、Google Antigravity。VS Code、Hermes Agent、OpenClaw、Grok Bot、NanoClaw、OpenHands、Perplexity Computer、Devin、Command Code 只列了技能和/或 MCP。页面上没有 Claude Code。即使客户端支持钩子，`tool_profile` 也可能缺席。规范说客户端 SHOULD 判断调用是否匹配某个画像，匹配才必须带上，否则必须省略。经非 MCP 的 shell 读文件的调用带的是 `shell` 画像。MCP 工具即使读文件或搜网页也仍是 `mcp` 画像。所以插件装上、技能和 MCP 能用，不等于 `hooks.json` 里的检查已经在跑。钩子在跑，也不等于只看 `file.modify` 的检查覆盖了所有改文件的路径。

我在 2026-12-21 08:23–08:24（Asia/Shanghai）核对了 [Vercel changelog](https://vercel.com/changelog/agent-plugins-1-1-brings-portable-hooks-to-agents)（页面日期 16 Dec 2026）、[钩子作者指南](https://agent-plugins.org/plugin-authors/hooks)、规范 [spec/1.1.0.md](https://github.com/agentplugins/agent-plugins-spec/blob/main/spec/1.1.0.md)（Status: Published）和 [Compatible Clients](https://agent-plugins.org/compatible-clients)。没有在任何客户端里安装这个插件，也没有实测各家会为哪些工具给出哪些画像。夹具是按规范做的本地模拟。

[10 月 15 日](https://cfireworks.github.io/2026/10/15/2026-10-15-agent-plugins-skills-mcp-bundle/)写过 1.0.0 的 `skills/` 和 `mcp.json` 打包，当时钩子还留在各客户端自己的目录里。今天不重讲打包布局。只看 1.1 加进来的可携带钩子：装上之后，检查有没有真的在跑。

<!-- more -->

## 1.1 加了什么

Vercel changelog 的原文是：

> Agent Plugins 1.1 is now available, bringing portable hooks to agents. Plugin authors can package hooks alongside skills and MCP server configurations to run checks, supply context, and automate steps across compatible clients.

同一页的例子是：插件在文件编辑工具之后跑项目 linter，并把发现作为 `additional_context` 交回。公告列出的首发支持是：

> Version 1.1 launches with support in ChatGPT and Codex, GitHub Copilot, Google Antigravity, Grok Build (formerly Cursor), and Kiro.

Compatible Clients 页把同一家写成 Cursor。正文以兼容客户端页为准。公告的叫法不同，这里只记一笔。

`hooks.json` 放在插件根。顶层只有 `$schema` 和 `hooks`。`$schema` 必须与 `plugin.json` 指向同一版本。1.1.0 为 `https://agent-plugins.org/schemas/1.1.0/hooks.schema.json`。处理器字段只有 `command`、`args`、`extensions`。`command` 是单个可执行 token，不是 shell 命令字符串。`${PLUGIN_ROOT}`、`${PLUGIN_DATA}` 只在 `args` 里展开。

五个事件：`SessionStart`、`UserPromptSubmit`、`PreToolUse`、`PostToolUse`、`Stop`。支持可携带钩子的客户端要实现全部五个。画像有六个名字：`mcp`、`shell`、`file.read`、`file.modify`、`web.fetch`、`web.search`。`PreToolUse` 与 `PostToolUse` 的画像可以各自独立缺席。

作者的判断，不是页上的句子：「可携带」说的是包格式。同一个插件在两家客户端装上，技能都在，钩子可能只有一家在跑。

## 哪些客户端会加载钩子

Compatible Clients 页开头写：

> Agent Plugins clients can adopt portable component types incrementally. The clients below document the components and MCP transports they support.

下面这张表按 2026-12-21 上午打开的页面整理。Hooks 一列只记页面有没有列出 Hooks。没有在这些客户端里装过插件。

| 客户端 | 技能 | MCP | Hooks |
| --- | --- | --- | --- |
| VS Code | 有 | stdio、Streamable HTTP、legacy SSE | 未列出 |
| Cursor | 有 | stdio、Streamable HTTP、legacy SSE | 有 |
| GitHub Copilot | 有 | stdio、Streamable HTTP、legacy SSE | 有 |
| ChatGPT & Codex | 有 | stdio、Streamable HTTP | 有 |
| Kiro | 有 | stdio、Streamable HTTP、legacy SSE | 有 |
| Hermes Agent | 有 | stdio、Streamable HTTP | 未列出 |
| OpenClaw | 有 | stdio、Streamable HTTP、legacy SSE | 未列出 |
| Grok Bot | 有 | stdio、Streamable HTTP、legacy SSE | 未列出 |
| NanoClaw | 有 | stdio、Streamable HTTP | 未列出 |
| OpenHands | 有 | stdio、Streamable HTTP | 未列出 |
| Perplexity Computer | 有 | Streamable HTTP、legacy SSE | 未列出 |
| Google Antigravity | 有 | stdio、Streamable HTTP | 有 |
| Devin | 有 | stdio、Streamable HTTP、legacy SSE | 未列出 |
| Command Code | 有 | stdio、Streamable HTTP、legacy SSE | 未列出 |

§11.2 原文：

> A client is not required to support every component type. For example, a skills-only client can conform without supporting MCP servers or hooks, provided it satisfies all applicable requirements.

§7 和 §11.3 第 1 条都写：Clients MUST ignore unsupported component types。§11.3 第 4 条：

> Clients SHOULD report invalid configuration and component failures. Clients MAY report partially unsupported plugins, but lack of support for a component type, MCP transport, or extension is not itself an error.

各客户端在不支持钩子时是否给出提示，未核实。规范只说 SHOULD report 无效配置，并说不支持某组件本身不算错误。「忽略」来自 MUST ignore。页面没列出 Hooks，只说明这一页当前没有把钩子写成该客户端能加载的组件。

## 画像什么时候在，什么时候不在

规范对 `PreToolUse` 写：

> A client SHOULD determine whether a pending call matches a profile defined below. When it determines that a profile applies, it MUST include the corresponding `tool_profile`; otherwise, it MUST omit `tool_profile`.

`PostToolUse` 有对应的一句，判断对象换成已完成的调用和结果。作者指南写：

> Profiles are partial views of calls, not an inventory of all their effects. A file read through a non-MCP shell tool has the `shell` profile; an MCP tool remains `mcp` even when it reads files or searches the web. An absent profile does not establish that an operation has no relevant effects.

`file.modify` 适用于非 MCP、且每次请求的文件改动都能用 `edit`、`write`、`delete`、`move` 表示的工具。目录操作、只改属性、通用 shell 或代码执行工具不算。`operations` 是请求的操作，不是文件系统观察。规范还写：经非 MCP shell 工具改文件，带的是 `shell` 画像，不是 `file.modify`。

事件的 `cwd` 是 agent 的工作目录，不代表工具的工作目录。处理器进程的工作目录是插件根。

下面这张表按规范里的画像规则推。没有在任何客户端里核对某次真实调用带了哪个画像。

| 输入 | 画像 | 只认 `file.modify` 的处理器 |
| --- | --- | --- |
| 非 MCP 的文件编辑工具，客户端判定匹配 | `file.modify` | 按 `operations` 里的路径检查 |
| 非 MCP 的 shell 命令改了文件 | `shell` | 不检查。命令字符串在，路径不在画像里 |
| MCP 工具写了文件或搜了网页 | `mcp` | 不检查。画像仍是 `mcp` |
| 客户端没有判定出画像 | 缺席 | 不检查。缺席不表示这次调用没有改文件 |

作者的判断：画像是部分视图。按画像名过滤的检查，天然漏掉 shell、MCP 这两条路。没有画像时，也不能把「没带 `file.modify`」读成「没改文件」。

```mermaid
flowchart TD
  Load["加载插件"] --> Support{"客户端支持 hooks？"}
  Support -->|"否：MUST ignore"| Skip["忽略钩子。技能和 MCP 照常"]
  Support -->|是| Call["调用处理器"]
  Call --> Profile{"输入有 tool_profile？"}
  Profile -->|否| Fallback["兜底：按项目文件状态检查"]
  Profile -->|是| Name{"名称是 file.modify？"}
  Name -->|是| Check["按 operations 检查请求的路径"]
  Name -->|"否：shell、mcp 或其他"| Fallback
```

图按规范条目画。不是某家客户端的加载轨迹。

## 一份 hooks.json，和一个按画像分支的处理器

`hooks.json` 可以写成这样。`command` 用裸名字 `python3`，脚本路径放在 `args` 里，`${PLUGIN_ROOT}` 只在这里展开：

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.1.0/hooks.schema.json",
  "hooks": {
    "PostToolUse": [
      {
        "command": "python3",
        "args": ["${PLUGIN_ROOT}/hooks/check_edited_files.py"]
      }
    ],
    "Stop": [
      {
        "command": "python3",
        "args": ["${PLUGIN_ROOT}/hooks/check_project_state.py"]
      }
    ]
  }
}
```

带兜底的 PostToolUse 处理器按画像分支。`file.modify` 走请求路径。没有画像、`shell`、`mcp` 时，改扫项目源文件，并写回 `additional_context`。退出码 0 且 stdout 为空，才是 no opinion。我没有把它装进任何客户端：

```python
profile = event.get("tool_profile")
name = profile.get("name") if isinstance(profile, dict) else None

if name == "file.modify":
    findings = lint_paths(paths_from_file_modify(profile), project_root)
    if findings:
        sys.stdout.write(json.dumps({"additional_context": "; ".join(findings)}))
    raise SystemExit(0)

findings = lint_paths(project_source_paths(project_root), project_root)
reason = name or "absent"
note = f"tool_profile is {reason}; scanned project sources as fallback"
if findings:
    note = note + "; " + "; ".join(findings)
sys.stdout.write(json.dumps({"additional_context": note}))
```

作者指南写，可以不启动客户端，直接把 JSON 喂给 stdin。POSIX shell 里可以这样测：

```bash
python3 plugin/hooks/check_edited_files.py <<'JSON'
{
  "hook_event_name": "PostToolUse",
  "session_id": "session-123",
  "cwd": "/workspace/app",
  "tool_use_id": "tool-2",
  "tool_name": "RunCommand",
  "tool_input": {"cmd": "true"},
  "tool_result": "",
  "tool_profile": {
    "name": "shell",
    "input": {"command": "true"},
    "result": {"output": "", "exit_code": 0}
  }
}
JSON
```

只认 `file.modify` 的版本遇到这份输入会保持沉默。带兜底的版本会写出说明。这只证明处理器自己的分支，不证明某家客户端会送出同样的画像。

## 失败不是拒绝

§7.3.2：`hooks.json` 无效、版本不支持或与 `plugin.json` 版本不一致时，客户端必须禁用该插件的可携带钩子组件，继续加载其他组件。单个事件名未知则跳过该事件。单个处理器无效则跳过该处理器。处理器起不来、超时、非零退出、输出无效，都是调用失败，不产生可携带结果。

退出码 0 时，输出为空或只有空白表示 no opinion。`{}` 不是 no opinion。规范原文：

> In particular, `{}` is not a no-opinion result. A nonzero exit status is a handler failure, not a portable decision.

`PreToolUse`：任一 `deny` 阻止调用。否则任一 `allow` 满足自主决定的权限，除非客户端或组织策略要求确认。失败不产生决定，但客户端可以因为处理器失败而拒绝调用。

`PostToolUse`：只能返回 `additional_context`，不能替换工具结果、重试或另起一轮。失败不产生上下文，本身也不阻止 agent 继续。规范原文：

> A failed invocation contributes no context and MUST NOT by itself prevent the agent from continuing.

`Stop` 可返回 `decision: "continue"` 和 `reason`。`continuation_active` 表示这次工作是之前的 Stop 续跑引起的。

作者的判断：钩子失败不等于拒绝。PostToolUse 处理器失败不产生上下文，本身也不阻止 agent 继续。非零退出是失败，不是一种决定。

## 装上之后要核对的四件事

- 装插件后，在目标客户端确认钩子确实被调用。可以让处理器往 `PLUGIN_DATA` 写一行日志。日志出现，只说明这一家、这一次调用到了处理器。
- 检查逻辑不要只认 `file.modify`。对没有画像、`shell`、`mcp` 的调用要有明确的兜底。例如在 Stop 时按项目文件状态整体检查一次。
- 团队规定哪些客户端必须支持钩子。Compatible Clients 页上没列 Hooks 的客户端，按规范可以忽略 `hooks.json`，技能和 MCP 仍可用。
- 处理器用空 stdout 表示 no opinion。不要回 `{}`。不要把非零退出当成 deny。

作者的判断：可靠做法是把「包装上了」和「检查跑过了」分成两步。前一步看安装结果。后一步看目标客户端有没有真正调用处理器，以及处理器有没有覆盖 shell 和 MCP 这两条改文件的路。

## 本地模拟忽略规则和画像缺口

`python3 demos/agent-plugins-portable-hooks/run_demo.py` 是纯本地模拟。它按 §11.2、§11.3 模拟「客户端不支持钩子时忽略」，再把四种 PostToolUse 输入喂给两个处理器。只认 `file.modify` 的版本会漏掉 shell、mcp、无画像。带兜底的版本会记录下来。Stop 处理器按项目文件再查一次。

我在 2026-12-21 08:24（Asia/Shanghai）连跑两次，最后一行都是 `result=pass`。没有网络。没有启动任何 agent 客户端。这是按规范做的本地模拟，不是任何客户端的实测。各支持钩子的客户端实际会为哪些工具给出哪些画像，没有实测。

## 包能装上，只说明格式对了

团队把带 linter 钩子的插件装到几家客户端，技能都能用。这可以和另一家客户端没有跑钩子同时成立。钩子在跑，也可以和 shell 改完文件却没有 `file.modify` 画像同时成立。包能装上，只说明格式对了。检查有没有跑，要在目标客户端确认。

## 扩展阅读

* [Agent Plugins 1.1 brings portable hooks to agents](https://vercel.com/changelog/agent-plugins-1-1-brings-portable-hooks-to-agents)
* [Hooks 作者指南](https://agent-plugins.org/plugin-authors/hooks)
* [Agent Plugins Specification 1.1.0](https://github.com/agentplugins/agent-plugins-spec/blob/main/spec/1.1.0.md)
* [Compatible Clients](https://agent-plugins.org/compatible-clients)
* [Agent Plugins：技能跟配置一起走](https://cfireworks.github.io/2026/10/15/2026-10-15-agent-plugins-skills-mcp-bundle/)

## 讨论

你把带钩子的插件装到了哪几家客户端？装上之后，有没有让处理器往 `PLUGIN_DATA` 写过一行日志？只看 `file.modify` 的检查，有没有给 shell 和 MCP 留兜底？我没有在任何客户端里实测画像。夹具按 2026-12-21 上午打开的规范做本地模拟。
