---
title: "别把校验和日志当免费防线：拆解 MCP SDK 2.4.1 三条线层边界"
date: 2026-12-25 10:00:00
updated: 2026-12-25 10:00:00
categories:
  - AI Agent
tags:
  - MCP
  - Python SDK
  - Agent Harness
  - 安全
  - 工程实践
description: "MCP Python SDK v2.4.1 用不到百行改动堵住三条常见服务端防爆缺口：Streamable HTTP 改用 pydantic_core.from_json() 限深、ElicitResult 多选数组线层限长 1000、RichHandler 日志截断 4096 字符并关闭关键词正则扫描。"
draft: false
---

团队给 MCP Server 前面加了鉴权和限流。入口看起来已经收紧：没带 token 的请求进不来，同一客户端打太快也会被挡住。随后有人丢来一份嵌套很深的 JSON。标准库 `json.loads()` 把它解开了，Pydantic 在递归字段里一口气展开出数万条校验错误，单进程异步服务开始卡。同一天，另一条表单 Elicitation 回了一长串多选字符串，线层 `ElicitResult` 放行之后，业务 `BaseModel.model_validate()` 按元素分配 `ValidationError`。第三条路径更安静：未知工具名被原样打进日志，一百万个字符交给 `RichHandler` 排版，事件循环停了四秒以上。

就算给 MCP Server 加上了鉴权和限流，三条看起来无害的默认路径照样能把单进程异步服务打到卡死或内存飙升。MCP Python SDK `v2.4.1` 用不到 100 行改动补上了三条线层边界：Streamable HTTP 改用 `pydantic_core.from_json()` 限深，`ElicitResult` 多选数组在线层限长 1000，`RichHandler` 把单条日志截断到 4096 字符并关闭关键词正则扫描。输入边界和日志截断必须在最外层兜底。业务校验和默认日志库承担的是正确性与可读性，抗压要靠解析入口和日志出口自己设上限。

我在 2026-12-25（Asia/Shanghai）核对了 [v2.4.1](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1)（`published_at` `2026-12-21T13:12:47Z`，北京时间 2026-12-21 21:12:47，`draft` 为 false，`prerelease` 为 false）、[v2.4.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0)（`published_at` `2026-12-18T23:33:21Z`），以及 [PR #4170](https://github.com/modelcontextprotocol/python-sdk/pull/4170)（`merged_at` `2026-12-19T19:56:41Z`，+29/-4）、[PR #4173](https://github.com/modelcontextprotocol/python-sdk/pull/4173)（`merged_at` `2026-12-21T07:14:44Z`，+41/-4）、[PR #4166](https://github.com/modelcontextprotocol/python-sdk/pull/4166)（`merged_at` `2026-12-19T14:38:12Z`，+23/-7）。同一轮打开了 tag `v2.4.1` 上的 [`_streamable_http_modern.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/_streamable_http_modern.py)、[`logging.py`](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/mcpserver/utilities/logging.py)、[elicitation.md](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/elicitation.md) 和 [logging.md](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/logging.md)。没有对真实 MCP Server 发过请求，也没有在 Apple Silicon 上复测那组日志渲染耗时。下文夹具是按已核对规则做的本地模拟。

[12 月 24 日](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)写过长耗时 MCP 任务一旦被服务端接受，后续只跟 `task_id`。今天看 Python SDK 2.4.1 把三条默认路径上的线层边界补齐之后，自建 Server 和 Harness 还要自己守住什么。

<!-- more -->

## 2.4.0 刚铺开能力，2.4.1 回头收紧线层

[v2.4.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0) 发布于 `2026-12-18T23:33:21Z`。这一版引入了 `mcp.client.oauth`、实验性 Agent Skills（SEP-2640），以及公共扩展点与中间件（SEP-3371）。三天后的 [v2.4.1](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1) 标题是 Bounded JSON decoding, elicitation lists, and Rich logging。发布说明写：`mcp` 2.4.1 tightens request parsing and logging bounds on the `2.x` line。三条改动分别对应 #4170、#4173、#4166。

三份 PR 的 diff 合计 +93/-15。不到一百行，动的却是请求刚进进程、结果刚回到线层、日志刚要排版这三个位置。作者的判断：2.4.0 解决的是「Server 能做什么」。2.4.1 解决的是「默认路径在异常输入下会不会先把自己做死」。鉴权决定谁能进门。限流决定进门的频率。进门之后，解析深度、集合长度和日志长度仍要单独设闸。

## 超深嵌套 JSON 要在 `from_json()` 这一层停住

[PR #4170](https://github.com/modelcontextprotocol/python-sdk/pull/4170) 改的是 `src/mcp/server/_streamable_http_modern.py` 和 `tests/server/test_streamable_http_modern.py`。`2026-07-28` 版 Streamable HTTP 的 `handle_modern_request()` 之前用标准库 `json.loads(body)` 解析请求体。异常时捕获 `(ValueError, RecursionError)`，返回 `id=None` 的 `PARSE_ERROR`。

问题出在两套深度上限对不齐。`json.loads()` 允许的嵌套深度高于 `pydantic_core` 的校验递归上限 255。攻击者或异常客户端只要在递归 `JSONValue` 字段里构造超深嵌套，就能先通过 `json.loads()`，再把成本转嫁给 Pydantic 模型校验。PR 说明点名的字段是 `clientCapabilities.extensions`。单测把 `"[" * 200 + "1" + "]" * 200` 塞进 `params._meta` 下的 `clientCapabilities.extensions`。这 200 层数组再套上请求对象之后，整份 body 会越过 `from_json()` 的解析上限。修复后的断言是 HTTP 400，并且 `id` 仍是 `1`，错误码为 `PARSE_ERROR`。

修复与 legacy `src/mcp/server/streamable_http.py` 对齐：改用 `pydantic_core.from_json(body)`，在 Rust 层直接拒绝超深嵌套、畸形 JSON 和超大整型字面量。异常捕获收成只接 `ValueError`。构造 `JSONRPCError` 时调用 `recover_request_id(body)`，返回 `PARSE_ERROR` 时仍尽量保留原请求的 `id`。客户端靠这个 `id` 把错误和发出去的请求对上。以前解析失败一律 `id=None`，关联会断。

tag `v2.4.1` 上这段入口现在是：

```python
    try:
        decoded = pydantic_core.from_json(body)
    except ValueError:
        # Rejects malformed JSON, oversized integer literals, and nesting past pydantic-core's recursion limit.
        rej = JSONRPCError(
            jsonrpc="2.0", id=recover_request_id(body), error=ErrorData(code=PARSE_ERROR, message="Parse error")
        )
        await _write(rej, scope, receive, send)
        return
```

作者的判断：`json.loads()` 成功，只说明这份字节是合法 JSON。后续模型校验还要自己消化这份结构。递归字段一旦允许任意深度，解析器和校验器必须共用同一条深度上限。上限放在校验阶段，错误对象的数量会跟着嵌套一起涨。

## 多选列表要在 `ElicitResult` 线层先限长

[PR #4173](https://github.com/modelcontextprotocol/python-sdk/pull/4173) 改了 `src/mcp-types/mcp_types/_types.py`、`docs/handlers/elicitation.md` 和 `tests/types/test_methods.py`。MCP 表单 Elicitation 里，`ElicitResult.content` 的 `list[str]` 用来承载多选枚举值。之前协议层没有长度上限。一个超大字符串列表能穿过 `ElicitResult` 线层校验，等到开发者自定义的表单 `BaseModel.model_validate()` 时，再触发无界、逐元素的 Pydantic `ValidationError` 对象分配。

修复把线层类型从 `list[str]` 收紧为 `Annotated[list[str], Field(max_length=1000)]`。`v2.4.1` 上的字段定义是：

```python
    content: dict[str, str | int | float | bool | Annotated[list[str], Field(max_length=1000)] | None] | None = None
```

文档 [elicitation.md](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/elicitation.md) 写明：Elicitation 表单只允许扁平基础类型，也就是 `str`、`int`、`float`、`bool`、`Literal` / `Enum`，以及它们组成的列表。每个多选字段最多 1,000 项，超出直接在线层 `ElicitResult` 校验失败。单测覆盖两条解析路径：`2025-11-25` 上 `elicitation/create` 的 1000 项通过、1001 项失败；`2026-07-28` 上 `tools/call` 的 `inputResponses` 同样是 1000 项通过、1001 项失败。

作者的判断：业务 `BaseModel` 适合表达「这个字段该是什么」。它不适合当第一道容量闸。线层先把列表长度钉在 1000，业务校验面对的才是一份已经有界的输入。把无界列表交给 `model_validate()`，错误处理本身就会变成内存分配器。

## 日志先截断，再交给 `RichHandler` 排版

[PR #4166](https://github.com/modelcontextprotocol/python-sdk/pull/4166) 改了 `src/mcp/server/mcpserver/utilities/logging.py`、`docs/handlers/logging.md` 和 `tests/docs_src/test_logging.py`。`configure_logging()` 早就给 `RichHandler` 传了 `highlighter=NullHighlighter()`，用来避开正则高亮开销。PR 说明指出还剩两个坑。第一，`RichHandler` 对几 MB 级别的日志消息仍要做表格布局和自动换行。一个 1,000,000 字符的未知工具名，在 Apple Silicon 上渲染耗时超过 4 秒，足以卡死单线程异步事件循环。第二，默认的 `KEYWORDS` 扫描仍会对每条日志记录跑词边界正则。

修复有两处。`configure_logging()` 给 `RichHandler` 显式传入 `keywords=[]`。`logging.basicConfig()` 改用 Python 内置格式精度 `format="%(message).4096s"`，把单条日志消息截断在 4,096 字符。终端排版还在。PR 说明写：1,000,000 字符日志的渲染耗时从超过 4 秒降到约 7ms。`v2.4.1` 上的配置函数是：

```python
        handlers.append(RichHandler(console=Console(stderr=True), highlighter=NullHighlighter(), keywords=[]))
    except ImportError:  # pragma: no cover
        pass

    if not handlers:  # pragma: no cover
        handlers.append(logging.StreamHandler())

    logging.basicConfig(level=level, format="%(message).4096s", handlers=handlers)
```

关键实践陷阱写在 [logging.md](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/logging.md)：`logging.basicConfig()` 永远不会覆盖已经存在的 root logger handler。应用如果在实例化 `MCPServer` 之前自己配置了日志，比如 FastAPI、Uvicorn 或自研脚手架，SDK 的 4,096 截断和 `keywords=[]` 根本不会生效。同样的截断与关闭高亮规则，必须搬进自己的日志配置里。文档还写：默认 formatter 会把单条日志消息截断在 4,096 字符；要让 SDK 完全不碰日志，传 `log_level=None`。

作者的判断：关掉 `NullHighlighter` 只挡住了高亮正则。超长消息的排版成本还在。日志库默认假设「消息是给人看的一行字」。Agent 和 MCP 路径上，消息经常是对端塞进来的工具名、参数或错误原文。出口不截断，一条日志就能占住事件循环。

## 请求从入口走到日志，要经过三道闸

```mermaid
flowchart TD
  Client["客户端或异常输入"] --> HTTP["Streamable HTTP 入口<br/>handle_modern_request"]
  HTTP --> Gate1{"闸 1：pydantic_core.from_json<br/>限深、拒畸形 JSON 和超大整型"}
  Gate1 -->|失败| ParseErr["PARSE_ERROR<br/>recover_request_id 尽量保留原 id"]
  Gate1 -->|通过| Dispatch["JSON-RPC 分发与协议处理"]
  Dispatch --> Gate2{"闸 2：ElicitResult 线层校验<br/>多选 list 最多 1000 项"}
  Gate2 -->|超过 1000| WireErr["ElicitResult 校验失败<br/>不再进入业务 BaseModel"]
  Gate2 -->|通过或本请求无多选| Biz["业务 BaseModel.model_validate<br/>只处理已经有界的输入"]
  Biz --> Handler["工具、表单或错误路径写日志"]
  Handler --> Gate3{"闸 3：日志出口<br/>message 截断 4096，keywords=[]"}
  Gate3 --> Rich["RichHandler 排版到 stderr"]
  Gate3 -.->|应用已先配置 root logger| Custom["SDK 默认截断不会生效<br/>要在自有配置里重做同样的闸"]
```

图按 2026-12-25 打开的 `v2.4.1` 源码、三份 PR 和两份文档画。闸 1 画在 modern Streamable HTTP 入口。闸 2 画在 Elicitation 结果回到线层的时候。闸 3 画在默认 `configure_logging()` 生效的前提下。虚线是文档写明的陷阱：root logger 上已经有 handler 时，第三条闸要由应用自己接上。

## 三条路径改动前后差在哪

下面这张表按 2026-12-25 核对的发布说明、PR 和 `v2.4.1` 源码整理。没有对真实 MCP Server 做过对照实验。日志耗时沿用 PR #4166 的说明，本文没有复测。

| 路径 | 改动前 | 改动后 | 残余边界 |
| --- | --- | --- | --- |
| Modern Streamable HTTP 解析 | `json.loads(body)`，捕获 `(ValueError, RecursionError)`，`PARSE_ERROR` 的 `id` 固定为 `None`。嵌套深度可以高于 `pydantic_core` 的 255，随后在递归 `JSONValue` 字段里展开出数万条校验错误 | 改用 `pydantic_core.from_json(body)`，只捕获 `ValueError`。超深嵌套、畸形 JSON、超大整型字面量在模型校验前被拒绝。`PARSE_ERROR` 走 `recover_request_id(body)` | 2.4.1 补的是解析深度和畸形输入。HTTP 原始请求体的字节大小仍要在反代或 ASGI 层单独限制 |
| `ElicitResult.content` 多选 | `list[str]` 没有长度上限。超大字符串列表能穿过线层，再在业务 `BaseModel.model_validate()` 里触发逐元素 `ValidationError` 分配 | 线层改为 `Annotated[list[str], Field(max_length=1000)]`。超过 1,000 项直接在 `ElicitResult` 校验失败。文档写明每个多选字段最多 1,000 项 | 1,000 项以内仍会进入业务模型。表单字段自己的取值范围、枚举集合和字符串内容，还要由业务 schema 继续校验 |
| 默认 `RichHandler` 日志 | 已有 `NullHighlighter()`，但超长消息仍做表格布局和自动换行。默认 `KEYWORDS` 仍对每条记录跑词边界正则。1,000,000 字符未知工具名在 Apple Silicon 上渲染超过 4 秒 | `keywords=[]`，formatter 使用 `%(message).4096s`。同一份 PR 说明写渲染耗时降到约 7ms | `logging.basicConfig()` 不会覆盖已有 root handler。应用若先配置了日志，必须自己截断到 4,096 并关闭关键词高亮。`log_level=None` 时 SDK 不配置日志 |

## 未升级或自管日志时，先在本地把三道闸补上

下面这段 Python 不连接 MCP Server，也不依赖 `mcp` 包。它做四件事：把 200 层数组嵌进请求对象后，对照 `json.loads()` 和 `pydantic_core.from_json()`；按线层规则拒绝长度 1001 的多选列表；把日志消息截到 4096 字符；检查 root logger 是否已经有 handler，确认现有配置不会被 `basicConfig()` 覆盖。

把它存成 `mcp_wire_bounds_guard.py` 后执行 `python3 mcp_wire_bounds_guard.py`。需要 `pydantic`（自带 `pydantic_core`）。这是按 2026-12-25 核对的规则做的本地模拟。

```python
from __future__ import annotations

import json
import logging
from typing import Annotated, Any

import pydantic_core
from pydantic import BaseModel, Field, ValidationError

MAX_SELECT_ITEMS = 1000
MAX_LOG_CHARS = 4096
NESTED = "[" * 200 + "1" + "]" * 200


class WireContent(BaseModel):
    tags: Annotated[list[str], Field(max_length=MAX_SELECT_ITEMS)]


def decode_body(body: bytes) -> Any:
    """对齐 v2.4.1 modern Streamable HTTP：解析失败抛 ValueError。"""
    return pydantic_core.from_json(body)


def recover_request_id(body: bytes) -> Any:
    """解析失败时尽量找回原请求 id。完整实现以 SDK 的 recover_request_id 为准。"""
    try:
        decoded = json.loads(body)
    except (ValueError, RecursionError):
        return None
    if isinstance(decoded, dict):
        return decoded.get("id")
    return None


def truncate_log_message(message: str, limit: int = MAX_LOG_CHARS) -> str:
    if len(message) <= limit:
        return message
    return message[:limit]


def root_logger_already_configured() -> bool:
    return bool(logging.getLogger().handlers)


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    nested_body = (
        '{"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{'
        '"io.modelcontextprotocol/clientCapabilities":{"extensions":{"a/b":{"x":'
        + NESTED
        + "}}}}}}"
    ).encode()

    loaded = json.loads(nested_body)
    assert_true(isinstance(loaded, dict) and loaded["id"] == 1, "json.loads accepts depth 200")

    rejected = False
    try:
        decode_body(nested_body)
    except ValueError:
        rejected = True
    assert_true(rejected, "pydantic_core.from_json rejects depth 200")
    assert_true(recover_request_id(nested_body) == 1, "parse error can still recover id")

    WireContent.model_validate({"tags": ["a"] * 1000})
    overflow = False
    try:
        WireContent.model_validate({"tags": ["a"] * 1001})
    except ValidationError:
        overflow = True
    assert_true(overflow, "1001 multi-select items fail wire validation")

    huge = "unknown-tool-" + ("x" * 1_000_000)
    clipped = truncate_log_message(huge)
    assert_true(len(clipped) == 4096, "log message clipped to 4096")

    print(
        {
            "json_loads_ok": True,
            "from_json_rejected": rejected,
            "recovered_id": recover_request_id(nested_body),
            "list_1001_rejected": overflow,
            "log_chars_after_clip": len(clipped),
            "root_handlers_present": root_logger_already_configured(),
        }
    )
    print("result=pass")


if __name__ == "__main__":
    main()
```

夹具覆盖四件事：把 200 层数组嵌进请求对象后，`json.loads()` 仍能解开，`pydantic_core.from_json()` 会拒绝；解析失败后仍能从原文找回 `id=1`；多选列表 1000 项通过、1001 项失败；一百万字符量级的日志消息被截到 4096。`recover_request_id()` 在这段夹具里是简化版，只用来说明解析失败时仍应尽量保留 `id`。生产路径以 SDK 源码为准。

我在 2026-12-25（Asia/Shanghai）连跑两次，最后一行都是 `result=pass`。没有网络，没有启动 MCP Server。本地 `pydantic_core` 版本是 2.50.5。这份结果只说明夹具按上面的规则跑通了。SDK 在真实请求上的行为，仍以 `v2.4.1` 源码和单测为准。

如果进程里已经有人调用过 `logging.basicConfig()`，或者 FastAPI / Uvicorn 已经挂上了自己的 handler，把同样的上限写进现有配置，例如：

```python
import logging

from rich.console import Console
from rich.highlighter import NullHighlighter
from rich.logging import RichHandler

handler = RichHandler(
    console=Console(stderr=True),
    highlighter=NullHighlighter(),
    keywords=[],
)
handler.setFormatter(logging.Formatter("%(message).4096s"))
root = logging.getLogger()
root.handlers = [handler]
root.setLevel(logging.INFO)
```

这段配置对应 SDK 在 `configure_logging()` 里做的两件事：关掉关键词扫描，并把单条消息截到 4096。HTTP 请求体大小仍要在反代或 ASGI 层限制。枚举取值仍要由业务模型检查。

## 发布前按四层把清单过一遍

`v2.4.1` 补的是 SDK 线层和默认日志的边界。自建 MCP Server 或 Agent Harness 时，不管语言是 Python、TypeScript、Go 还是 Rust，都可以按下面四层做发布前检查。

1. **入口字节上限。** 反代和 ASGI 层先限制原始请求体大小。解析器再快，也扛不住无上限的 body。
2. **解析深度上限。** JSON 解码和后续模型校验共用同一条深度上限。解码器放行、校验器再拒绝，成本会落到错误对象分配上。
3. **集合元素上限。** 多选列表、批量 ID、工具参数数组，都在线层先限长。业务 `model_validate()` 只处理已经有界的输入。
4. **日志长度与同步渲染隔离。** 单条日志先截断，再交给会做表格布局、换行或正则扫描的 handler。应用如果自己接管了 root logger，这道闸要写进自己的配置。同步排版不要跑在事件循环的热路径上。

MCP Server 维护者还可以对一下这几条：

- 依赖升到 `mcp==2.4.1` 之后，确认 modern Streamable HTTP 走的是带 `from_json()` 的入口。
- 表单 Elicitation 的多选字段按文档只使用扁平基础类型，并接受线层 1,000 项上限。
- 实例化 `MCPServer` 之前如果已经配置过日志，亲手补上 4,096 截断和 `keywords=[]`。
- 需要完整原文做审计时，把截断后的终端日志和另行落盘的原始记录分开。默认终端路径优先保证事件循环还能转。

作者的判断：鉴权和限流回答的是「谁可以来、来得多勤」。2.4.1 这三条边界回答的是「已经进来的这一份输入，最坏能把进程拖到什么程度」。两套问题要分开验收。

## 校验通过，只说明这份输入符合模型

团队给 MCP Server 加上鉴权和限流之后，健康检查仍然是绿的。这可以和一份超深 JSON 在校验阶段展开出数万条错误同时成立，也可以和一次超长多选把内存顶上去同时成立，还可以和一条百万字符日志把事件循环卡住四秒以上同时成立。校验通过，只说明这份输入符合当时那一层模型。进程还能不能稳住，要看解析入口有没有先限深，线层集合有没有先限长，日志出口有没有先截断，以及应用自己接管日志之后，有没有把同样的上限接回去。

## 扩展阅读

* [modelcontextprotocol/python-sdk v2.4.1](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.1)
* [modelcontextprotocol/python-sdk v2.4.0](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.4.0)
* [PR #4170 Decode modern Streamable HTTP bodies with pydantic_core.from_json()](https://github.com/modelcontextprotocol/python-sdk/pull/4170)
* [PR #4173 Bound ElicitResult.content multi-select list length at wire validation](https://github.com/modelcontextprotocol/python-sdk/pull/4173)
* [PR #4166 Truncate formatted log messages and disable keyword highlighting in RichHandler](https://github.com/modelcontextprotocol/python-sdk/pull/4166)
* [_streamable_http_modern.py @ v2.4.1](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/_streamable_http_modern.py)
* [logging.py @ v2.4.1](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/src/mcp/server/mcpserver/utilities/logging.py)
* [Elicitation 文档 @ v2.4.1](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/elicitation.md)
* [Logging 文档 @ v2.4.1](https://github.com/modelcontextprotocol/python-sdk/blob/v2.4.1/docs/handlers/logging.md)
* [长耗时 MCP 别重放 tools/call](https://cfireworks.github.io/2026/12/24/2026-12-24-codex-mcp-tasks-sep-2663/)

## 讨论

你的 MCP Server 解析请求体时，用的是 `json.loads()`，还是带深度上限的解码器？Elicitation 多选列表是在线层先限长，还是直接交给业务 `BaseModel`？进程启动时如果 FastAPI 或 Uvicorn 已经配过日志，SDK 的 4,096 截断有没有真正挂到 root logger 上？我没有对真实 MCP Server 发过请求，也没有复测 Apple Silicon 上的日志渲染耗时。夹具按 2026-12-25 打开的 `v2.4.1` 源码和三份 PR 做本地模拟。
