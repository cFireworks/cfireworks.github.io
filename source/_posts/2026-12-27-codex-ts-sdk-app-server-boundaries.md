---
title: "把 Agent 包成 SDK？拆解 Codex TS SDK 四条硬边界"
date: 2026-12-27 10:00:00
updated: 2026-12-27 10:00:00
categories:
  - AI Agent
tags:
  - Codex
  - Agent Harness
  - SDK
  - MCP
  - 工程实践
description: "把交互式 Coding Agent 包成 TypeScript SDK，远不止每轮起个子进程。Codex 在 2026-12-27 清晨连续合并 8 个硬化 PR，补上进程生命周期、工作目录与符号链接、环境变量与凭据隔离，以及流式终态与可观测通知四条硬边界。"
draft: false
---

团队把 `codex app-server` 接到内部 Harness 上。第一版封装很干净：每轮 `spawn` 一次，JSON-RPC 跑完就关进程，下一轮按 `threadId` resume。演示时一切正常。第二天，上一轮留下的后台命令没了，Code Mode cell 里存过的值也没了。同一天，有人把 `workingDirectory` 指到一条 symlink，相对写授权 `../sibling` 落到了错误目录。父进程里残留的 `CODEX_API_KEY` 还把已保存的 workspace 登录悄悄顶掉。流式回调里，有人把最后一条 `agent_message` 当成 `finalResponse`，拿到的却是 `commentary`。

把交互式 Coding Agent 包成可嵌入的 TypeScript SDK，工作量集中在四条硬边界上：进程要跨轮活着，目录要以调用方视角解析，凭据要按来源隔离，终态要按 phase 选取。2026-12-27 清晨（北京时间 07:44–08:01），`openai/codex` 在 `main` 上连续合并了 8 个 TypeScript SDK 硬化 PR，正好把这四条边界补齐。

我在 2026-12-27（Asia/Shanghai）核对了 [PR #70977](https://github.com/openai/codex/pull/70977)（`merged_at` `2026-12-26T23:44:43Z`，北京时间 07:44:43）、[#70978](https://github.com/openai/codex/pull/70978)（07:46:09）、[#70979](https://github.com/openai/codex/pull/70979)（07:46:43）、[#70980](https://github.com/openai/codex/pull/70980)（07:47:18）、[#70984](https://github.com/openai/codex/pull/70984)（07:59:14）、[#70985](https://github.com/openai/codex/pull/70985)（08:00:43）、[#70986](https://github.com/openai/codex/pull/70986)（08:01:22）、[#70987](https://github.com/openai/codex/pull/70987)（08:01:57）。同一轮打开了 `main` 上的 [`thread.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/thread.ts)、[`appServer.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServer.ts)、[`appServerConnection.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerConnection.ts)、[`appServerCells.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerCells.ts)、[`appServerOptions.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerOptions.ts)、[`appServerResume.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerResume.ts)、[`appServerAuth.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerAuth.ts)、[`appServerEvents.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/appServerEvents.ts)、[`cli.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/cli.ts)、[`turnOptions.ts`](https://github.com/openai/codex/blob/main/sdk/typescript/src/turnOptions.ts) 和 [TypeScript SDK README](https://github.com/openai/codex/blob/main/sdk/typescript/README.md)。仓库里 `sdk/typescript/package.json` 的版本仍是 `0.0.0-dev`。没有安装 `@openai/codex-sdk`，也没有真正拉起过 `codex app-server`。下文代码按已核对的 README 与源码整理调用形状。

[12 月 26 日](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)写过 MCP Servers 工具侧的错误出口与沙箱边界。[12 月 24 日](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)写过 Codex 把长耗时 MCP 收成任务。今天看另一层：把 App Server 包进 TypeScript SDK 之后，Harness 还要自己守住什么。

<!-- more -->

## 每轮起停一次进程，只适合无状态 CLI

SDK README 现在写得很清楚：TypeScript SDK 启动 `@openai/codex` 里的 `codex app-server`，用标准输入输出交换 JSON-RPC。多数情况下，一轮结束后进程会关掉，下一轮再按保存的 thread ID resume。这套模型对「问一句、答一句」够用。Coding Agent 一旦跨轮留下后台命令、Code Mode cell、MCP 状态或 subagent，进程本身就成了状态容器。

作者的判断：CLI 的生命周期跟着人走，人还在终端里，进程就还在。SDK 的生命周期跟着调用方的函数返回走。后面四条边界，都是在把「函数返回」和「会话结束」拆开。

## 进程要跨轮活着，释放权交给最后一个 Thread

[PR #70984](https://github.com/openai/codex/pull/70984) 的 Why 写得很直白：每轮结束后关掉 `codex app-server`，仍在跑的命令会被停掉；按保存的 conversation ID resume，也找不回那些进程。改动是：命令一旦返回 session ID，就把 server 留着，后续轮次继续往里写输入、读未取走的输出。同一 `Thread`，或在同一 `Codex` 客户端上用匹配的启动设置 resume，都可以复用。调用方要在最后用过的句柄上调用 `Thread.close()`，停掉剩余命令并释放 server。保存下来的 conversation 仍然可以 resume。

[PR #70987](https://github.com/openai/codex/pull/70987) 把保活范围扩到工具状态。Code Mode cell、存储值、MCP 状态和 subagent 都活在 App Server 进程里。轮次之间重启进程，resume 或 retry 需要的状态会丢，哪怕那次工具调用已经被打断。源码里，`appServer.ts` 在看到 `Process running with session ID`、Code Mode 的 `exec`、MCP 调用或 subagent 启动时把 `retain` 标上；`appServerConnection.ts` 的 `AppServerSession.keep()` 把空闲连接挂到客户端的 `idleServers`；`appServerCells.ts` 只把旧 cell 触发的工具请求，路由到当前轮同样启用了该工具、且跑在同一 server 上的 callback。空闲期间如果冒出带 `id` 的请求，连接会直接关掉，避免误调上一轮留下的宿主回调。

README 还补了一句容易漏的细节：收到最终的 `turn.completed` 就可以开下一轮；换一个新客户端，或改了启动设置，会拉起新 server，旧进程找不回来。丢掉句柄却不 `close()`，server 可能在客户端还活着时继续跑。

作者的判断：`threadId` 能恢复对话记录，恢复不了进程里的活状态。SDK 必须把「会话身份」和「进程身份」分成两层。调用方也要把 `close()` 写进 `finally`，就像关数据库连接。

## 工作目录要以调用方路径为准

[PR #70979](https://github.com/openai/codex/pull/70979) 处理 symlink。以前 `workingDirectory` 是链接时，App Server 会直接启在目标目录。相对写授权比如 `../sibling`，从目标目录解析，可能授到错误的兄弟目录。链接路径和目标路径还可能加载出不同的项目规则，哪怕两边的配置文件都是空的。修复后，相对写授权按调用方传入的工作目录解析；`additionalDirectories` 里的 `~` 按 CLI 子进程的 home 展开；链接与目标加载出不同的项目设置或不同的 `.codex` 目录时，直接拒绝启动 thread。resume 时保留 sandbox 与 permission profile 的优先级；按名字 resume 前，会翻完所有结果页，确认标题没有歧义。

[PR #70985](https://github.com/openai/codex/pull/70985) 接着改启动目录。把 server 启在 thread 的 `workingDirectory` 里，相对 launcher 路径的解析会变。向 `thread/start` 显式传入目录，还可能让旧版 server 给可写 thread 持久化 project trust。现在 server 在调用方目录启动；解析后的项目目录若与调用方目录不同，再传给新 thread。resume 保留逻辑路径。源码里，`appServerOptions.ts` 同时记下 `serverCwd`、逻辑路径 `logicalCwd` 和 `realpath` 之后的 `cwd`；`cli.ts` 的 `prepareAppServer()` 用调用方目录作为子进程 `cwd`。`preserveTrust()` 在需要时写入 thread 级的 `trust_level: "untrusted"`，挡住旧 server 的隐式信任。

作者的判断：symlink 把「我以为的项目根」和「进程眼里的 cwd」拆成了两个名字。权限、规则文件、相对路径，必须先约定按哪一个名字解析。两边规则不一致时，拒绝启动比猜一个更安全。

## 环境变量里的 Key，先核对再决定留不留

[PR #70980](https://github.com/openai/codex/pull/70980) 处理继承来的 `CODEX_API_KEY`。这把 key 可能悄悄把一轮对话从已保存的 workspace 登录及其组织策略上切走。CLI 还可能把读不到的 keyring 登录报告成未登录。修复后，SDK 在使用继承 key 之前，先核对已保存账号和凭据存储。发现 workspace 登录，或无法排除这种可能，就停在发 prompt 之前。调用方仍可显式传入 `apiKey`，开一条独立的 API key 会话。对 OpenAI 而言，key 经标准输入交给 App Server，并从 CLI 环境里拿掉 `CODEX_API_KEY`。`appServerAuth.ts` 在无法确认已登出时抛出：`CODEX_API_KEY could override a workspace login. Unset it to use the saved account or pass apiKey explicitly to use an API key.`

[PR #70986](https://github.com/openai/codex/pull/70986) 补上另一侧。把 `CODEX_API_KEY` 从 CLI 环境里删干净，会打断依赖它的 provider 认证和 MCP server。把只通过 `apiKey` 传入的 key 再导出到环境里，又会暴露给无关命令。现在的规则是：仅当现有 `CODEX_API_KEY` 与登录 key 匹配，并且已启用的 MCP server 明确请求它，或当前 provider 用它做环境头 / credential helper 时，才把这把 key 留在环境里。这包括带 `credential_process` 的 AWS profile。`providerNeedsEnvironmentKey()` 会核对 MCP 的 `bearer_token_env_var`、`env_http_headers`、`http_headers_helper_env_vars` 和 `env_vars`；项目层若撤销了 helper 授权，就不再保留这把 key。resume 时还会去掉多余的 provider / model 覆盖，避免后续轮次把已保存的 reasoning effort 重置掉。

作者的判断：环境变量是进程级全局状态。SDK 既不能默认继承，也不能默认清空。先证明「当前身份不会被这把 key 改写」，再证明「某个已启用的 helper 确实需要这把匹配的 key」，两道核对都过了，才让它留下。

## 终态按 phase 选，通知先脱敏再交给调用方

[PR #70977](https://github.com/openai/codex/pull/70977) 修的是流式语义。`final_answer` 后面还可能跟着 `commentary`。拿最后一条消息当 `finalResponse`，会拿到旁白；turn summary 还可能让 SDK 把答案再发一次。调用方改一流式 item，后续事件也会被带着改掉。现在 `thread.ts` 的 `run()` 优先取本轮最后一条非空 `final_answer`，否则取最后一条没有 phase 的非空消息；全空时仍按同一优先级。`appServerEvents.ts` 按 turn 记录已完成消息 ID，避免 summary 重放；对外暴露 in-progress item 前做 `structuredClone`。命令还在跑时 `exit_code` 为 `null`；MCP 调用在结果或错误不可用时，`result` 与 `error` 也为 `null`。README 要求用 `!= null` 判断这三项。`run()` 还用内部标记区分「缺失的 usage」和「上报为零的 usage」。

[PR #70978](https://github.com/openai/codex/pull/70978) 给 `run()` 和 `runStreamed()` 加上可选的 `onNotification`，并导出 `TurnNotification`。标准 SDK 事件会省略实时命令输出、终端交互和重试细节。例如错误可以出现在重试之前，App Server 用 `params.willRetry` 报告是否还会再试。回调按顺序等待；handler 抛错或拒绝，这一轮就停。交给调用方的是副本，reasoning 的 `content` 被清空，agent message 的 `moderation` 被置为 `null`。常规 `runStreamed()` 事件流保持不变。README 提醒：通知里可能有文件内容、命令与 hook 输出、工具参数，只应送到可信目的地。

作者的判断：流式协议里，「最后一条消息」和「最终答案」经常不是同一件事。可观测性也一样：底层通知可以给，私有字段要先剥掉。`null` 和 `0`、缺失和空字符串，都要在类型上分开。

## 四条边界要一起验收

```mermaid
flowchart TD
  Caller["Harness 调用 Thread.run / runStreamed"] --> Auth{"凭据核对"}
  Auth -->|workspace 登录或无法排除| Stop["发 prompt 前停下"]
  Auth -->|通过| Launch["在调用方目录启动或复用 app-server"]
  Launch --> Path{"workingDirectory 是否为 symlink"}
  Path -->|link 与 target 规则不一致| Refuse["拒绝启动 thread"]
  Path -->|规则一致| Turn["本轮 JSON-RPC"]
  Turn --> Stream["克隆 in-progress item<br/>按 final_answer 选终态"]
  Stream --> Notify["onNotification 收到脱敏副本"]
  Turn --> Keep{"留下 session ID 或工具状态?"}
  Keep -->|是| Idle["server 跨轮保活"]
  Keep -->|否| CloseTurn["本轮结束后可关进程"]
  Idle --> Next["同一 Thread 或匹配设置 resume"]
  Next --> Close["最后句柄 Thread.close"]
```

图按 2026-12-27 打开的 8 个 PR、README 和上述源码画。凭据核对发生在发 prompt 之前。symlink 规则检查发生在 thread 启动之前。保活发生在本轮已经留下跨轮状态之后。`close()` 由调用方在最后一次使用后触发。

## 天真封装和生产级 SDK 差在哪

下面这张表按 2026-12-27 核对的 PR、README 和源码整理。没有对真实 Codex 做过对照实验。

| 边界 | 天真封装 | 这 8 个 PR 之后的 SDK | 给自研 Harness 的落地建议 |
| --- | --- | --- | --- |
| 进程与跨轮状态 | 每轮结束就关 `codex app-server`，再按 `threadId` resume | 返回 command session ID，或本轮可能创建/变更工具状态时保活；同一 `Thread` 或同一客户端匹配设置可复用；最后句柄调用 `close()` | 把 conversation ID 和进程句柄分开存。后台命令、Code Mode、MCP、subagent 任一出现，就进入保活路径 |
| 目录、symlink 与权限 | 把 server 启在 `workingDirectory` 的 realpath 上，相对写授权跟着目标目录走 | server 启在调用方目录；相对写授权按传入的 `workingDirectory` 解析；link 与 target 规则不一致则拒绝启动；避免旧 server 隐式持久化 project trust | 逻辑路径和物理路径分开保存。resume 用逻辑路径。规则文件对不上就失败，不要默默跟到 target |
| 环境变量与凭据 | 子进程原样继承父进程环境，或一刀切删掉 `CODEX_API_KEY` | 先核对已保存账号与凭据存储；显式 `apiKey` 走 stdin；仅当 MCP 或 provider helper 明确需要且 key 匹配时才保留环境变量 | 登录身份、显式 API key、helper 所需环境变量分成三条通道。无法排除 workspace 登录时，停在发 prompt 前 |
| 流式终态与通知 | 最后一条消息当作最终答案；调用方直接改流式对象；缺失字段当成 `undefined` 或 `0` | `final_answer` 优先；按消息 ID 防重放；in-progress item 先克隆；`exit_code` / MCP `result` / `error` 用 `null`；`onNotification` 给出脱敏后的底层通知 | 终态选择写成独立函数。对外事件做防御性拷贝。可观测回调与业务事件流分开，私有字段默认不出去 |

## 调用方把生命周期和通知处理写进 Harness

下面这段 TypeScript 按 README 的公开调用形状整理。它做四件事：在 `finally` 里 `close()`；用 `onNotification` 看命令输出和 `params.willRetry`；用 `finalResponse` 取终态；用 `!= null` 读 `exit_code`。需要已安装 `@openai/codex-sdk` 和可用的 Codex CLI。我没有在本机跑过这段代码。

```typescript
import { Codex } from "@openai/codex-sdk";

const codex = new Codex();
const thread = codex.startThread({
  workingDirectory: "/path/to/project",
  skipGitRepoCheck: true,
});

try {
  const turn = await thread.run("Start the interactive tool and wait for input.", {
    onNotification({ method, params }) {
      // 实时命令输出不在默认 SDK 事件里。
      if (method === "item/commandExecution/outputDelta") {
        process.stdout.write(params.delta);
      }
      // error 事件可能出现在重试之前，先看 willRetry。
      if (method === "error" && params.willRetry) {
        console.warn("Retrying");
      }
    },
  });

  // finalResponse 已按 final_answer 优先选取，不要再拿 items 的最后一条消息。
  console.log(turn.finalResponse);

  for (const item of turn.items) {
    if (item.type === "command_execution" && item.exit_code != null) {
      console.log(`exit ${item.exit_code}`);
    }
  }

  // 若上一轮留下了仍在跑的命令，同一 Thread 可以继续往 session 里写。
  await thread.run("Send hello to the running tool.");
} finally {
  // 丢掉句柄可能让 server 继续活着。最后一次使用后显式释放。
  await thread.close();
}
```

若要 resume，README 要求保存 `thread.id`，再用 `codex.resumeThread(savedThreadId)`。新客户端或启动设置变了，会拉起新 server，旧的后台命令找不回来。`workingDirectory` 若是 symlink，优先改成直接指向目标项目；link 与 target 规则不一致时，SDK 会在启动前停下。

父进程环境里若可能残留 `CODEX_API_KEY`，先决定这一轮要用保存的 workspace 登录，还是独立的 API key 会话。前者应去掉这把环境变量；后者应显式传 `apiKey`，并避免再把同一把 key 暴露给无关命令。MCP server 或带 `credential_process` 的 AWS profile 若确实要读环境变量，给 helper 单独的变量名更干净。

## 发布前按四层把清单过一遍

自研 Agent Harness 或 SDK 封装时，不管底下是 Codex、别的 CLI，还是自己的 App Server，都可以按下面四层做发布前检查。

1. **进程生命周期单独建模。** 对话 ID 只能恢复记录。后台命令、解释器 cell、MCP 会话、subagent 要单独登记。跨轮还要用的状态，进程就不能在函数返回时关掉。释放动作留给调用方的 `close()`。
2. **逻辑路径和物理路径分开。** 启动目录、项目根、相对权限、resume 路径，先写清楚各用哪一个。symlink 两侧规则不一致时直接失败。向旧版 server 传目录前，先确认它会不会把这次传入写成持久化信任。
3. **凭据按来源隔离。** 继承环境、显式构造参数、helper 所需变量，三条通道分开。发现已保存的组织登录，或无法排除这种可能，就停在发 prompt 之前。需要留给 helper 的 key，必须与当前登录 key 匹配，并且对方明确请求。
4. **终态和可观测性分开验收。** 最终答案按协议字段选，不要按「最后一条」。流式对象对外先拷贝。缺失值用 `null`。底层通知可以给，reasoning 原文和 moderation 元数据默认剥掉。回调失败要能停掉这一轮。

维护者还可以对一下这几条：

- 让一轮命令返回 session ID 后立刻 `run()` 下一轮，确认还能往同一 session 写输入。
- 在最后一个 `Thread` 句柄上调用 `close()`，确认剩余命令被停掉，保存的 conversation 仍能 resume。
- 把 `workingDirectory` 指到一条 symlink，并让 link 与 target 的 `.codex` 规则不一致，确认启动被拒绝。
- 在已保存 workspace 登录的环境里留下 `CODEX_API_KEY`，确认 SDK 停在发 prompt 之前。
- 构造一轮先给出 `final_answer`、再给出 `commentary` 的流，确认 `finalResponse` 仍是那条最终答案。
- 在 `onNotification` 里改一份 item，确认后续 SDK 事件没有被带着改掉。

作者的判断：把 Agent 包成 SDK，第一眼看到的是 `run()` 和 `finalResponse`。真正决定它能不能进生产的，是函数返回之后进程还在不在、路径按谁解析、环境变量会不会改写身份、最后一条消息是不是答案。

## 对话能 resume，只说明记录还在

Harness 按 `threadId` 把会话续上之后，日志里仍然能看到完整的历史消息。这可以和上一轮留下的后台命令已经消失同时成立，也可以和 symlink 把 `../sibling` 授到错误目录同时成立，还可以和继承来的 API key 顶掉 workspace 策略同时成立。对话能 resume，只说明记录还在。进程里的活状态、调用方眼里的工作目录、当前生效的登录身份、以及哪一条消息才是最终答案，要看保活、路径、凭据和终态有没有各自设闸。

## 扩展阅读

* [PR #70977 Preserve final answers and streamed item state in the TypeScript SDK](https://github.com/openai/codex/pull/70977)
* [PR #70978 Expose typed turn notifications in the TypeScript SDK](https://github.com/openai/codex/pull/70978)
* [PR #70979 Preserve TypeScript SDK permissions across symlinks and thread resumes](https://github.com/openai/codex/pull/70979)
* [PR #70980 Guard workspace logins against inherited API keys in the TypeScript SDK](https://github.com/openai/codex/pull/70980)
* [PR #70984 Keep command sessions alive across TypeScript SDK turns](https://github.com/openai/codex/pull/70984)
* [PR #70985 Launch the TypeScript SDK app server from the caller’s directory](https://github.com/openai/codex/pull/70985)
* [PR #70986 Preserve matching API keys for TypeScript SDK helpers and MCP servers](https://github.com/openai/codex/pull/70986)
* [PR #70987 Preserve App Server tool state across turns in the TypeScript SDK](https://github.com/openai/codex/pull/70987)
* [Codex TypeScript SDK README](https://github.com/openai/codex/blob/main/sdk/typescript/README.md)
* [工具报错也能漏 Token？拆解 MCP Servers 2.10.0 四条硬边界](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)
* [长耗时 MCP 别重放 tools/call](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)

## 讨论

你的 Harness 在一轮 `run()` 返回之后，会立刻关掉底层 Agent 进程吗？`workingDirectory` 如果是 symlink，相对写授权按哪一条路径解析？父进程环境里的 API key，会不会在未核对已保存登录之前就被子进程继承？流式回调拿到的「最后一条消息」，有没有按最终答案字段再选一次？我没有真正拉起过 `codex app-server`。上文按 2026-12-27 打开的 8 个 PR、README 和 `main` 上的 TypeScript 源码整理。
