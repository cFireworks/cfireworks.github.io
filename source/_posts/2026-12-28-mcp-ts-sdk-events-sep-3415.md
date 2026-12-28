---
title: "别拿 MCP 通知当事件队列：拆解 SEP-3415 四条投递边界"
date: 2026-12-28 10:00:00
updated: 2026-12-28 10:00:00
categories:
  - AI Agent
tags:
  - MCP
  - TypeScript
  - Agent Harness
  - 事件驱动
  - 工程实践
description: "MCP TypeScript SDK 2.6.0 落地了 SEP-3415 Events 扩展。同一套服务端注册可以同时跑 Poll、Push 与 Webhook 三种投递模式。想在 Agent Harness 里真正用稳，必须守住协议版本与失败降级、游标与租约共享、一千条背压与缺口报告、Webhook 验签与时钟同步这四条硬边界。"
draft: false
---

团队把工单队列接到 Agent Harness 上。第一版很省事：MCP Server 在工单状态变化时发一条自定义 notification，Harness 在会话循环里听着，收到就唤醒模型。演示时工单关了，Agent 也动了。第二天进程重启，中间关掉的两张单没人知道。有人改成每隔几秒 `tools/call` 拉一次列表，调用槽被占满，真正的工具排在后面。另一人把 Push 流接到托管平台，代理把整包响应缓冲起来，客户端一直等不到第一条 `notifications/events/active`。Webhook 接收端还没起来，`subscribe()` 已经发出去，端点验证直接失败。两个 worker 共用同一个 Poll lease，同一条工单事件被拆开，各拿到一半。

别拿 MCP 通知当事件队列。MCP TypeScript SDK 2.6.0 落地了 SEP-3415 Events 扩展：同一份 `registerEvent` 可以同时跑 Poll、Push、Webhook。想在 Agent Harness 里用稳，必须绕开四条硬边界：协议版本与降级、`cursor` / lease 共享、1000 条背压与 `onGap`、Webhook 验签与时钟。

我在 2026-12-28（Asia/Shanghai）核对了 [v2.6.0](https://github.com/modelcontextprotocol/typescript-sdk/releases/tag/v2.6.0)（`published_at` `2026-12-17T19:00:23Z`，北京时间 2026-12-18 03:00:23）、[PR #3209](https://github.com/modelcontextprotocol/typescript-sdk/pull/3209)（`merged_at` `2026-12-15T20:59:44Z`），以及 tag 上的 [服务端 Events 文档](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/docs/servers/events.md)、[客户端 Events 文档](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/docs/clients/events.md)、[examples/events/server.ts](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/examples/events/server.ts)、[examples/events/client.ts](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/examples/events/client.ts)，并对照了 [SEP-3415 Beta 规范](https://github.com/modelcontextprotocol/ext-events/blob/main/specification/beta/events/events.mdx)。没有安装 `@modelcontextprotocol/server` / `@modelcontextprotocol/client`，也没有真正跑过 `examples/events`。下文代码按已核对的文档与示例整理调用形状。

[12 月 24 日](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)写过长耗时 MCP 别重放 `tools/call`。[12 月 27 日](https://cfireworks.github.io/2026/12/27/2026-12-27-codex-ts-sdk-app-server-boundaries/)写过把 App Server 包进 TypeScript SDK 之后的四条硬边界。今天看另一层：MCP 通知能叫醒一轮对话，扛不住可续传、可背压、可验签的事件队列。

<!-- more -->

## 通知能叫醒会话，扛不住事件队列

核心协议里的 notification 适合「这一轮发生了什么」：进度、日志、列表变了。它没有按订阅保存的 cursor，没有三种投递模式，也没有给断线后的 Harness 一个可恢复位置。SEP-3415 把事件做成独立扩展：服务端用 `events/list` 公布事件类型，客户端按 `(name, arguments)` 订阅，拿到 `{eventId, name, timestamp, data, cursor}`。投递可以是 Poll（`events/poll`）、Push（`events/stream`）或 Webhook（`events/subscribe`）。SDK 文档写明，这套 API 仍是 Beta，小版本里可能改。

作者的判断：把 notification 当队列，等于把「会话还活着」和「事件没丢」绑在一起。Harness 一重启、代理一缓冲、两个 worker 一抢同一条流，缺口就出现了。Events 把订阅、游标和投递模式拆开，缺口才会被报告出来。

同一份 `registerEvent` 定义，SDK 会按客户端能力走出三条链路。未强制 `delivery` 时，客户端按 webhook（若已配置）→ push → poll 协商。

```mermaid
flowchart TD
  Def["registerEvent：check 或 emitOnly"] --> List["events/list 公布类型与投递模式"]
  List --> Pick{"客户端协商投递"}
  Pick -->|已配置 webhook| WH["events/subscribe"]
  Pick -->|否则优先 Push| Push["events/stream"]
  Pick -->|Push 不可用或强制 Poll| Poll["events/poll"]
  WH --> Verify["端点验证 challenge"]
  Verify --> Signed["验签后的事件 POST"]
  Signed -->|循环积压满 1000 条| Retry503["接收端 503，服务端重试"]
  Push --> Active{"超时前收到 notifications/events/active?"}
  Active -->|是| Heartbeat["heartbeatMs 心跳，默认 30 秒"]
  Active -->|否且未强制 delivery| Fallback["onerror 后降级 Poll"]
  Heartbeat --> CursorPush["按 cursor 续传"]
  Poll --> Lease["lease 按 principal / 事件名 / arguments"]
  Fallback --> Lease
```

图按 2026-12-28 打开的 v2.6.0 文档与示例画。Webhook 要先过端点验证。Push 首个流若在超时前收不到 `active`，且没有强制 `delivery`，客户端会降级到 Poll。Poll 在不可恢复流上按 lease 分事件。

## 三种模式差在哪

下面这张表按同一轮核对的文档整理。没有对真实 MCP Server 做过对照实验。

| 维度 | Poll | Push | Webhook |
| --- | --- | --- | --- |
| 适用环境 | 代理会整包缓冲、stdio、浏览器侧先求能订上 | 长连接可用、需要尽快把事件送到循环 | 订阅进程可以休眠，接收端单独对外提供 HTTPS |
| 断线续传 / Cursor | 可恢复流把 cursor 带回下一次 `events/poll`；`cursor: null` 的类型每次都从「现在」读 | 流上每条事件带 cursor；断线后按保存的 cursor 重开 `events/stream` | 刷新订阅时带上服务端水位 cursor；`cursor: null` 时没有可保存的恢复点 |
| 背压机制 | 循环积压满 1000 条后停止发 `events/poll`，消费到一半再恢复 | 在下一条推进 cursor 的事件处关流，恢复后按 cursor 重连；HTTP 上客户端未读超过 1 MiB 且持续一个心跳周期，服务端放弃该流 | 循环积压满 1000 条时接收端回 `503`，服务端按重试表再投；相同订阅共享时，只有全部循环都积压满才回 `503` |
| 鉴权与部署要求 | 可不配 `getPrincipal`，但不可恢复流会让所有调用方共享 lease | 需要能流式返回的入口；`createMcpHandler` 在 `responseMode: 'json'` 下仍会把 `events/stream` 做成流 | 必须同时配置 `webhookTtlMs`、`webhookSender`、`getPrincipal`；生产回调 URL 要 HTTPS |
| 典型踩坑 | 没配 principal 时事件被分走；轮询间隔超过 lease TTL 会静默建新 lease | 把 SSE comment keepalive 当成心跳；缓冲代理导致首个流超时 | 接收端晚于 `subscribe()` 启动；时钟落后错过 `refreshBefore`；进程在 `for await` 前崩溃丢掉内存队列 |

## 服务端先把事件类型登记清楚

下面这段按服务端文档和 `examples/events/server.ts` 整理。`check` 负责能按 cursor 回答「从这里之后发生了什么」的上游；`emitOnly` 负责上游主动推过来的事件。`cursor: null` 表示这个类型不能按游标续传。没有在本机跑过。

```typescript
import { createMcpHandler, McpServer } from "@modelcontextprotocol/server";
import { EventsExtension } from "@modelcontextprotocol/server/ext/events";
import * as z from "zod/v4";

// 上游日志：cursor 是日志下标。生产里换成真正的变更源。
const changes: Array<{ changeId: string; queue: string; ticketId: string; status: string }> = [];

const events = new EventsExtension({
  // AuthInfo 没有 subject 字段，要从 token verifier 自己取出 principal。
  getPrincipal: ctx => {
    const sub = ctx.http?.authInfo?.extra?.sub;
    return typeof sub === "string" ? sub : null;
  },
});

events.registerEvent("ticket.updated", {
  description: "队列里的工单状态变了",
  inputSchema: z.object({ queue: z.string() }),
  payloadSchema: z.object({ ticketId: z.string(), status: z.string() }),
  check: (ctx, { queue }, cursor) => {
    // 订阅从现在开始：只返回当前位置，不回放历史。
    if (cursor === null) return { events: [], cursor: String(changes.length) };
    const from = Number(cursor);
    const to = Math.min(changes.length, from + (ctx.maxEvents ?? changes.length));
    const page = changes.slice(from, to).filter(change => change.queue === queue);
    return {
      // eventId 必须稳定。SDK 会丢掉没有 eventId 的事件。
      events: page.map(({ changeId, ticketId, status }) => ({
        eventId: changeId,
        data: { ticketId, status },
      })),
      cursor: String(to),
      hasMore: to < changes.length,
    };
  },
});

// 上游只能推、不能按 cursor 回放时，用 emitOnly。
// 多副本只共享 webhook store、不共享内存 emitBuffer 时，再加 replay: false。
const incidents = events.registerEvent("incident.created", {
  emitOnly: true,
  description: "新事故被打开",
  payloadSchema: z.object({ incidentId: z.string(), title: z.string() }),
});
// 上游回调里：await incidents.emit({ eventId: "INC-7", data: { incidentId: "INC-7", title: "checkout down" } });

const handler = createMcpHandler(
  () => new McpServer({ name: "helpdesk", version: "1.0.0" }, { extensions: [events] }),
);
```

`check` 返回 `cursor: null`，或 emit-only 类型设了 `replay: false`，三种模式都会把 cursor 标成不可恢复。默认 `emitBuffer` 只保留最近 10 分钟、最多 10,000 条；进程重启后，缓冲里还没被 Poll 读走的 emit-only 事件会丢。

## 客户端先协商到 2026-07-28，再保存 cursor

Events 只在协议 `2026-07-28` 上生效。SDK 客户端默认仍走 2025 的 `initialize` 握手，所以必须显式写 `versionNegotiation: { mode: 'auto' }`，或 pin 到 `2026-07-28`。下面这段按客户端文档整理。`subscription.cursor` 在 `for await` 请求下一条时才推进，恢复时可能重放最后一条，消费端要按 `eventId` 幂等。

```typescript
import { Client } from "@modelcontextprotocol/client";
import { EventsClientExtension } from "@modelcontextprotocol/client/ext/events";

const events = new EventsClientExtension();
const client = new Client(
  { name: "ops-console", version: "1.0.0" },
  // 默认 legacy 握手看不到 Events；auto 会先 probe server/discover。
  { versionNegotiation: { mode: "auto" }, extensions: [events] },
);
await client.connect(transport);

const seen = new Set<string>();
const subscription = await events.subscribe({
  name: "ticket.updated",
  arguments: { queue: "billing" },
  cursor: loadCursor("ticket.updated:billing"),
  onGap(cursor) {
    // cursor 为 null：不可恢复流在背压或断流期间丢了事件。
    console.warn("events gap, continue from", cursor);
  },
});

for await (const event of subscription) {
  if (seen.has(event.eventId)) continue; // 恢复时可能重放最后一条
  seen.add(event.eventId);
  await handleTicket(event.data);
  // 循环取下一条之后，cursor 才覆盖刚处理完的事件。
  saveCursor("ticket.updated:billing", subscription.cursor);
}
```

离开 `for await` 会取消订阅。SDK 自己也会丢掉重复的 `eventId`，以及没有 `eventId` 的事件。Harness 仍应按业务键做幂等，因为恢复订阅时文档明确写了：会把上一轮停在上面的那条再送一次。

## 边界一：协议版本门槛与 Push 降级

Events 只在 MCP 协议 `2026-07-28` 上提供。`2025-11-25` 连接看不到 Events 能力，对格式正确的 `events/*` 请求回 `-32601`。`events.supported` 为 `false` 时，`list()` 和 `subscribe()` 会抛 `SdkError`（`CapabilityNotSupported`）。客户端必须显式配置 `versionNegotiation: { mode: 'auto' }`，或 pin 到 `2026-07-28`。默认的 legacy 握手不会替你跨过这道门。

未强制 `delivery` 时，若 Push 首个流在超时前没有收到 `notifications/events/active`——常见于整包缓冲响应的代理或托管平台——客户端会向 `onerror` 报错，并在该类型仍提供 Poll 时自动降级。遇到 `EventsError`、鉴权失败、`-32601` 或连接关闭时，不会降级，`subscribe()` 直接 reject。托管平台如果已知会缓冲，服务端可以给该类型设 `delivery: { push: false }`，让客户端一开始就选 Poll。

Push 流不靠 SSE comment keepalive。服务端在流安静达到授予的 `heartbeatMs`（默认 30 秒，需小于负载均衡器 idle timeout）时发送 `notifications/events/heartbeat`。客户端连续 3 个心跳周期没有收到任何消息才重连。浏览器端不发送 `Mcp-Param` 头，订阅带 `x-mcp-header` 参数的事件会被规范服务端以 `-32020` 拒绝；这类订阅放到服务端进程里做。

作者的判断：Push 失败和「这台服务器根本没有 Events」是两件事。前者可以降级，后者必须先把协议版本谈对。把 `-32601` 当成「再试一次 Poll」，只会把版本问题藏进重试。

## 边界二：`cursor: null` 与 Poll Lease 共享

`check` 返回 `cursor: null`，或 emit-only 事件配置 `replay: false`，表示这条流不能按游标续传。后者适合 Serverless，或多副本只共享 webhook store、不共享内存 `emitBuffer` 的场景。不可恢复流上，SDK 每次都用 `cursor: null` 调用 `check`：第一次只记下起点，之后返回自上次调用以来的事件。

Poll 模式给不可恢复流按 `(principal, eventName, arguments)` 分配 lease。服务端没配置 `getPrincipal` 时，所有调用方共享同一个 lease，**彼此分走事件**。同一用户的多个客户端也会拆同一条 lease。需要每条事件都到达的 Harness，应改用 Push 或 Webhook。

服务端返回的 `nextPollMs` 上限为 `pollSubscriptionTtlMs`（默认 5 分钟）的一半。客户端轮询间隔超过 TTL，会静默建新 lease，不可恢复流上的事件就此丢失。可恢复流的 `subscription.cursor` 在 `for await` 请求下一条事件时才推进，所以中断后按保存的 `cursor` 恢复，可能会**重放最后一条事件**。

作者的判断：Poll 看起来最不容易被代理打断，lease 却是共享状态。没配 principal 的开发服务器，两个 Harness 实例会互相偷事件，日志里还都显示订阅成功。

## 边界三：1000 条背压、1 MiB 上限与 `onGap`

客户端循环积压满 1,000 条事件时触发背压暂停，直到消费掉一半（500 条）才恢复。Poll 停止发送 `events/poll`。Push 在下一条推进 cursor 的事件处关闭流，恢复后再按 cursor 重连。Webhook 接收端返回 `503`，让服务端重试。

相同 `name` + `arguments` 的多个 Webhook 订阅共享一个服务端订阅：只有**全部**循环都积压满 1,000 条时，接收端才返回 `503`。只要有一个循环跟得上，落后的循环就会直接丢弃最旧的排队事件，并通过 `onGap` 通知。服务端 HTTP Push 在客户端有超过 1 MiB 未读数据、且持续整个 heartbeat 周期时，会放弃该流并断开，客户端按 cursor 重连。

不可恢复流（`cursor: null`）在背压暂停或断流期间无法重放，丢失窗口通过 `onGap(null)` 报告。文档还写了一处容易漏的差别：这类类型在 Poll 和 Webhook 上，每次暂停都会 `onGap(null)`；Push 会保持流打开，改为丢掉循环里最旧的排队事件，同样报给 `onGap`。

作者的判断：背压水位按客户端循环积压计算。Webhook 共享订阅时，一个快循环会让慢循环静默丢事件。`onGap` 必须接到 Harness 的补偿路径上，只打一行日志补不回缺口。

## 边界四：Webhook 验签、Principal 与时钟

Webhook 投递要求服务端同时配置 `getPrincipal`、`webhookSender`（Node 侧用 `nodeWebhookSender()`）和 `webhookTtlMs`。只配其中两项会抛 `TypeError`。匿名调用方在 `events/list` 里看不到 webhook 模式，`getPrincipal` 返回 `null` 的订阅会被 `forbidden` 拒绝。`trustedOrigins` 只给开发期 loopback 用；生产回调必须是 HTTPS。`nodeWebhookSender()` 要求 `https`，拒绝私网地址，不跟随重定向，5 秒超时。

客户端为每个服务端订阅生成 `whsec_` 密钥，或由 `secretProvider` 提供。接收端要在 `subscribe()` 之前就绪，才能回答服务端的端点验证 challenge。示例客户端就是先 `serve` 接收端，再 `connect` 和 `subscribe`。

时钟同步是硬前提。客户端依据服务端绝对时间 `refreshBefore` 续约，时钟落后超过 grant 时长的 1/3，会错过续约，订阅失效。接收端也会直接拒绝签名时间戳偏差超过 5 分钟的投递。接收端把事件放入内存队列就返回 `2xx`；若进程在 `for await` 消费前崩溃，内存队列中的事件会丢失。要跨进程保存，应在回 `2xx` 之前把事件落到持久存储，文档里的独立接收端示例就是这样做的。

作者的判断：Webhook 把「订阅还在」和「事件已经进业务」拆开了。`2xx` 只说明接收端收下了这一跳。Harness 若把 `2xx` 当成「Agent 已经处理完」，崩溃窗口里的事件不会再来。

## 落地前按四层把清单过一遍

面向 Agent Harness 开发者与 MCP Server 作者，可以按下面四层做发布前检查。

1. **先确认协议版本。** 客户端写上 `versionNegotiation: { mode: 'auto' }` 或 pin。连上之后看 `events.supported`，不要在 2025 连接上调用 `events/*`。
2. **给每条订阅选对投递模式。** 需要每条事件都到达时，不要用未配置 `getPrincipal` 的 Poll 去订不可恢复流。已知会缓冲的托管平台，准备好 Push 超时后的 Poll 降级，或直接关掉该类型的 Push。
3. **把 cursor、`eventId` 和 `onGap` 写进 Harness。** 可恢复流保存 `subscription.cursor`，消费端按 `eventId` 幂等。`onGap(null)` 触发补偿读取，不要假装缺口不存在。循环处理速度要跟得上，避免长期顶在 1000 条水位上。
4. **Webhook 单独验收。** 接收端先于 `subscribe()` 就绪；生产 URL 用 HTTPS；NTP 把客户端、接收端和服务端时钟拉齐；`2xx` 之前决定事件是否已经持久化。Serverless 上 emit 之后等待 `settled()`，多副本共享 `WebhookSubscriptionStore`。

维护者还可以对一下这几条：

- 用默认 legacy 客户端去订 Events，确认看不到能力，或 `events/*` 得到 `-32601`。
- 在会缓冲整包响应的代理后面订 Push，确认未强制 `delivery` 时会降级到 Poll，而 `-32601` 不会降级。
- 两个未认证客户端同时 Poll 一个 `cursor: null` 的类型，确认事件被拆开。
- 把循环故意堵住超过 1000 条，确认 Poll 停发、Webhook 回 `503`，恢复后能继续。
- 先 `subscribe()` 再启动 Webhook 接收端，确认端点验证失败。
- 把客户端时钟拨慢超过 grant 的 1/3，确认续约会错过。

作者的判断：SDK 已经把三种投递收进同一份 `registerEvent`。Harness 要补的是版本、身份、水位和时钟这四道闸。闸没立住，订阅成功只说明第一次交换成功了。

## 订阅成功，只说明第一次交换成功了

Harness 日志里出现 `deliveryMode: 'push'` 或 `'webhook'` 之后，工单事件仍可能没进模型上下文。这可以和 Push 被代理缓冲、随后悄悄降到 Poll 同时成立，也可以和两个 worker 共享 lease、各拿到一半事件同时成立，还可以和 Webhook 已经回了 `2xx`、进程却在 `for await` 之前退出同时成立。订阅成功，只说明第一次交换成功了。事件有没有按 cursor 续上、lease 有没有按 principal 隔开、背压有没有把缺口报给 `onGap`、Webhook 有没有验签并赶上 `refreshBefore`，要看这四条边界有没有各自设闸。

## 扩展阅读

* [MCP TypeScript SDK v2.6.0](https://github.com/modelcontextprotocol/typescript-sdk/releases/tag/v2.6.0)
* [PR #3209 feat: Events extension (SEP-3415)](https://github.com/modelcontextprotocol/typescript-sdk/pull/3209)
* [服务端 Events 文档](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/docs/servers/events.md)
* [客户端 Events 文档](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/docs/clients/events.md)
* [examples/events/server.ts](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/examples/events/server.ts)
* [examples/events/client.ts](https://github.com/modelcontextprotocol/typescript-sdk/blob/v2.6.0/examples/events/client.ts)
* [SEP-3415 Events 扩展规范（Beta）](https://github.com/modelcontextprotocol/ext-events/blob/main/specification/beta/events/events.mdx)
* [长耗时 MCP 别重放 tools/call](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)
* [把 Agent 包成 SDK？拆解 Codex TS SDK 四条硬边界](https://cfireworks.github.io/2026/12/27/2026-12-27-codex-ts-sdk-app-server-boundaries/)

## 讨论

你的 Harness 现在是把 MCP notification 当事件队列，还是已经按 cursor 订阅？Push 流如果部署在会缓冲响应的代理后面，失败时是降级到 Poll，还是直接把订阅判死？两个 worker 同时 Poll 同一个不可恢复事件类型时，服务端有没有配置 `getPrincipal`？Webhook 接收端回了 `2xx` 之后，事件是已经落盘，还是仍停在内存队列里？我没有真正跑过 SDK 2.6.0 的 Events 示例。上文按 2026-12-28 核对的 `modelcontextprotocol/typescript-sdk` `v2.6.0` 文档、示例与 PR #3209 整理。
