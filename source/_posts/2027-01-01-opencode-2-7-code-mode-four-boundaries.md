---
title: "禁掉 Shell 还能编排任务？拆解 OpenCode 2.7 Code Mode 四条边界"
date: 2027-01-01 09:00:00
updated: 2027-01-01 09:00:00
categories:
  - AI Agent
tags:
  - AI Agent
  - OpenCode
  - Code Mode
  - 沙箱
  - Harness
description: "把 webfetch 和内部 API 收进纯解释器沙箱，是把工具调用升级成可编程、可限权、可中断的受控执行面。升级 OpenCode 2.7.0 时，若仍按「禁掉 shell 就够了」或「关掉 experimental 开关」来配权限，会撞上工具面、权限面、生命周期和开关转正这四条新边界。"
draft: false
---

自定义 Agent 的配置里写着 `shell: deny`。你原本指望它只能读代码、出计划，建不了新会话，也拉不起后台编排。升到 OpenCode 2.7.0 之后，模型不再走 `opencode api` 这条 CLI，而是在 Code Mode 里直接 `fetch("opencode:///api/session")`。旧的 shell 规则拦不住这次请求。另一边，只读的 `explore` 若还按「禁 `execute` 就等于禁抓网页」来配，独立 `webfetch` 工具已经没了，URL 也抓不成。

把 `webfetch` 和内部 API 收进纯解释器沙箱（Code Mode），是把「工具调用」升级成「可编程、可限权、可中断的受控执行面」。升级到 OpenCode 2.7.0 时，若仍沿用「禁掉 shell 就万事大吉」或「关掉 experimental 开关」的配法，会直接撞上工具面、权限面、生命周期和开关转正这四条新边界。

我在 2027-01-01（Asia/Shanghai）核对了 [`anomalyco/opencode` v2.7.0](https://github.com/anomalyco/opencode/releases/tag/v2.7.0) 的 Release Notes（`published_at` `2026-12-29T08:51:22Z`，北京时间 2026-12-29 16:51:22）、对应 PR，以及 tag `v2.7.0` 下的 [`packages/codemode/README.md`](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/codemode/README.md)。同一轮读了内置 `explore` / `plan` 的权限源码，以及 [Permissions 文档](https://opencode.ai/docs/permissions/)的 V2 写法。没有在本机部署 OpenCode 2.7.0，也没有跑压测。下文按已核对原文整理；配置片段按文档和源码字段写，没有在真实会话里点过审批。

[12 月 31 日](https://cfireworks.github.io/2026/12/31/2026-12-31-malicious-mcp-packages-pre-handshake-boundaries/)写的是 MCP 握手之前的供应链边界。今天看 OpenCode 自己的 Code Mode：解释器里能跑什么、宿主注入哪些能力、权限规则跟不跟得上 2.7.0 的执行面。

<!-- more -->

## 少两个 JSON Tool，换来的是一整块执行面

独立 JSON Tool 的习惯很好懂：一个能力对应一个工具名，审批框里看见 `webfetch`，就知道模型要抓网页。问题出在返回值。整页 HTML 或 Markdown 一旦进上下文，过滤只能靠模型再读一遍。Code Mode 把过滤、裁剪、串联多次请求放进脚本，交回模型的可以是几行结构化结果。

OpenCode 的 [`@opencode/codemode`](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/codemode/README.md) 走的是自研纯解释器 `psychoscript`：Effect 驱动的编译器、VM 和运行时。README 写得很干脆：与其去沙箱化任意 JavaScript，不如只运行自己实现的语言子集。程序不能直接碰网络、文件系统、进程或应用 API，只能通过宿主注入的 tools 和 extensions 与外界交互。宿主还可以限制执行时间、工具调用次数、输出体积和数据形状。

这和 Cloudflare 在 [Code Mode 博文](https://blog.cloudflare.com/code-mode/)里写的 isolate 路线不同。Isolate 靠运行时隔离挡住危险 API。`psychoscript` 从语言层就不提供 timers、`process`、文件系统、包导入和 `export`。脚本结束时，还没完成的异步工作和工具调用会被自动中断；没 `await` 的 Promise 若拒绝，以 warning 返回。没有显式 `return` 时，最后一个顶层表达式就是结果，`undefined` 会变成 `null`。

作者的判断：Code Mode 的价值在「脚本能在交回上下文之前先处理数据」，前提是权限和执行面治理跟得上。解释器本身没有 `fetch`、没有 shell、没有 `opencode://`。这些能力全是宿主塞进去的。2.7.0 把更多能力塞进这块执行面之后，旧的按工具名关权限会漏。

```mermaid
flowchart TD
  Model["模型写出 Code Mode 脚本"] --> VM["psychoscript 纯解释器"]
  VM --> Tools["宿主注入的 tools"]
  VM --> Ext["宿主注入的 extensions：fetch"]
  Tools --> Shell["tools.shell 等：走 shell 等原权限"]
  Ext --> Http{"URL 方案"}
  Http -->|http / https| Webfetch["webfetch 权限"]
  Http -->|opencode:///api/...| Api["opencode_api 权限"]
  Api --> Dir{"目标目录是否跨目录"}
  Dir -->|是| ExtDir["再查 external_directory"]
  Dir -->|否| Route["按 METHOD + pathname 匹配"]
  ExtDir --> Route
  VM --> End["脚本结束：未完成工作 interrupted"]
```

图按 2027-01-01 核对的 README、Release Notes 和相关 PR 画。`fetch` 是 extension 全局能力，不进工具目录。HTTP(S) 仍受 `webfetch` 约束；`opencode://` 走独立的 `opencode_api`。脚本一结束，未完成的工具调用和异步工作会被打断。

## 三种执行面，差在「谁能碰到宿主」

下面这张表只比较已核对文档里写明的边界，没有对三种运行时做过对照实验。

| 维度 | 传统独立 JSON Tool | 沙箱化 JS / Isolate | OpenCode `psychoscript` Code Mode |
| --- | --- | --- | --- |
| 语言面 | 模型填 JSON 参数，宿主执行一次 | 接近完整 JS，靠 isolate / 运行时隔离 | 只跑显式实现的语言子集 |
| 默认可达能力 | 每个工具自己声明 | 取决于 isolate 放行了哪些宿主绑定 | 无 timers、无 `process`、无文件系统、无包导入、无 `export` |
| 与外界交互 | 一次调用一次返回 | 脚本内可多次调宿主 API | 只能走宿主注入的 tools / extensions |
| 返回上下文 | 工具原始输出容易整页灌入 | 脚本可先过滤再返回 | 同样可先过滤；无显式 `return` 时取最后一个顶层表达式 |
| 结束语义 | 单次调用结束即停 | 取决于宿主是否回收 isolate | 未完成异步工作 / 工具调用被 interrupted；未 await 的拒绝变 warning |
| 宿主限额 | 按工具各自限 | 常见是 CPU / 内存 / 墙钟 | README 列出 `timeoutMs`、`maxToolCalls`、`maxOutputBytes`，默认可不设上限，由宿主决定 |

Isolate 路线能沿用更多现成 JS。`psychoscript` 把没有实现的语法直接判成 `UnsupportedSyntax`。审计时要看的是宿主注入了哪些 globals，以及这些 globals 各自走哪条权限。

## 先看宿主怎么声明一块受控执行面

下面这段按 [`packages/codemode/README.md`](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/codemode/README.md) 的 Quick Start 整理。`Tool.make` 声明输入输出 schema，`CodeMode.make` 做出可复用运行时。授权写在 `execute` 里，描述和 schema 只是给模型看的契约。没有在本机跑过这段代码。

```ts
import { CodeMode, Tool } from "@opencode/codemode"
import { Effect, Schema } from "effect"

// 工具是宿主能力：schema 给模型看，真正的授权放在 execute 里。
const lookupOrder = Tool.make({
  description: "Look up an order by ID",
  input: Schema.Struct({ id: Schema.String }),
  output: Schema.Struct({ id: Schema.String, status: Schema.String }),
  execute: ({ id }) => Effect.succeed({ id, status: "open" }),
})

const runtime = CodeMode.make({
  tools: { orders: { lookup: lookupOrder } },
  // README：timeoutMs / maxToolCalls / maxOutputBytes 默认 unlimited，由宿主决定是否收紧。
  limits: { timeoutMs: 30_000, maxToolCalls: 8, maxOutputBytes: 16_384 },
})

const result = await Effect.runPromise(
  runtime.execute(`
    const order = await tools.orders.lookup({ id: "order_42" })
    // 无显式 return 时，最后一个顶层表达式也会成为结果；这里显式返回裁剪后的字段。
    return { id: order.id, needsAttention: order.status !== "complete" }
  `),
)
```

`result` 永远是 `CodeMode.Result`。成功时带 JSON 安全的 `value`，失败时带诊断。`fetch` 这类 extension 不进 catalog，也不计入 `maxToolCalls`；`search(...)` 会计入。脚本里一旦出现 timers 或 `process`，解释器直接拒绝。

## 边界一：独立 `webfetch` 没了，抓网页改走 Code Mode `fetch()`

[PR #75741](https://github.com/anomalyco/opencode/pull/75741) 删掉了独立 `webfetch` 工具、HTML-to-Markdown 实现和测试，以及不再使用的 `htmlparser2` 依赖。Code Mode 继续通过 `fetch` 全局能力抓取。`webfetch` 这条权限动作还在，历史 tool-part 的渲染也不变。对插件或提示词来说，模型再也看不到名为 `webfetch` 的工具。

[PR #75480](https://github.com/anomalyco/opencode/pull/75480) 把 `psychoscript` 升到 `0.21.0`，让 Code Mode 的 `fetch(url, init)` 接受可选 `signal`。HTTP(S) 请求会把执行期 signal 和调用方 signal 合在一起；调用方不传 `signal` 时，仍走默认超时。`opencode:` 请求没有这层默认超时，但仍尊重调用方 abort。Release Notes 把这件事收成一句：`fetch` 接受 `AbortSignal`。

升级说明写明：网页抓取改走 Code Mode `fetch`，仍受 `webfetch` 权限控制。内置 `explore` 现在默认允许 `execute`；自定义 Agent 若禁用了 `execute`，要直接抓 URL，必须显式放行 `execute`。[PR #77063](https://github.com/anomalyco/opencode/pull/77063) 把 `explore` 的 `execute` 改成无条件允许，并写明：独立 `webfetch` 删除后，若 `full_codemode` 关闭，`explore` 曾经抓不了网页，尽管它的策略允许 `webfetch`。放行 `execute` 之后，HTTP `fetch` 仍靠 `webfetch: allow`；`edit`、`opencode_api` 和 `subagent` 继续被 `explore` 的默认拒绝挡住。tag `v2.7.0` 的 [`agent.ts`](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/core/src/plugin/agent.ts) 里，`explore` 确实同时写了 `webfetch: allow` 和 `execute: allow`。

作者的判断：把抓取收进解释器，是为了让 Agent 在交回上下文之前先过滤、裁剪、串联多次请求，避免整页 HTML 或 Markdown 灌进来。这只有在 `execute`、`webfetch` 和输出限额都配好时才成立。只删工具、不改自定义 Agent 的 `execute` 规则，结果是只读探索 Agent 突然失明。

脚本侧可以长成这样。这是按已核对的 `fetch` 全局能力和 REPL 返回语义写的示意，没有在 OpenCode 会话里执行：

```js
// Code Mode 内抓取：先拿文本，再在解释器里裁剪，只把短结果交回模型。
const controller = new AbortController()
const response = await fetch("https://example.com/changelog", {
  signal: controller.signal, // PR #75480：fetch 接受 AbortSignal
})
const text = await response.text()
const lines = text.split("\n").filter((line) => line.includes("2.7.0"))
lines.slice(0, 20) // 无显式 return 时，最后一个顶层表达式即结果
```

## 边界二：`fetch("opencode:///api/...")` 不再吃 `shell` 规则

[PR #76081](https://github.com/anomalyco/opencode/pull/76081) 把 `fetch("opencode:///api/...")` 的权限从 `shell` 改成独立的 `opencode_api`。匹配资源是「方法 + pathname」，例如 `GET /api/session` 能对上带 `?limit=1` 的请求。`shell: deny` 或 `webfetch: deny` 不再挡住这类调用。模型侧原先提示里的 `opencode api` CLI 回退文案也被拿掉。

[PR #76688](https://github.com/anomalyco/opencode/pull/76688) 去掉 `opencode_api` 功能开关，让这条路径在所有构建里默认可用。访问改由 `opencode_api` 权限、`CodeModeApi.isAvailable`，以及本地环境共同决定；`wrk_` 工作区环境里仍不可用。`opencode_api: "deny"` 会关掉它，并从 `opencode` skill 里拿掉 API 段落。

[PR #77067](https://github.com/anomalyco/opencode/pull/77067) 又收紧了两处。请求里若带了明确目录，会先走 `external_directory` 检查，再问 `opencode_api`。已保存的审批从宽泛的 `POST *` 收成具体路由模式，例如 `POST /api/session/*/compact`、`GET /api/session`。Release Notes 的例子就是 `POST /api/session`。

[PR #77072](https://github.com/anomalyco/opencode/pull/77072) 让内置 `plan` Agent 默认拒绝 `opencode_api`。tag `v2.7.0` 的 [`plan.ts`](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/core/src/plugin/plan.ts) 里写着 `{ action: "opencode_api", resource: "*", effect: "deny" }`，避免 Plan 模式通过 Code Mode 改会话、切 Agent 或建 worktree。用户和插件仍可用 `agents.plan.permissions` 覆盖。

Permissions 文档写明：V2 用 `permissions` 数组，每条规则三个字段 `action` / `resource` / `effect`。`opencode_api` 的资源是 OpenCode API 请求的方法和路径。基础策略默认允许这类请求，`shell` 规则对它们无效。要拦住，需要单独加一条 `opencode_api` 拒绝规则。

作者的判断：过去靠禁 `shell` 来防止 Agent 自我编排、新建会话，这套锁定在 2.7.0 会留下口子。自定义 Agent 若继承了默认的 `*: allow`，再只写一条 `shell: deny`，`opencode_api` 仍然放行。要锁住内部 API，必须显式写 `opencode_api`。跨目录目标还要另看 `external_directory`。

## 边界三：子 Agent 要等后台任务，shell 默认 10 分钟超时

[PR #75744](https://github.com/anomalyco/opencode/pull/75744) 把 `subagent_join` 转正：子 Agent 汇报前会等待后台工作结算，重启恢复、Code Mode 里等待 agent、以及 persistent shell 都变成默认行为。Release Notes 写：子 Agent 现在会等自己的后台工作再汇报；`persistent: true` 会让长驻 shell 进程在这之后继续活着。需要一直跑的服务，例如开发服务器，要显式传 `persistent: true`。

[PR #75726](https://github.com/anomalyco/opencode/pull/75726) 去掉 `codemode_shell_timeout` 开关。Code Mode 的 `tools.shell` 在所有构建里都带超时：默认 10 分钟（`600_000` ms），传 `0` 表示不设超时，原先 2 小时上限也去掉了。超时仍会停掉命令并抛出 `ToolFailure`。PR 还写明：外层 `execute` 超时、直接 `shell` 工具的前台超时，以及 `persistent: true` 被钳到 `0` 的行为，这次都没改。

作者的判断：`subagent_join` 修的是「子 Agent 先报完成、后台命令还在跑」这种假结束。`persistent: true` 把「等任务结束」和「留下长驻服务」拆开。10 分钟默认超时用来防止孤儿命令无限挂死。把 `timeout` 设成 `0` 等于主动放弃这层保护，只适合已经用 `persistent: true` 想清楚生命周期的长驻命令。

## 边界四：压缩检查点记下后台工作，旧开关关不掉

[PR #75467](https://github.com/anomalyco/opencode/pull/75467) 去掉 `compaction_jobs` 开关。压缩检查点现在总会记录会话里仍活跃的子 Agent（`<subagents>`）和正在跑的后台任务（`<background-work>`）。Release Notes 还写：中断会话会同步停止后台 compaction。[PR #76460](https://github.com/anomalyco/opencode/pull/76460) 补的就是这件事：后台摘要跑在 compaction 服务自己的 scope 里，以前打断会话打不到它；现在中断或删除空闲会话都会停掉还在写的摘要。

升级说明把转正名单列全了：`subagent_join`、`codemode_shell_timeout`、`opencode_api`、`compaction_jobs`、`litellm_gateways` 现在一律开启。配置里残留的 `experimental.<flag>` 会被忽略，写成 `false` 也不再起关闭作用。[PR #75096](https://github.com/anomalyco/opencode/pull/75096) 让命名 LiteLLM 网关默认可用。[PR #75716](https://github.com/anomalyco/opencode/pull/75716) 处理的是另一条线：`no_project` 被 Desktop 的实验性 Home 目录设置替代。它和 Code Mode 执行面不是同一件事，但同样说明「experimental 里写 false」已经不是可靠的回滚手段。

作者的判断：开关转正之后，审计配置要改看权限规则和 Agent 策略。压缩检查点带上子 Agent 和后台任务，压缩之后模型还知道哪些工作没结束。中断会话会停掉后台 compaction。这两件事都已经是默认行为。

## 升级前后，权限和开关差在哪

| 项目 | 2.7.0 之前常见配法 | 2.7.0 之后 | 升级时要改什么 |
| --- | --- | --- | --- |
| 抓网页 | 独立 `webfetch` 工具 + `webfetch` 权限 | 工具删除，改走 Code Mode `fetch()`，仍受 `webfetch` 控制 | 自定义 Agent 若禁了 `execute`，要抓 URL 就放行 `execute` |
| 调内部 API | 常靠 `shell` 规则拦 `opencode api` CLI | `fetch("opencode:///api/...")` 走 `opencode_api` | 锁定型 Agent 补上 `opencode_api` 拒绝或收窄规则 |
| `plan` | 以禁编辑为主 | 默认拒绝 `opencode_api` | 覆盖默认前先确认 Plan 模式是否真要调内部 API |
| `explore` | 允许 `webfetch`，`execute` 还受旧开关影响 | 默认允许 `execute`，`opencode_api` 仍被默认拒绝 | 不要再靠禁 `execute` 来「顺便」禁抓网页 |
| 子 Agent 收尾 | `subagent_join` 可关 | 默认等待后台任务结算 | 长驻服务显式 `persistent: true` |
| Code Mode shell | 超时受 `codemode_shell_timeout` 控制 | 默认 10 分钟，`0` 关闭超时 | 不要假设命令会一直挂到会话结束 |
| 压缩 | `compaction_jobs` 可关 | 检查点记录子 Agent 和后台任务；中断会话会停后台 compaction | 删掉指望 `experimental.compaction_jobs: false` 的配置 |
| 实验开关 | `experimental.<flag>: false` 可退出 | 上述五个 flag 常开，残留项被忽略 | 用权限规则替代关开关 |

## 升级 2.7.0 后先做一遍权限审计

下面这段按 [Permissions 文档](https://opencode.ai/docs/permissions/)的 V2 字段，以及上文核对过的升级说明来写。后写的规则覆盖先写的规则。没有在本机加载这份配置。

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "permissions": [
    // 先收紧内部 API：shell 规则拦不住 fetch("opencode:///api/...")。
    { "action": "opencode_api", "resource": "*", "effect": "deny" },
    // 跨目录目标还会再查 external_directory，按项目需要改成 ask 或 deny。
    { "action": "external_directory", "resource": "*", "effect": "ask" }
  ],
  "agents": {
    "reviewer": {
      "description": "只读评审，允许在 Code Mode 里抓取并裁剪文档",
      "mode": "subagent",
      "permissions": [
        { "action": "edit", "resource": "*", "effect": "deny" },
        { "action": "shell", "resource": "*", "effect": "deny" },
        // 独立 webfetch 已删除；要抓 URL 必须同时放行 execute 与 webfetch。
        { "action": "execute", "resource": "*", "effect": "allow" },
        { "action": "webfetch", "resource": "*", "effect": "allow" },
        { "action": "opencode_api", "resource": "*", "effect": "deny" }
      ]
    }
  }
}
```

审计时按这张清单过一遍：

1. 搜配置里的 `experimental.subagent_join`、`experimental.codemode_shell_timeout`、`experimental.opencode_api`、`experimental.compaction_jobs`、`experimental.litellm_gateways`。这些键即使写成 `false` 也会被忽略。
2. 找出所有 `shell: deny` 或「禁止 `opencode api`」的自定义 Agent，确认是否补了 `opencode_api`。
3. 找出禁用 `execute` 的 Agent。它们升级后不能再直接抓 URL。
4. 核对内置 `plan` 是否仍应拒绝 `opencode_api`；若插件覆盖了这条，确认 Plan 模式不会建会话或 worktree。
5. 核对内置 `explore`：现在默认能 `execute`，但仍不应拿到 `opencode_api` 和 `subagent`。
6. 长驻进程改走 `persistent: true`；普通 Code Mode shell 接受默认 10 分钟超时，不要随手写 `timeout: 0`。
7. 需要跨目录调 API 时，同时看 `opencode_api` 和 `external_directory`。已保存审批现在绑在具体路由模式上，旧的过宽批准值得清一次。

作者的判断：2.7.0 把执行面做宽了，锁要改挂到新门上。`execute` 决定能不能进 Code Mode，`webfetch` 决定能不能出网抓取，`opencode_api` 决定能不能碰自己的控制面，`shell` 继续管真正的 shell。四把锁分开写，才对得上现在的调用路径。

## 执行面变宽之后，锁要跟着换位置

回到开头那份只禁了 shell 的配置。独立 `webfetch` 已经不在工具列表里，内部 API 也不再伪装成一条 shell 命令。Code Mode 让 Agent 用脚本过滤网页、串联请求、在授权范围内调用 `opencode://`，这是受控执行面该有的能力。它成立的条件是：语言子集足够窄，宿主注入的每条能力都有自己的权限，脚本和后台任务都能被超时或中断收住，旧开关也不会假装还能关掉已经转正的行为。

升级 2.7.0 之后，先改权限，再决定还要把哪些工具收进 Code Mode。

## 扩展阅读

* [OpenCode v2.7.0 Release Notes](https://github.com/anomalyco/opencode/releases/tag/v2.7.0)
* [`packages/codemode/README.md`（v2.7.0）](https://github.com/anomalyco/opencode/blob/v2.7.0/packages/codemode/README.md)
* [PR #75741：移除独立 webfetch 工具](https://github.com/anomalyco/opencode/pull/75741)
* [PR #75480：Code Mode fetch 支持 AbortSignal](https://github.com/anomalyco/opencode/pull/75480)
* [PR #77063：explore 默认允许 execute](https://github.com/anomalyco/opencode/pull/77063)
* [PR #76081：用 opencode_api 权限门控 opencode:// fetch](https://github.com/anomalyco/opencode/pull/76081)
* [PR #76688：默认启用 opencode:// API fetch](https://github.com/anomalyco/opencode/pull/76688)
* [PR #77067：收紧 opencode:// 的目录检查与保存审批](https://github.com/anomalyco/opencode/pull/77067)
* [PR #77072：plan Agent 默认拒绝 opencode_api](https://github.com/anomalyco/opencode/pull/77072)
* [PR #75744：subagent_join 默认开启](https://github.com/anomalyco/opencode/pull/75744)
* [PR #75726：Code Mode shell 默认超时转正](https://github.com/anomalyco/opencode/pull/75726)
* [PR #75467：compaction_jobs 默认开启](https://github.com/anomalyco/opencode/pull/75467)
* [PR #76460：中断会话时停止后台 compaction](https://github.com/anomalyco/opencode/pull/76460)
* [PR #75096：命名 LiteLLM 网关默认开启](https://github.com/anomalyco/opencode/pull/75096)
* [PR #75716：用实验性 Home 目录替代 no_project](https://github.com/anomalyco/opencode/pull/75716)
* [OpenCode Permissions 文档](https://opencode.ai/docs/permissions/)
* [Cloudflare：Code Mode 与 isolate 路线](https://blog.cloudflare.com/code-mode/)
* [psychoscript](https://github.com/anomalyco/psychoscript)

## 讨论

你现在的自定义 Agent，是只禁了 `shell`，还是已经单独写了 `execute`、`webfetch` 和 `opencode_api`？配置里还有没有指望 `experimental.<flag>: false` 能关掉 2.7.0 已转正的行为？子 Agent 拉起的开发服务器，有没有显式标 `persistent: true`？我没有在本机部署 OpenCode 2.7.0。上文按 2027-01-01 核对的 Release Notes、相关 PR 和 `packages/codemode/README.md` 整理。
