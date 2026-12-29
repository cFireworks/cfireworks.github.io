---
title: "别把 Agent2Agent 当普通 RPC：拆解 OpenAI Agents SDK A2A 四条硬边界"
date: 2026-12-29 10:00:00
updated: 2026-12-29 10:00:00
categories:
  - AI Agent
tags:
  - A2A
  - OpenAI Agents SDK
  - Python
  - Agent Harness
  - 工程实践
description: "OpenAI Agents SDK 在 v0.28.0 与 v0.29.0 补齐了 A2AClient 和 A2AExecutor。把本地 Agent 暴露成 A2A 服务或委派远端 Agent，必须守住同源发现与凭据隔离、拒绝自动重试与 outcome_unknown 对账、本地审批与 RunState 恢复、并发产物发布与协作取消这四条硬边界。"
draft: false
---

采购 Agent 要向库存 Agent 确认一笔预留。第一版封装很省事：把 `A2AClient.send_message()` 包进普通 `@tool`，超时就按原 `message_id` 再发一次。演示时库存回了 `TASK_STATE_COMPLETED`。第二天网关把确认回包丢掉，Harness 自动补发，仓库里多出一笔预留。同一天，有人把拉 Agent Card 的 token 和调 RPC 的 token 塞进同一个 HTTP 客户端。服务端这边，远端消息写着 `Approved`，执行器却仍停在 `TASK_STATE_INPUT_REQUIRED`；另一条任务在派发前就收到取消，半成品状态却已经进了公开队列。

别把 Agent2Agent 当普通 RPC。OpenAI Agents SDK 在 [v0.28.0](https://github.com/openai/openai-agents-python/releases/tag/v0.28.0) 合入可选类型化 `A2AClient`，在 [v0.29.0](https://github.com/openai/openai-agents-python/releases/tag/v0.29.0) 合入 `A2AExecutor`，并把非流式 Runner 的协作取消接到执行器上。把本地 Agent 暴露成 A2A 服务，或把远端 Agent 委派出去，必须守住四条硬边界：同源发现与凭据隔离、拒绝自动重试与 `outcome_unknown` 对账、本地审批与 `RunState` 恢复、并发产物发布与协作取消。

我在 2026-12-29（Asia/Shanghai）核对了 [v0.28.0](https://github.com/openai/openai-agents-python/releases/tag/v0.28.0)（`published_at` `2026-12-18T17:02:54Z`，北京时间 2026-12-19 01:02:54）、[v0.29.0](https://github.com/openai/openai-agents-python/releases/tag/v0.29.0)（`published_at` `2026-12-21T21:11:58Z`，北京时间 2026-12-22 05:11:58）、[v0.30.0](https://github.com/openai/openai-agents-python/releases/tag/v0.30.0)（`published_at` `2026-12-24T08:30:07Z`，北京时间 2026-12-24 16:30:07，当前最新 release）、[PR #6725](https://github.com/openai/openai-agents-python/pull/6725)（`merged_at` `2026-12-15T08:15:13Z`）、[PR #6670](https://github.com/openai/openai-agents-python/pull/6670)（`merged_at` `2026-12-19T00:43:42Z`）、[PR #6778](https://github.com/openai/openai-agents-python/pull/6778)，以及 tag `v0.30.0` 下的 [`client.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/src/agents/extensions/a2a/client.py)、[`executor.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/src/agents/extensions/a2a/executor.py)、[`_publication.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/src/agents/extensions/a2a/_publication.py)、[`examples/a2a/README.md`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/README.md) 与 [`examples/a2a/client/README.md`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/client/README.md)。未在本地安装 `openai-agents[a2a]` 或启动示例服务，文中代码按已核对源码与示例整理调用形状。

[12 月 27 日](https://cfireworks.github.io/2026/12/27/2026-12-27-codex-ts-sdk-app-server-boundaries/)写过把 App Server 包进 TypeScript SDK 之后的四条硬边界。[12 月 28 日](https://cfireworks.github.io/2026/12/28/2026-12-28-mcp-ts-sdk-events-sep-3415/)写过 MCP SEP-3415 Events 的投递边界。前两天看的是 Agent 与 Tool、事件队列怎么交接。今天看 Agent 与 Agent：跨服务委派出去，以及把本地 Agent 暴露成 A2A 服务。

<!-- more -->

## 一次 SendMessage，扛不住跨服务委派

A2A 1.0 的 JSON-RPC 看起来像一次函数调用：发一条用户消息，拿回 `Message` 或 `Task`。普通 RPC 默认假设三件事：端点可信、失败可重试、对端回包等于本地副作用已经对齐。跨 Agent 委派这三件事都不成立。Agent Card 是对端自己写的元数据；写操作一旦发出，回包丢失时远端可能已经改了库存；审批 checkpoint 若跟着公开 Task 走，调用方就能把「已批准」塞进下一条消息。

作者的判断：把 `send_message()` 包成工具，只解决了「模型能调到远端」。Harness 还要把发现、凭据、对账、审批和取消拆成独立闸门。SDK 已经把这些闸门写进客户端和执行器，调用方若按普通 RPC 去包，等于把闸门拆掉。

`A2AClient` 只打一个应用批准过的 A2A 1.0 JSON-RPC 端点。`A2AExecutor` 把固定 Agent 交给官方 `DefaultRequestHandler`，自己调用 `Runner.run()`，不转发模型 token。公开 Task 只承载状态和完整 Artifact。私有 `RunState`、会话历史和审批决定留在应用侧。

```mermaid
flowchart TD
  Harness["Harness 调用 A2AClient"] --> Origin{"rpc_url / card_url 同源且无 userinfo?"}
  Origin -->|否| RejectCfg["构造时 ValueError"]
  Origin -->|是| Discover["按 card 或 card_url 校验 Agent Card"]
  Discover --> RPC["SendMessage / GetTask / CancelTask"]
  RPC --> Unknown{"写操作可能已发出?"}
  Unknown -->|是且失败| Reconcile["outcome_unknown=True，先 get_task / 业务回执"]
  Unknown -->|成功| Inspect["检查 Task 状态，不只看 RPC 成功"]
  Remote["远端 A2A 调用方"] --> Handler["官方 DefaultRequestHandler"]
  Handler --> Executor["A2AExecutor.execute"]
  Executor --> Pause{"工具需要审批?"}
  Pause -->|是| Save["approvals.save 私有 RunState"]
  Save --> InputReq["公开 TASK_STATE_INPUT_REQUIRED"]
  InputReq --> Claim["本地 claim 返回 RunState"]
  Claim --> Resume["Runner.run 续跑"]
  Executor --> Cancel["cancel 协作停止 Runner"]
```

图按 2026-12-29 打开的 v0.30.0 源码与示例画。客户端在每次 RPC 前可刷新同源 Card。执行器在中断时先存私有 checkpoint，再对外进入 `INPUT_REQUIRED`。取消走 Runner 协作停止，公开终态可能早于清理结束。

## 普通 RPC 封装和 A2A 边界差在哪

下面这张表按同一轮核对的源码、PR 和示例整理。没有对真实 A2A 服务做过对照实验。

| 维度 | 普通 RPC 封装 | `A2AClient` / `A2AExecutor` | 给自研 Harness 的落地建议 |
| --- | --- | --- | --- |
| 发现与凭据 | 任意 URL，Card 与 RPC 共用一个带 token 的客户端 | `card` 与 `card_url` 二选一；仅 HTTPS 或 loopback HTTP；`card_url` 必须与 `rpc_url` 同源；`card_http_client` 必须是另一实例 | 发现通道和调用通道分开配凭据。Card 元数据当不可信输入，端点由应用自己钉死 |
| 失败与重试 | 超时或 5xx 自动重放同一请求 | 永不自动重试；失败收敛为 `A2AError(reason, outcome_unknown)`；写操作可能已发出则 `outcome_unknown=True` | 先 `get_task` / `refresh_task` 或查业务回执，再决定是否补发。`message_id` 不能当幂等键 |
| 审批与恢复 | 远端消息写 `Approved` 就续跑；把序列化 checkpoint 当新输入 | 私有 `RunState` 留在服务端；`claim()` 必须返回 `RunState` 实例；远端消息不构成授权 | 审批存储、所有权、generation 由应用实现。临时不可用抛 `A2ARetryableResumeError`，保留决定 |
| 产物与取消 | 并发工具各自往队列塞事件；取消等于杀掉协程 | `Publication` 用单执行锁串行发布；`artifact_id` 任务内唯一；协作取消 + `_canceled_before_dispatch` 兜底派发前取消 | 只发布公开数据。取消后等 Runner 清理结束。已发布 Artifact 和工具副作用收不回来 |

## 先把客户端钉在一个批准过的端点上

下面这段按 [`client.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/src/agents/extensions/a2a/client.py) 和 [`examples/a2a/client/README.md`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/client/README.md) 整理。生产环境用 HTTPS。Card 需要单独凭据时，给发现和 RPC 各配一个客户端。没有在本机跑过。

```python
import httpx2
from a2a.types import Message, Task, TaskState

from agents.extensions.a2a import A2AClient, A2AError

async def lookup_stock() -> None:
    # 发现与 RPC 使用不同客户端，避免 Card 凭据和调用凭据混用。
    async with (
        httpx2.AsyncClient(headers={"Authorization": "Bearer card-token"}, trust_env=False) as cards,
        httpx2.AsyncClient(headers={"Authorization": "Bearer rpc-token"}, trust_env=False) as rpc,
    ):
        client = A2AClient(
            rpc_url="https://inventory.example/rpc",
            card_url="https://inventory.example/.well-known/agent-card.json",
            card_http_client=cards,
            http_client=rpc,
            timeout=30,
        )
        reply = await client.send_message("blue mugs")
        if isinstance(reply, Message):
            print(reply.parts[0].text)
        elif isinstance(reply, Task):
            # RPC 成功仍要看任务状态。FAILED / CANCELED / INPUT_REQUIRED 都可能出现。
            print(TaskState.Name(reply.status.state))
```

`card=` 传入的是构造时校验并复制的快照，`discover()` 不再上网。要刷新快照，需要新建客户端。`card_url` 则会在每次 RPC 前重新拉取并校验。客户端拒绝重定向和压缩响应。内部自建的 HTTP 客户端忽略环境代理，并在每次请求后关闭。

## 边界一：同源发现与凭据隔离

`A2AClient` 要求 `card` 与 `card_url` 恰好提供一个。`_origin()` 只允许 `https`，或主机为 `127.0.0.1` / `::1` 的 `http`。URL 带 userinfo、query 或 fragment 会在构造时失败。若配置 `card_url`，它必须与 `rpc_url` 同源。若同时传入 `card_http_client`，它必须与 `http_client` 是不同实例，否则构造失败。Card 拉取默认匿名；私有发现才需要单独的 `card_http_client`。

`_validate(card)` 拒绝任何 `required` 扩展。`supported_interfaces` 里必须存在一条接口：`url` 等于配置的 `rpc_url`，`protocol_binding == "JSONRPC"`，`protocol_version` 匹配 `1.0` 或 `1.0.x`，且没有 `tenant`。对端 Card 里多写几个技能、换一条别的 URL，客户端都不会跟着改自己的 RPC 目标。

作者的判断：发现是读元数据，RPC 是改远端状态。两条通道共用凭据，等于把「能看目录」和「能下订单」绑成同一把钥匙。同源限制挡住的是 Card 把客户端指到另一个 origin。真正的访问控制仍要放在应用自己的网关后面。

## 边界二：限额、拒绝自动重试与 outcome_unknown 对账

请求体上限 `_REQUEST_LIMIT = 64 * 1024`（64 KiB），响应体上限 `_RESPONSE_LIMIT = 1024 * 1024`（1 MiB），Card 也算响应。单次公开操作（含发现和预备的 `GetTask`）共享同一个 `anyio.fail_after(timeout)`，默认 30 秒，并覆盖注入客户端自己的 HTTP 超时。失败后，自有资源的清理最多再给 1 秒，且不超过该 timeout。

客户端永不自动重试。失败统一收敛为 `A2AError`。`reason` 取值为 `request` / `authorization` / `timeout` / `transport` / `protocol` / `remote`。底层私有传输细节和对端原始 payload 会被丢掉。只要写操作（`send_message` / `continue_task` / `cancel_task`）可能已经发出，`outcome_unknown=True`。`A2AError` 的文档写明：仅靠 message ID 不保证去重。

正确做法像 [`examples/a2a/client/reconcile.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/client/reconcile.py) 和 [`reservation.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/client/reservation.py) 那样，先用 `get_task` / `refresh_task` 或业务回执对账，再决定是否补发。`continue_task` 会先 `GetTask` 确认 `TASK_STATE_INPUT_REQUIRED`，对端仍可能在两次调用之间改状态。把 A2A 调用包成工具时，示例用 `@tool(failure_error_function=None)` 把异常交给应用，避免模型看见失败后再调一次。

```python
from a2a.types import Task, TaskState
from agents.extensions.a2a import A2AClient, A2AError

async def confirm_or_reconcile(client: A2AClient, task: Task) -> Task:
    try:
        result = await client.continue_task(
            "confirm", task_id=task.id, context_id=task.context_id
        )
    except A2AError as error:
        if not error.outcome_unknown:
            raise
        # 写操作可能已到达对端。先读原任务，不要按同一 message_id 补发。
        current = await client.refresh_task(task)
        print("Outcome unknown:", error.reason, TaskState.Name(current.status.state))
        return current
    if isinstance(result, Task):
        return result
    raise RuntimeError("Expected a task after confirmation")
```

作者的判断：`outcome_unknown` 是保守标记。读失败、任务仍停在 `INPUT_REQUIRED`，都不能证明上一次答案丢了。第一次回包若从未到达，调用方可能连 `task_id` 都没有。这时只能走对端文档化的请求查询，或停下来人工对账。[`examples/a2a/recovery.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/recovery.py) 演示的是服务端自己的查找与仓库回执，复用 `message_id` 本身挡不住另一台服务上的重复写入。

## 边界三：本地审批与 RunState 恢复

`A2AExecutor` 面向受保护工具需要审批的场景。`A2AApprovalHandler` 提供 `save(request, state)` 和 `claim(request)`。中断时先把私有 `RunState` checkpoint 留在服务端本地，再对外进入 `TASK_STATE_INPUT_REQUIRED`。公开 Task 里只有「Awaiting application approval」这类状态消息。

续跑时，执行器要求当前任务处于 `TASK_STATE_INPUT_REQUIRED`，且已配置 `approvals`。随后调用本地可信的 `claim(context)`。返回值若不是 `None`，必须通过 `isinstance(run_input, RunState)`；序列化字符串会被拒绝，避免 Runner 把它当成新一轮模型输入。`claim()` 返回 `None` 表示还在等本地决定，任务继续停在 `INPUT_REQUIRED`。远端 A2A 调用方在消息里写「Approved」，示例 [`approval.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/approval.py) 里任务仍会停住，直到应用自己 `decide`。

若收到无效用户消息（非 USER 角色、空 parts 或缺 `message_id`），执行器在拒绝前先把 staged message 替换为 `[Invalid message omitted]`，防止 handler 把非法内容持久化。审批存储临时不可用时，从 `prepare`、publisher factory 或 `claim` 抛出 `A2ARetryableResumeError`，任务保持暂停，决定留给下次请求。对应示例是 [`retryable_resume.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/retryable_resume.py)。提交结果不确定，或 claim 已经消费之后再出错，任务失败，执行器不会自动重试。

```mermaid
sequenceDiagram
  participant Caller as 远端调用方
  participant Exec as A2AExecutor
  participant Store as 本地审批存储
  participant Runner as Runner.run
  Caller->>Exec: SendMessage 预留库存
  Exec->>Runner: 新任务运行
  Runner-->>Exec: interruptions
  Exec->>Store: save(request, RunState)
  Exec-->>Caller: TASK_STATE_INPUT_REQUIRED
  Caller->>Exec: 后续消息 Approved
  Exec->>Store: claim(request)
  Store-->>Exec: None（尚无本地决定）
  Exec-->>Caller: 仍为 INPUT_REQUIRED
  Note over Store: 应用在本地批准
  Caller->>Exec: 再次后续消息
  Exec->>Store: claim(request)
  Store-->>Exec: 恢复后的 RunState
  Exec->>Runner: 用 RunState 续跑
  Exec-->>Caller: TASK_STATE_COMPLETED
```

作者的判断：A2A 的 `INPUT_REQUIRED` 只说明对端在等输入。它不授予本地工具执行权。checkpoint 一旦进公开历史，调用方就能重放或篡改。`save` 失败时不要退回上一份 checkpoint，否则已经跑过的工具可能再跑一遍。

## 边界四：并发产物发布与协作取消

`Publication` 用单执行 `asyncio.Lock` 串行化并发工具调用通过 `with_publisher` 发出的状态消息和 `Artifact`。任务内 `artifact_id` 必须非空且唯一，入队前先整批快照校验。Artifact 至少要有一个 part。执行器按整件发送，`append=False`、`last_chunk=True`。`INPUT_REQUIRED` 会关闭当前 publisher，任务仍可取消。发布成功只表示事件进了队列，不表示已经落库或客户端已收到。后续失败或取消收不回已发布数据，也撤不掉工具副作用。

`A2AExecutor` 基于 [PR #6778](https://github.com/openai/openai-agents-python/pull/6778) 的 Runner 协作取消处理 `cancel()`。PR 说明写明：取消后会等资源清理再向外传播，已停止的运行会跳过新的 sandbox snapshot 和 memory 工作；未保存的变更可能丢失，清理没有强制截止时间。执行器用 `WeakValueDictionary`（`_canceled_before_dispatch`）兜底「派发前就收到取消」的竞态：此时 handler 直接在 store 里结算取消，执行器记下队列，等 `execute` 真正派发时抛出 `CancelledError`，避免把尚未校验的后续消息写进公开状态。同一 `task_id` 若已在 `_active` 中，新的 follow-up 会被拒绝。

作者的判断：调用方看见 `TASK_STATE_CANCELED` 时，工具可能还在回滚，同步 worker 可能还握着连接。共享服务要留到使用者结束。关闭订阅只停止这一路投递。进程重启后，未完成任务和过期审批 checkpoint 要由应用自己对账、作废。

## 服务端把审批和发布接到执行器上

下面这段按 [`executor.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/src/agents/extensions/a2a/executor.py)、[`examples/a2a/README.md`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/README.md) 和 [`publish_from_tool.py`](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/publish_from_tool.py) 整理调用形状。`LocalApprovals` 是示例里的单用户本地存储，生产环境要换成带所有权校验的持久化实现。没有在本机跑过。

```python
from typing import Any

from a2a.server.agent_execution import RequestContext
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.tasks import InMemoryTaskStore

from agents import Agent, RunConfig, RunState
from agents.extensions.a2a import (
    A2AExecutor,
    A2ARetryableResumeError,
    with_publisher,
)
from examples.a2a.progress import Progress

class Approvals:
    async def save(self, request: RequestContext, state: RunState[Any, Any]) -> None:
        # 按 owner / task / context / generation 持久化私有 checkpoint。
        await persist_checkpoint(request, state)

    async def claim(self, request: RequestContext) -> RunState[Any, Any] | None:
        if store_temporarily_unavailable():
            raise A2ARetryableResumeError("Decision store unavailable")
        # 无本地决定时返回 None。有决定时恢复 RunState 并一次性 claim。
        return await claim_authorized_state(request)

agent = Agent(name="Inventory")
executor = A2AExecutor(
    agent,
    approvals=Approvals(),
    run_config=RunConfig(tracing_disabled=True),
    # Progress 来自 examples/a2a/progress.py，factory 必须同步返回就绪 hooks。
    prepare=lambda request: {"hooks": with_publisher(Progress)},
)
handler = DefaultRequestHandler(
    agent_executor=executor,
    task_store=InMemoryTaskStore(),
    agent_card=card,  # 应用自己构造并钉死的 AgentCard
)
```

`prepare` 只返回 `context` / `session` / `hooks`。执行器不会替应用打开或关闭这些资源。`with_publisher` 的 factory 必须同步返回就绪对象，异步准备放到 `prepare` 里。默认输出只接受 `text/plain` 与 `application/json`。模型 checkpoint（`checkpoint_reason` 非空）会让任务失败，这个执行器只恢复审批中断。

## 落地前按四层把清单过一遍

面向 Agent Harness 开发者与 A2A 服务作者，可以按下面四层做发布前检查。

1. **先钉死发现与凭据。** 生产 URL 用 HTTPS。`card` 与 `card_url` 只留一个。需要鉴权时，Card 与 RPC 使用不同 HTTP 客户端，且都关掉自动重试和会重放请求的认证流。把返回的 Card 当不可信元数据，RPC 目标仍用应用配置的 `rpc_url`。
2. **把对账写进失败路径。** 捕获 `A2AError` 后先看 `outcome_unknown`。为真时用已保存的 `task_id` / `context_id` 调用 `get_task` 或 `refresh_task`，或查业务回执。读不到确定终态就停在待对账，不要按 `message_id` 补发。工具封装把 A2A 异常交给应用，避免模型自动再调一次。
3. **审批只认本地存储。** 实现 `save` / `claim`，checkpoint 不进公开 Task。`claim` 只返回 `RunState` 或 `None`。远端消息文本不当授权，也不当模型新输入。存储短暂不可用时抛 `A2ARetryableResumeError`。同一 task 的 follow-up 在应用侧串行化。
4. **发布与取消单独验收。** 工具和 hook 只通过 `with_publisher` 发公开进度和完整 Artifact，`artifact_id` 在任务内唯一。取消请求打到拥有该 run 的同一 worker 和 event loop。看到 `CANCELED` 后继续等待 Runner 清理。重启后对账未完成任务，并作废过期审批。

维护者还可以对一下这几条：

- 构造 `card_url` 与 `rpc_url` 不同源的客户端，确认构造失败。
- 把 `card_http_client` 和 `http_client` 设成同一实例，确认构造失败。
- 在 `SendMessage` 已处理、回包被丢掉的情况下触发失败，确认 `outcome_unknown=True`，且客户端没有自动再发一次。
- 任务停在 `INPUT_REQUIRED` 后只发送文本 `Approved`，确认没有本地决定时任务仍暂停。
- 让 `claim()` 返回序列化字符串，确认任务失败，Runner 没有把它当新输入。
- 审批存储先不可用再恢复，确认第一次 follow-up 保持 `INPUT_REQUIRED`，恢复后能续跑。
- 两个并发工具发布不同 `artifact_id`，确认事件按锁串行出现；重复 ID 被拒绝。
- 在 `execute` 派发前发出取消，确认不会把未校验的后续消息写进公开任务。

作者的判断：SDK 已经把客户端和执行器收成可选 extra。Harness 要补的是端点、对账、本地审批和取消归属这四道闸。闸没立住，RPC 返回 200 只说明这一跳交换完成了。

## RPC 成功，只说明这一跳交换完成了

Harness 日志里出现 `TASK_STATE_COMPLETED` 或一条 Agent `Message` 之后，库存仍可能被确认了两次。这可以和确认回包丢失、客户端按普通 RPC 自动补发同时成立，也可以和 Card 凭据被拿去调 RPC 同时成立，还可以和远端消息写了 `Approved`、本地存储其实还没有决定同时成立。RPC 成功，只说明这一跳交换完成了。发现有没有钉在同源端点、写失败有没有先对账、审批有没有留在本地 `RunState`、取消有没有等到协作清理结束，要看这四条边界有没有各自设闸。

## 扩展阅读

* [OpenAI Agents SDK v0.28.0](https://github.com/openai/openai-agents-python/releases/tag/v0.28.0)
* [OpenAI Agents SDK v0.29.0](https://github.com/openai/openai-agents-python/releases/tag/v0.29.0)
* [OpenAI Agents SDK v0.30.0](https://github.com/openai/openai-agents-python/releases/tag/v0.30.0)
* [PR #6725 feat: add an optional typed A2A client for Python agents](https://github.com/openai/openai-agents-python/pull/6725)
* [PR #6670 feat: add an optional A2A Agent executor](https://github.com/openai/openai-agents-python/pull/6670)
* [PR #6778 feat: add cooperative cancellation for non-streaming Runner tasks](https://github.com/openai/openai-agents-python/pull/6778)
* [A2A 服务端示例说明](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/README.md)
* [A2A 客户端示例说明](https://github.com/openai/openai-agents-python/blob/v0.30.0/examples/a2a/client/README.md)
* [把 Agent 包成 SDK？拆解 Codex TS SDK 四条硬边界](https://cfireworks.github.io/2026/12/27/2026-12-27-codex-ts-sdk-app-server-boundaries/)
* [别拿 MCP 通知当事件队列：拆解 SEP-3415 四条投递边界](https://cfireworks.github.io/2026/12/28/2026-12-28-mcp-ts-sdk-events-sep-3415/)

## 讨论

你的 Harness 现在是把远端 Agent 包成普通工具，超时就重放，还是已经按 `outcome_unknown` 先对账？拉 Agent Card 和调 RPC 用的是同一套凭据吗？远端消息里的「已批准」，会不会被当成工具执行授权？任务已经显示 `CANCELED` 时，你的 worker 会立刻释放连接，还是等 Runner 清理结束？我没有安装 `openai-agents[a2a]`，也没有启动示例服务。上文按 2026-12-29 核对的 `openai/openai-agents-python` v0.28.0 / v0.29.0 / v0.30.0、三个 PR，以及 v0.30.0 tag 下的源码与示例整理。
