---
title: "长耗时 MCP 别重放 tools/call：拆解 Codex 0.180.0 的 SEP-2663 Tasks 状态机"
date: 2026-12-24 10:00:00
updated: 2026-12-24 10:00:00
categories:
  - AI Agent
tags:
  - MCP
  - OpenAI Codex
  - Agent Harness
  - SEP-2663
  - 工程实践
description: "OpenAI Codex 0.180.0 正式落地 SEP-2663 MCP Tasks。拆解长耗时工具调用为何绝不重放 tools/call、PollSchedule 退避与 TTL 边界、InputRequired 交互、Cancel-on-Drop 与慢客户端进度合并。"
draft: false
---

团队把「创建预发集群」接到 MCP 上。以前 `tools/call` 几百毫秒就回来，Harness 按同步 RPC 写：占一个调用槽，超时就重试，失败再打一次。今天这个工具要跑四分多钟。第一次调用其实已经被服务端收下，客户端却因为轮询超时，又发了一遍同样的 `tools/call`。账单上多出一套集群。同一会话里，另外两个只读工具还在排队，因为第一个调用槽一直没放。远端 UI 刷进度刷到一半，生命周期事件被堵住，屏幕上挂着「Working...」，这一轮其实已经中断了。

当 MCP 工具从几百毫秒的同步 RPC 变成几分钟的长耗时任务，Harness 要补齐的是一套任务契约：协商 SEP-2663、接受 `task_id` 之后立刻释放调用槽、后续只在同一个 peer 上跟任务、瞬态失败只重试 `tasks/get`。`tools/call` 一旦被服务端接受，就不能再重放。否则发单、建集群、跑迁移、扣费这类带副作用的工具会被执行第二次。

我在 2026-12-24 08:32–08:40（Asia/Shanghai）核对了 [rust-v0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0)（`published_at` `2026-12-23T01:47:07Z`，北京时间 2026-12-23 09:47:07，`draft` 为 false，`prerelease` 为 false，tag 指向 commit `cc8ab2ea5654c15673ca3095fee461c88429a0c3`）。同一轮打开了 [PR #68372](https://github.com/openai/codex/pull/68372)（`merged_at` `2026-12-16T01:27:52Z`）、[PR #68972](https://github.com/openai/codex/pull/68972)（`merged_at` `2026-12-17T23:02:33Z`），以及 tag 上的 [`tool_task.rs`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/rmcp-client/src/tool_task.rs)、[`event_queue.rs`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-remote-client/src/event_queue.rs)、[app-server README](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/README.md)。截至这一轮，GitHub 上更新的 `rust-v0.181.0-alpha.*` 都是 prerelease，latest 稳定版仍是 0.180.0。协议侧对照了 [SEP-2663](https://modelcontextprotocol.io/seps/2663-tasks-extension) 和 [Tasks 扩展规范 2026-07-28](https://tasks.extensions.modelcontextprotocol.io/specification/2026-07-28/tasks)。没有跑过 Codex，没有对真实 MCP Server 发过 `tools/call`。下文夹具是按源码规则做的本地模拟。

[12 月 23 日](https://cfireworks.github.io/2026/12/23/2026-12-23-opus-5-6-harness-breaking-changes/)写过切到 Opus 5.6 之后，MCP 工具表中途变化会让 thinking block 前缀校验失败。今天不重讲模型请求。今天只看 Codex 0.180.0 把长耗时 MCP 调用收成任务之后，Harness 必须守住的状态机。

<!-- more -->

## 0.180.0 把长耗时 MCP 收成可跟随的任务

[0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0) 的 New Features 里有一句：

> Codex can follow long-running MCP tasks to completion and display live progress in the TUI and `codex exec`. (#68372, #68972)

Documentation 另有一句：Documented how app-server clients receive progress updates for long-running MCP tasks. (#68972)

[PR #68372](https://github.com/openai/codex/pull/68372) 的 Why 写得很直白：服务端可以先收下工具调用、在结果就绪前返回 task ID；Codex 要跟到任务结束，同时不堵住其他调用，也不重复原来的工具调用。What changed 列出三件事：协商成功后用 `tasks/get` 轮询、用 `tasks/update` 回答输入、把完成结果交回去；服务端接受任务后立刻释放 call slot；调用方丢掉 pending task 时请求取消。同一段还写：`mcp/www_authenticate` 留给交互式登录，但从 history 和 diagnostic traces 里拿掉。

[PR #68972](https://github.com/openai/codex/pull/68972) 补的是可见性：从初始任务响应和后续轮询里报告状态变化；阶段开始却没有消息时，回退到 `"Working"` 或 `"Waiting for input"`；重复消息跳过；轮询省略消息时保留上一条有效进度。进度事件是 `item/mcpToolCall/progress`。慢客户端上，待发送的进度会合并，好让必须送达的事件还能出去。

SEP-2663 把扩展标识写成 `io.modelcontextprotocol/tasks`。客户端在能力里声明支持，服务端按请求自行决定返回标准结果还是 `CreateTaskResult`。客户端声明了扩展，并不等于这一次一定拿到任务。协商成功的客户端必须同时准备好处理 `CallToolResult` 和 `CreateTaskResult`。规范还写：服务端返回 `CreateTaskResult` 之前，任务必须已经持久创建，随后的 `tasks/get` 要能查到这个 `taskId`。

作者的判断：协议解决的是「结果可以晚到」。Harness 还要自己解决「晚到期间调用槽、重试、输入、取消、进度、慢客户端」这六件事。0.180.0 的源码把这六件事写进了同一条状态机。

## 接受任务之后，原调用槽立刻释放，后续绝不重放 `tools/call`

[`tool_task.rs`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/rmcp-client/src/tool_task.rs) 文件头两行是：

```rust
//! Drives SEP-2663 Tasks on the peer that accepted a tool call. A task never
//! falls back to issuing a new tool call when a follow-up request fails.
```

`call()` 先看 `peer_info().capabilities.extensions` 里有没有 `TASKS_EXTENSION_ID`。协商成功后，如果 `tools/call` 返回 `ServerResult::CreateTaskResult`，立刻转成 `ToolResponse::Pending(Box<PendingTask>)`；否则按普通同步结果走 `ToolResponse::Complete(CallToolResult)`。源码注释写：per-request timeout 在服务端接受调用时结束；后续请求继续用原来的 peer，并且不重放 `tools/call`。

这就是并发槽位能腾出来的原因。任务被接受、`task_id` 到手，原调用槽就可以释放，同一会话里其他工具调用不必再等这几分钟。

后续 `tasks/get` 如果碰到瞬态错误，`poll()` 只在接受任务的那个 peer 上重试这次读取。等待间隔取 `interval.max(backoff)`。一次失败轮询和它的重试共享同一个 caller deadline，OAuth token 刷新耗时不算进这段预算。注释写：Retry only the read, on the accepting peer。失败之后走 `redact_task_http_error`，调用以错误结束。状态机停在「任务已接受」，不会回到「再发一次 `tools/call`」。

作者的判断：把「工具超时」和「轮询超时」写成同一条重试，是长耗时 MCP 最常见的事故源。同步 RPC 的超时，常常意味着对端没做成。任务模型里，`tools/call` 成功返回 `task_id`，只说明服务端已经接下这份工作。后面任何一次 `tasks/get` 失败，都只说明这次读取没做成。

## 轮询节奏听服务端的，TTL 从第一次任务响应起算

`PollSchedule` 的注释是：Keep the most recent server hint, including intervals longer than a minute. 服务端给了 `poll_interval_ms`，客户端就用最新一次提示，超过 1 分钟也不强行缩短。如果这次没给，就沿用上一次记下的 `server_ms`。

服务端返回 `0` 时，源码强制改成 `100ms`。注释写：A zero hint must not turn the poll loop into a tight retry. 没有这道兜底，`poll_interval_ms = 0` 会把轮询打成空转。

服务端从未给过 `poll_interval_ms` 时，客户端走自己的退避：`fallback` 每次 `* 2`，再夹到 `1s` 到 `30s`。`Duration` 默认从 0 开始，第一次 `0 * 2` 仍是 0，夹紧之后落到 `1s`，随后是 `2s`、`4s`，直到 `30s`。

TTL 边界只出现在这条无提示退避路径上。`drive()` 开头写：Measure every TTL from the initial task response, even if the server changes it on a later poll. `ttl_ms` 从收到初始任务响应的那一刻起算。剩余时间 `remaining = ttl.saturating_sub(elapsed)`。如果 `remaining` 还没归零，并且 `remaining <= fallback`，本次等待改成 `remaining / 2`，争取在服务端允许淘汰之前再查一次。注释同时写：Expiry permits eviction but does not prove the result is gone. 到期只说明服务端可以丢掉这份任务，并不直接证明结果已经消失。

作者的判断：客户端如果把「TTL 到了」直接翻译成「任务失败，重放 `tools/call`」，会同时踩中两个坑。一个是结果可能还在。另一个是副作用可能再执行一次。TTL 边界上该做的是再抢查一次 `tasks/get`。

## 运行中要输入、Drop 时取消、认证挑战不落盘

任务进入 `TaskStatus::InputRequired` 时，客户端通过 `tasks/update` 回传用户输入。`drive()` 用 `BTreeMap<String, TryMaybeDone<_>>` 同时盯着尚未完成的输入提示，以及下一轮 `tasks/get`。注释写：Borrow the prompts so an intervening poll can reconcile the input IDs without losing pending prompts or completed answers. 已经答复过的 input ID 记在 `answered` 里。过期的 `tasks/get` 仍可能带回已经确认过的输入，所以只保留当前快照里还在的 ID。空的 `input_requests` 会直接失败。用户答完一轮之后，`fallback` 被清零，下一轮无提示退避重新从短间隔开始。

`TaskOptions::cancel_on_drop` 通过 `TaskCancellation` 注册：`PendingTask` 被调用方丢掉时，向服务端发 `tasks/cancel`。用户中断、上层超时，都会走到这条路。`finish()` 用 `tokio::select!` 同时等 `drive()`、全局 `shutdown` 和传输层 `wait_for_close`。后两条一旦先到，就调用 `self.cancellation.disarm()`，再返回 `TransportClosed`。连接已经断了，再发取消没有意义。`Drop` 里如果任务已经是终态，或者 service 已关闭，也会先 disarm。

SEP-2663 把取消写成合作式：客户端发出 `tasks/cancel` 表达意图，服务端决定何时停下；发出之后客户端可以丢掉本地状态，不必再轮询到 `cancelled`。Codex 的 Drop 钩子做的是把这份意图送出去。

PR #68372 还写了一条容易漏的卫生规则：交互式登录需要的 `mcp/www_authenticate` 留给实时认证流程，但从会话历史（rollout）和诊断 trace 中剔除。认证挑战如果跟着工具结果写进历史，后面每一次回放都会带着它。

## 进度要防抖，中断的 turn 要在 `turn/completed` 上清干净

服务端轮询时经常省略没变化的 `statusMessage`。`Progress` 的注释写：Some servers omit an unchanged statusMessage, so an empty poll should not erase the last useful update. 空轮询如果把 UI 擦成空白，用户会以为任务停了。

只有阶段切换、并且这一拍没有具体消息时，才回退到 `"Working"`（`TaskStatus::Working`）或 `"Waiting for input"`（`TaskStatus::InputRequired`）。同一阶段、消息为空或与上一条相同，直接跳过。其他状态不走这条进度回退。

[app-server README](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/README.md) 的 MCP task progress 一节写：

> While a turn waits for an MCP task, `item/mcpToolCall/progress` carries the latest `message`. Match its `threadId`, `turnId`, and `itemId` to the thread, turn, and `item.id` in `item/started` and update that item's status in place. Codex skips repeated status messages. Clear the item's progress when its result arrives in `item/completed`. On `turn/completed`, clear any remaining progress for that turn. An interrupted turn can end before an MCP call emits `item/completed`.

被打断的 turn 可能在没发出 `item/completed` 之前就结束。客户端如果只在 `item/completed` 时清进度，UI 会留下一条僵尸「Working...」。`turn/completed` 是这一轮的最后一道闸。

## 慢客户端只合并可选进度，关键事件原样通过

长任务会持续推进度。远端 UI 如果消费慢，无界队列会把内存堆高；普通有界队列则会反压，把必须送达的生命周期事件也堵住。

[`event_queue.rs`](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-remote-client/src/event_queue.rs) 文件头写：Only optional MCP progress is bounded. The first update reserves a queue position between item start and completion, and later updates replace its message in place.

实现上，底层仍是 `mpsc::unbounded_channel`。只有 `McpToolCallProgress` 走合并：key 是 `(thread_id, turn_id, item_id)`。第一条进度在 `item/started` 和 `item/completed` 之间占住一个队列位置，后续同 key 的进度只替换这份 `message`，不再往队列里追加。`ServerRequest`、`item/started`、`item/completed` 以及其他非进度事件，原样进入队列。`progress_capacity` 用满、并且来的是一个新 key 时，这条进度直接丢弃，发送仍返回成功。已经占住位置的那条，继续被更新成最新消息。

作者的判断：进度是可丢的最新值，生命周期事件是必须按序到达的事实。把两类事件放进同一种队列策略，慢客户端要么爆内存，要么把 `item/completed` 堵在一串过期的「Working 37%」后面。

## 一次长耗时调用怎么走

```mermaid
sequenceDiagram
  participant H as Agent Harness
  participant P as 接受任务的 peer
  participant U as UI / 慢客户端
  H->>P: tools/call（已协商 SEP-2663）
  alt 返回 CallToolResult
    P-->>H: 同步完成，按普通工具结果处理
  else 返回 CreateTaskResult
    P-->>H: task_id
    Note over H: 释放 call slot。此后只跟这个 task_id
    loop 直到 completed / failed / cancelled
      H->>P: tasks/get
      P-->>H: working / input_required / 终态
      H-->>U: item/mcpToolCall/progress（可原地合并）
      opt status = input_required
        H->>P: tasks/update（回传用户输入）
      end
      opt tasks/get 瞬态失败
        Note over H,P: 同一 peer 上重试 tasks/get<br/>共享 caller deadline<br/>绝不重放 tools/call
      end
    end
    opt 调用方丢弃 PendingTask
      H->>P: tasks/cancel
    end
    opt 传输断开或全局 shutdown
      Note over H: disarm 取消钩子，返回 TransportClosed
    end
    H-->>U: item/completed 清进度；若中断则在 turn/completed 清残留
  end
```

图按 `tool_task.rs`、`event_queue.rs` 和 app-server README 画。不是某次真实会话的轨迹。同步 `CallToolResult` 那一支没有画进度合并，因为那条路不进入 Tasks 状态机。

## 同步 `tools/call` 和 SEP-2663 Tasks 差在哪

下面这张表按 0.180.0 源码和上述两份 PR 整理。没有对真实 MCP Server 做过对照实验。

| 维度 | 传统同步 `tools/call` | SEP-2663 MCP Tasks（Codex 0.180.0） |
| --- | --- | --- |
| 并发槽位 | 调用返回前一直占着 call slot | 服务端接受任务并返回 `task_id` 后立刻释放，同会话其他调用可以继续 |
| 重试语义 | 超时或失败后，常见写法是再发一次 `tools/call` | 后续失败只在同一 peer 上重试 `tasks/get`，共享 caller deadline，绝不重放 `tools/call` |
| 进度反馈 | 通常要等整次调用结束才有结果 | `item/mcpToolCall/progress` 按 `threadId` / `turnId` / `itemId` 原地更新；空轮询保留上一条有效消息 |
| 中断清理 | 调用结束或失败即可收尾 | `item/completed` 清该 item；中断的 turn 可能没有 `item/completed`，必须在 `turn/completed` 清掉该 turn 残留进度 |
| 慢客户端保护 | 事件少，队列压力不明显 | 只对可选的 `McpToolCallProgress` 按 `(thread_id, turn_id, item_id)` 有界原地合并；`ServerRequest` 和生命周期事件无损通过 |
| 运行中输入 | 同步调用期间较少插入多轮输入 | `InputRequired` 时用 `tasks/update` 回传，并用 `BTreeMap` 同时协调未完成提示与新一轮轮询 |
| 调用方放弃 | 断开连接或丢掉 future 即可 | `cancel_on_drop` 发 `tasks/cancel`；传输断开或 `shutdown` 时 disarm，返回 `TransportClosed` |

## Harness 接入时先守这几道闸

下面这段 TypeScript 是按 `tool_task.rs` 和 `event_queue.rs` 抽出来的守卫模式，用来说明最小检查清单。它不连接 MCP，也不调用 Codex。

```typescript
type TaskStatus = "working" | "input_required" | "completed" | "failed" | "cancelled";

interface TaskSnapshot {
  taskId: string;
  status: TaskStatus;
  statusMessage?: string;
  pollIntervalMs?: number;
  ttlMs?: number;
}

interface ProgressState {
  status: TaskStatus;
  message: string;
}

const ZERO_POLL_FALLBACK_MS = 100;
const BACKOFF_MIN_MS = 1_000;
const BACKOFF_MAX_MS = 30_000;

/** 协商成功且拿到 task_id 之后，重试集合里只允许 tasks/get。 */
function nextFollowUp(method: string, acceptedTaskId: string | null): string {
  if (acceptedTaskId && method === "tools/call") {
    throw new Error("task accepted: never replay tools/call");
  }
  return method;
}

/** 服务端提示优先；0 兜底 100ms；无提示时 1s 到 30s 翻倍，并在 TTL 边界抢查。 */
function nextDelayMs(
  task: TaskSnapshot,
  previousServerMs: number | undefined,
  fallbackMs: number,
  elapsedMs: number,
  ttlFromFirstResponseMs: number | undefined,
): { delayMs: number; serverMs?: number; fallbackMs: number } {
  const serverMs = task.pollIntervalMs ?? previousServerMs;
  if (serverMs !== undefined) {
    return {
      delayMs: serverMs === 0 ? ZERO_POLL_FALLBACK_MS : serverMs,
      serverMs,
      fallbackMs,
    };
  }
  const nextFallback = Math.min(
    BACKOFF_MAX_MS,
    Math.max(BACKOFF_MIN_MS, fallbackMs * 2),
  );
  if (ttlFromFirstResponseMs !== undefined) {
    const remaining = Math.max(0, ttlFromFirstResponseMs - elapsedMs);
    if (remaining > 0 && remaining <= nextFallback) {
      return { delayMs: remaining / 2, fallbackMs: nextFallback };
    }
  }
  return { delayMs: nextFallback, fallbackMs: nextFallback };
}

/** 空轮询保留上一条有效进度；阶段切换且无消息时才回退。 */
function nextProgress(
  previous: ProgressState | undefined,
  task: TaskSnapshot,
): ProgressState | undefined {
  const fallback =
    task.status === "working"
      ? "Working"
      : task.status === "input_required"
        ? "Waiting for input"
        : undefined;
  if (!fallback) return previous;
  const message = task.statusMessage?.trim() ? task.statusMessage : undefined;
  if (
    previous &&
    previous.status === task.status &&
    (message === undefined || message === previous.message)
  ) {
    return previous;
  }
  return { status: task.status, message: message ?? fallback };
}

/** 慢客户端：同 key 进度原地替换，关键事件另走无损通道。 */
function enqueueProgress(
  queue: Array<{ key: string; message: string }>,
  key: string,
  message: string,
  capacity: number,
): void {
  const existing = queue.find((item) => item.key === key);
  if (existing) {
    existing.message = message;
    return;
  }
  if (queue.length >= capacity) return;
  queue.push({ key, message });
}

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

assert(nextFollowUp("tasks/get", "task-1") === "tasks/get", "follow-up stays on tasks/get");
try {
  nextFollowUp("tools/call", "task-1");
  throw new Error("replay should have been rejected");
} catch (error) {
  assert(String(error).includes("never replay tools/call"), "replay blocked");
}

const hinted = nextDelayMs(
  { taskId: "t", status: "working", pollIntervalMs: 0 },
  undefined,
  0,
  0,
  undefined,
);
assert(hinted.delayMs === 100, "zero poll interval becomes 100ms");

let fallback = 0;
const first = nextDelayMs({ taskId: "t", status: "working" }, undefined, fallback, 0, undefined);
fallback = first.fallbackMs;
assert(first.delayMs === 1000, "first backoff is 1s");

const nearTtl = nextDelayMs(
  { taskId: "t", status: "working", ttlMs: 1500 },
  undefined,
  1000,
  0,
  1500,
);
assert(nearTtl.delayMs === 750, "TTL boundary polls again at remaining/2");

const kept = nextProgress(
  { status: "working", message: "Creating cluster" },
  { taskId: "t", status: "working" },
);
assert(kept?.message === "Creating cluster", "empty poll keeps last message");

const queue: Array<{ key: string; message: string }> = [];
enqueueProgress(queue, "th/tu/item", "Working", 1);
enqueueProgress(queue, "th/tu/item", "Waiting for input", 1);
assert(queue.length === 1 && queue[0].message === "Waiting for input", "progress coalesced");
```

夹具覆盖六件事：接受任务后拒绝重放 `tools/call`；`poll_interval_ms = 0` 落到 100ms；无提示时第一次退避 1s；TTL 剩余时间不够下一次退避时改走 `remaining / 2`；空轮询保住上一条进度；同 key 进度在队列里只占一个位置。TTL 起算点在这段守卫里由调用方传入 `ttlFromFirstResponseMs`，对应源码里从初始任务响应开始计时。

## 客户端和服务器各自要核对的清单

MCP Client / Agent Harness：

- 先看服务端 `extensions` 里有没有 Tasks 扩展。协商成功后，同一次 `tools/call` 仍可能返回同步结果，两条路都要接住。
- 一旦拿到 `task_id`，立刻释放调用槽，并把后续动作绑在接受任务的那个 peer 上。
- `tasks/get` 瞬态失败只重试读取。等待取 `interval.max(backoff)`，整段重试共用 caller deadline，OAuth 刷新单独计算。
- 服务端给了间隔就照做，超过 1 分钟也不要擅自缩短。间隔为 `0` 时用 100ms。从未给间隔时，按 1s 到 30s 翻倍。
- TTL 从第一次任务响应起算。临近到期时再抢查一次 `tasks/get`。到期本身不等于结果已经消失。
- `InputRequired` 期间，未完成提示和已答复 ID 都要留着，避免一轮 `tasks/get` 把状态冲掉。
- 调用方丢掉 pending task 时发 `tasks/cancel`。传输断开或进程 shutdown 时解除这个钩子。
- 空进度不要覆盖上一条有效消息。`item/completed` 清 item 进度；`turn/completed` 再清这一轮残留。
- 慢客户端只合并 `McpToolCallProgress`。`item/started`、`item/completed`、`ServerRequest` 保持原样送达。
- `mcp/www_authenticate` 只留给当场登录，不要写进 rollout 和诊断 trace。

MCP Server：

- 只有客户端在该请求上声明了 Tasks 扩展，才返回 `CreateTaskResult`。返回之前，保证随后的 `tasks/get` 已经能查到这个 `taskId`。
- `pollIntervalMs` 给一个客户端跟得上的正数。写成 `0` 时，Codex 会改成 100ms 继续打。
- 进度没变时可以省略 `statusMessage`。客户端会保留上一条。阶段切换时如果希望用户看到具体动作，就把消息带上。
- `ttlMs` 可以在后续轮询里改，但 Codex 客户端仍从第一次任务响应起算。把 TTL 设得太短，客户端会在边界上加密轮询。
- 需要用户输入时，给出稳定的 input ID。已经答复过的 ID 不要在过期快照里反复要求。
- `tasks/cancel` 按合作式处理：先确认收到，再尽快停下能停的工作。客户端在连接断开后可能根本发不出取消。
- 带副作用的工具按 `taskId` 做幂等。客户端承诺不重放，服务端仍可能收到网络层重复或人工重试。

作者的判断：Tasks 把「一次工具调用」拆成「接受」和「完成」两段。接受之后，正确的重试对象是任务读取。完成之前，正确的并发策略是把槽位还给会话。这两件事写进 Harness 之后，进度、取消和慢客户端才有地方挂。

## 接受任务，只说明服务端已经接下这份工作

团队把创建集群的 MCP 工具从同步调用改成长任务，第一次 `tools/call` 很快返回了 `task_id`。这可以和轮询超时同时成立，也可以和 UI 上还挂着「Working...」同时成立。接受任务，只说明服务端已经接下这份工作。后面还能不能拿到结果、会不会再执行一次副作用、同会话里其他工具能不能继续跑，要看 Harness 有没有守住同一 peer 上的 `tasks/get`、有没有在释放调用槽之后拒绝重放 `tools/call`，以及中断时有没有把进度清干净。

## 扩展阅读

* [openai/codex rust-v0.180.0](https://github.com/openai/codex/releases/tag/rust-v0.180.0)
* [PR #68372 Support MCP tool calls that return tasks](https://github.com/openai/codex/pull/68372)
* [PR #68972 Show live progress for MCP tool calls backed by tasks](https://github.com/openai/codex/pull/68972)
* [tool_task.rs @ rust-v0.180.0](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/rmcp-client/src/tool_task.rs)
* [event_queue.rs @ rust-v0.180.0](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server-remote-client/src/event_queue.rs)
* [app-server README：MCP task progress](https://github.com/openai/codex/blob/rust-v0.180.0/codex-rs/app-server/README.md)
* [SEP-2663: Tasks Extension](https://modelcontextprotocol.io/seps/2663-tasks-extension)
* [MCP Tasks 扩展规范 2026-07-28](https://tasks.extensions.modelcontextprotocol.io/specification/2026-07-28/tasks)
* [别把切到 Opus 5.6 当成只改模型 ID](https://cfireworks.github.io/2026/12/23/2026-12-23-opus-5-6-harness-breaking-changes/)

## 讨论

你的 Harness 在 MCP 工具超时之后，重试的是原来的 `tools/call`，还是已经拿到的 `task_id`？服务端如果把 `pollIntervalMs` 写成 `0`，客户端会不会空转？远端 UI 消费慢的时候，进度事件有没有挡住 `item/completed`？我没有跑过 Codex，也没有对真实 MCP Server 发过请求。夹具按 2026-12-24 上午打开的 `rust-v0.180.0` 源码做本地模拟。
