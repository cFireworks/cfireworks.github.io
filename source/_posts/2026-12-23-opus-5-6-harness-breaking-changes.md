---
title: "别把切到 Opus 5.6 当成只改模型 ID：带回 thinking block 时，改历史、变 MCP 工具表或漏传空块都会直接 400"
date: 2026-12-23 10:00:00
updated: 2026-12-23 10:00:00
categories:
  - AI Agent
tags:
  - Claude Opus 5.6
  - Agent Harness
  - MCP
  - Thinking Block
  - 结构化输出
description: "切到 Opus 5.6 不只是改模型 ID。回传 thinking block 时改历史、漏传空块或 MCP 工具表变化，默认 400。结构化输出还可能以 schema_enforcement_failed 结束。"
draft: false
---

团队把 Agent Harness 的模型从 `claude-opus-5-5` 改成 `claude-opus-5-6`。第一轮还能跑。第二轮把上一轮的 thinking block 原样带回，请求却直接 400，错误里写着 bound to a different conversation。日志里用户消息没动。动过的是 system 里的日期，或者 MCP 服务器中途换了工具表，或者历史里少了一块 `thinking` 为空的 thinking block。另一条流水线甚至没改模型 ID：Claude Code 升到 2.1.354 之后，账号里保存的 5.5 选项被迁到了 5.6。

把 Agent Harness 从 Claude Opus 5.5 切到 2026-12-21 发布的 Opus 5.6，以及 Claude Code 2.1.354–2.1.356 的默认升级，远不止改一个模型 ID。回传 thinking block 时，API 会校验它之前的 system、tools 和历史消息有没有被改过。在 Opus 5.6 上，校验失败默认直接返回 400。漏传空 thinking block，或 MCP 工具列表在会话中途变化，都会触发。结构化输出还可能以 HTTP 200 结束，但 `stop_reason` 是 `schema_enforcement_failed`。非标准 schema 关键字、含冒号的 MCP server 名称会直接 400。组织若不具备 Opus 5.6 的 Zero Data Retention 资格，还要先满足 30 天数据留存。流式摘要改到推理结束后才返回，等待期间大约每秒一个空的 `thinking_delta`。这些契约要先写进 Harness 守卫层，再切流。

我在 2026-12-23 08:32–08:33（Asia/Shanghai）核对了 [What's new in Claude Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6)、[Claude Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/overview)、[Claude Opus 5.6 migration guide](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide)、[Prefix checks on thinking blocks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)、[Preserved thinking](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)、[MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector)、[API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)、[Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming)、[Thinking blocks](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/blocks)，以及 [Claude Sonnet 5.6](https://platform.claude.com/docs/en/models/sonnet-5-6/overview)。同一轮打开了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.356`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)、[v2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)（`published_at` `2026-12-21T19:35:06Z`，北京时间 2026-12-22 03:35:06，`draft` 为 false，`prerelease` 为 false）、[v2.1.355](https://github.com/anthropics/claude-code/releases/tag/v2.1.355)（`published_at` `2026-12-22T05:55:45Z`）和 [v2.1.356](https://github.com/anthropics/claude-code/releases/tag/v2.1.356)（`published_at` `2026-12-22T18:45:18Z`）。截至这一轮，GitHub latest release 仍是 v2.1.356。没有调用 Claude API，没有跑过 Claude Code。夹具是按文档做的本地模拟。

[12 月 22 日](https://cfireworks.github.io/2026/12/22/2026-12-22-sandbox-filesystem-ask/)写过 2.1.354 新加的沙箱文件系统 ask，当时把默认模型换成 Opus 5.6 和 Sonnet 5.6 记了一笔，没有展开。今天只看切到 Opus 5.6 之后，Harness 必须守住的请求契约。

<!-- more -->

## 发布之后，默认模型已经换了

[Anthropic 公告](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6)日期是 Dec 21, 2026。Opus 5.6 的模型页写：Released December 21, 2026；Claude API ID 为 `claude-opus-5-6`；上下文 1M tokens；最大输出 128K tokens；输入 $4 / MTok，输出 $20 / MTok。Sonnet 5.6 同一天发布，ID 为 `claude-sonnet-5-6`，价格 $2 / $10 per MTok。两边的 Default effort 都是 `medium`。

Claude Code **2.1.354** Added 的两句是：

> Added Claude Opus 5.6 (`claude-opus-5-6`), now the default Opus model on most plans and providers — 1M context, $4/$20 per Mtok
>
> Added Claude Sonnet 5.6 (`claude-sonnet-5-6`), now the default Sonnet model on most plans and providers — 1M context, $2/$10 per Mtok

同一版还有两句和切流直接相关：

> Changed Opus 5.5 and Sonnet 5.5 picks saved to your account to move to 5.6 (on Enterprise, once an admin allows it); model IDs in settings stay. To go back, use `/model claude-opus-5-5`
>
> Changed effort to start at medium on Opus 5.6 and Sonnet 5.6: a level or auto-compact window you saved for Opus 5.5 or Sonnet 5.5 doesn't carry over. Set it again with `/effort` or `/autocompact`

账号里保存的 5.5 选项会迁到 5.6。settings 里写死的 model ID 不变。此前为 5.5 保存的 effort 等级或 auto-compact 窗口不会继承。Enterprise 上，Opus 5.6 和 Sonnet 5.6 一开始是关的，要管理员打开；在那之前默认仍停在 Opus 5.5。2.1.355、2.1.356 的 changelog 都只写 Bug fixes and reliability improvements。

作者的判断，不是页上的句子：没改配置，不等于还在 5.5。账号选项被迁走之后，Harness 面对的已经是 5.6 的请求契约。settings 里写死的 ID 仍指向旧模型，这两件事可以同时成立。

## 回传 thinking block 时，前缀校验默认变成硬 400

[What's new](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6) 这一节的原文是：

> When you send a thinking block back, the API checks that the system prompt, tools, and messages before it haven’t changed. On Claude Opus 5.6, a Messages API request that fails this check returns a “bound to a different conversation” 400 error by default. Leaving an empty thinking block out of the history can fail the check, and so can a change in an MCP server’s tool list.
>
> The same request might succeed on Claude Opus 5.5, so check whether your code edits earlier turns before you switch. If another fix on this page changes your system prompt or tools, apply it in new conversations.

[Prefix checks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks) 把 Opus 5.6 标成 400 error，把 Opus 5.5 标成 Possible 400 error。同一页写：校验失败也可能不报错，取决于模型。Message Batches 是例外：没设 `prefix_mismatch_behavior` 的 batch item 不报这个错，API 可以丢掉失败的 block。

文档点名的两个常见坑，正好是 Harness 里最容易被当成“整理历史”的动作：

- 从历史里丢掉一个空的 thinking block。Thinking blocks 页写：`thinking` 可以是空字符串，只要有 signature，这块仍然有效，要按原样送回。
- MCP server 的工具列表在会话中途变化。MCP connector 页写：没 pin 的工具表如果变了，下一请求可能让 thinking block 的前缀校验失败，并得到 400。

同一页还写了三条 append-only 习惯：把每一轮 assistant 内容按 API 返回的样子送回，包括文本为空的 thinking block；每个会话只构造一次 `system` 和 `tools`，之后每次都送这份副本；所有更新放到末尾的新消息里。前缀校验比较的是解析后的 JSON，不是文本。JSON 字段顺序、`cache_control`、以及 `model`、`effort`、`max_tokens` 这些参数，文档写明不算内容变化。API 在 thinking block 的 `signature` 里记录前缀指纹。文档没有写这个指纹是不是 SHA-256。下文脚本里的 SHA-256，只是 Harness 自己用来发现本地请求有没有漂移。

如果为了修别的迁移问题要改 system 或 tools，What's new 要求在新会话里生效。迁移指南给了一个止损开关：带上 `anthropic-beta: thinking-binding-controls-2026-08-01`，并把 `thinking.block_binding.prefix_mismatch_behavior` 设成 `drop_block`。文档把它写成 stopgap，因为丢掉 thinking 可能增加输出 token。作者的判断：这是已经 400 之后的恢复手段，不能代替 append-only。

跨模型和跨账号是另一层边界。What's new 写：Opus 5.6 的 thinking block 不会带到其他模型，发给其他模型时 API 会丢弃；建议仍送完整历史，切回 Opus 5.6 时它还能读自己的 block。Opus 5.6 的 block 只在生成它的账号，或关联账号内有效。Claude API 上，这个账号指 organization。跨账号会被丢弃，请求本身不因此失败。Opus 5.5 的 thinking block 不绑账号。Opus 5.6 能读取 Sonnet 5.6、Fable 5.2、Mythos 5.2 以及 Opus 5.5 的 thinking block。Preserved thinking 的对照表里，Opus 5.5 读不了 Opus 5.6 的 block。

## 流式摘要改到推理结束后，空 delta 才是心跳

What's new 写：

> With `display: "summarized"`, Claude Opus 5.5 streams each summary during the reasoning. Claude Opus 5.6 returns each summary after the reasoning ends, and the rest of the response still streams. If you stream, update your client to show progress and avoid timeouts during the wait. While the model thinks, the API sends an empty `thinking_delta` event about once a second. If your client has an idle timeout, reset it on any event.

Streaming 页补了一句：Opus 5.6 和 Sonnet 5.6 上，摘要在推理结束后才到，暂停期间出现的 `thinking_delta` 是空的。Thinking blocks 页写：如果客户端或代理在等文本时超时，要对每一个事件重置计时器，或把超时调高。LiteLLM 的 OpenAI 格式路由会丢掉这些空事件，长思考仍可能超时。迁移指南还写：结构化输出场景下，事件之间最长可能间隔 30 秒，过短的 idle timeout 要调高。

作者的判断：只按“非空文本增量”续期的客户端，会在模型还在想的时候把连接判死。空的 `thinking_delta` 没有可展示的字，但它是文档写明的保活事件。

## 结构化输出、schema 和 MCP 名称

结构化输出和 strict tool use 在 Opus 5.6 上可能生成不符合 schema 的结果。What's new 写：这时 `stop_reason` 为 `schema_enforcement_failed`；Amazon Bedrock 则直接报错。迁移指南写得更具体：这个 stop reason 带着 200 状态；丢掉无效输出，有限次重试；先看 stop reason，JSON 只在 `end_turn` 时用，strict tool 只在 `tool_use` 时跑。

非标准 JSON Schema 关键字，What's new 写的是 most：大多数不属于 JSON Schema 的关键字会 400。例子是 `nullable`。Opus 5.5 可能放过它。迁移指南建议改成同时列出原 schema 和 `{"type": "null"}` 的 `anyOf`。改 tool schema 算编辑历史，能放到新会话就放到新会话。复杂度上限反而更高：单次请求最多 256 个 strict tools，Opus 5.5 是 20 个。

MCP connector 上，含冒号的名称，官方例子是 `localhost:8080`，在 Opus 5.5 可通过，在 Opus 5.6 直接 400。MCP connector 页写：空名称、过长名称、含不支持字符的名称都会被拒，错误码 `mcp_server_name_invalid`，具体上限写在错误信息里。仅含 ASCII 字母、数字、连字符和下划线的短名称无需改动。其他名称要实测。文档没有公布完整正则。下文脚本用 `/^[A-Za-z0-9_-]+$/` 做本地预检，只覆盖文档写明“无需改动”的那一类短名称，不代替 API 校验。

同一轮响应里混用 server tool 和 client tool，What's new 写 Opus 5.6 比 5.5 更频繁。迁移指南要求检查工具循环：回复这类响应时只送 `tool_result` block，否则请求返回 400。

## 30 天留存，以及其他会在切流当天撞上的门禁

What's new 写：除非组织具备 Opus 5.6 的 ZDR 资格，否则强制 30 天数据留存。不满足时，Claude API 返回 400；Claude Models on Google Cloud（Google managed）返回 403，直到打开 data sharing。Opus 5.5 没有这项要求。数据留存页把 Opus 5.6 列为 Covered Model，并给出 Claude API 上的 400 原文：组织或工作区必须打开 data retention。已经使用标准留存的 Claude API 组织，文档写满足这 30 天要求。

同一页还列出几项切流时容易漏掉的差异：

- fast mode 不可用时，传 `speed: "fast"` 会报错。
- batch 的 `output-300k-2026-03-24` beta header 在 Opus 5.6 上无效。迁移指南写：`max_tokens` 超过 128,000 会报错。
- Amazon Bedrock 上，`computer_20251124` 返回 400，要迁到 `computer_toolset_20260801`。
- API 会自动在 system prompt 注入一段模型写入速度提示。不计费，但占 context window 和 task budget，没有请求参数能关掉。没送 system prompt 也会注入。

作者的判断：这些项不一定在第一轮对话里爆炸，但会在切默认模型的当天，分别以 400、403、错误 stop reason 或超时的形式出现。守卫层要按失败形态分支，不能只捕获“模型 ID 无效”。

## 一轮请求要拦在哪里

```mermaid
flowchart TD
  Build["构造 Messages 请求"] --> Retention{"组织满足 30 天留存或具备 ZDR 资格？"}
  Retention -->|否| RetentionErr["Claude API 400；Google managed 403"]
  Retention -->|是| Name{"MCP connector 名称是否只需 ASCII 字母、数字、连字符、下划线？"}
  Name -->|否| NameErr["可能 400 mcp_server_name_invalid。其他名称要实测"]
  Name -->|是| Schema{"structured output 或 strict tool 的 schema 是否含 nullable 等非标准关键字？"}
  Schema -->|是| SchemaErr["多数非标准关键字直接 400"]
  Schema -->|否| Prefix{"回传 thinking block 时，system、tools、历史前缀是否与生成时一致，且空块仍在原位？"}
  Prefix -->|否| PrefixErr["默认 400 bound to a different conversation。MCP 工具表中途变化也会失败"]
  Prefix -->|是| Stream["SSE 接收"]
  Stream --> Heartbeat{"收到任意事件，包括空 thinking_delta？"}
  Heartbeat -->|是| Reset["重置 idle timer"]
  Heartbeat -->|否且超时| Timeout["误判断连风险"]
  Reset --> Stop{"stop_reason"}
  Stop -->|schema_enforcement_failed| Discard["丢弃输出。Messages API 上这是 200。Bedrock 直接报错"]
  Stop -->|tool_use| Split["拆开 server tool 与 client tool，再分别执行"]
  Stop -->|end_turn| Parse["再 JSON.parse 或结束本轮"]
```

图按 2026-12-23 上午打开的文档条目画。不是某次真实请求的轨迹。本地 SHA-256 指纹没有画进 API 校验，因为文档只写 signature 里记录了 fingerprint，没有写算法。

## Opus 5.5 和 Opus 5.6 的 Harness 契约

下面这张表按同一轮打开的 What's new、迁移指南、Prefix checks、MCP connector 和数据留存页整理。没有对这两个模型发过真实请求。

| 契约 | Opus 5.5 | Opus 5.6 | Harness 要改什么 |
| --- | --- | --- | --- |
| 回传 thinking block 时前缀被改 | Possible 400 error。同一请求也可能静默通过 | Messages API 默认 400，错误含 bound to a different conversation | 会话改成 append-only。改 system 或 tools 放到新会话 |
| 漏传空 thinking block | 可能静默通过 | 可以导致前缀校验失败，默认 400 | 按原样送回空块，保留 signature |
| MCP 工具表会话中途变化 | 可能静默通过 | 可以导致前缀校验失败，默认 400 | pin 工具表，或把变化放到新会话 |
| thinking block 跨模型 | 可带到若干其他模型 | 发给其他模型时被丢弃，不报错 | 仍送完整历史，不要按模型拆历史 |
| thinking block 跨账号 | 不绑账号 | 其他账号丢弃，不报错 | 会话留在生成它的账号或关联账号 |
| `display: "summarized"` 的摘要 | 推理过程中流式返回 | 该段摘要等推理结束后返回。等待期间大约每秒一个空 `thinking_delta` | 任意 SSE 事件都重置 idle timer |
| structured output / strict tool 不合 schema | 文档未把 `schema_enforcement_failed` 写成 5.5 的默认结束方式 | Messages API 可以 200，且 `stop_reason` 为 `schema_enforcement_failed`。Bedrock 报错 | `JSON.parse` 或执行 strict tool 前先看 stop reason |
| 非标准 schema 关键字，例如 `nullable` | 可能被放过 | 大多数直接 400 | 切流前扫 schema。改 schema 放到新会话 |
| MCP connector 名称含冒号，例如 `localhost:8080` | 可通过 | 400，`mcp_server_name_invalid` | 改成文档写明无需改动的短名称，或先实测 |
| 同一轮混用 server tool 与 client tool | 较少 | 更频繁。回复时若不只送 `tool_result`，请求 400 | 工具循环按 block 类型拆分 |
| 30 天数据留存 | 无此要求 | 无 ZDR 资格且未留存时，Claude API 400，Google managed 403 | 切流前核对组织或工作区留存设置 |
| `speed: "fast"` 且 fast mode 不可用 | 文档未把 5.5 写成这项报错 | 报错 | 先查当前平台是否提供 fast mode |
| batch `output-300k-2026-03-24` | 可把输出上限抬高 | header 无效。超过标准上限报错 | batch 输出留在标准上限内 |
| Bedrock `computer_20251124` | 接受 | 400 | 迁到 `computer_toolset_20260801` |
| system prompt 写入速度提示 | 文档未写 5.5 会注入 | 自动注入。不计费，占窗口和 task budget，无法关闭 | 预算和窗口计算把这段算进去 |

## 切流前先跑一遍本地守卫

下面这段 Node.js ESM 不访问网络。它做五件事：给每个 thinking block 之前的 `system`、`tools` 和历史消息算一份本地 SHA-256 指纹，并检查空 thinking block 有没有被拿掉；用 `/^[A-Za-z0-9_-]+$/` 预检 MCP server 名称；扫 schema 里的 `nullable`；在 `stop_reason === "schema_enforcement_failed"` 时拒绝解析 JSON、拒绝执行 strict tool；SSE 解析器在收到空 `thinking_delta` 时重置 idle timer。

把它存成 `opus-5-6-harness-guard.mjs` 后执行 `node opus-5-6-harness-guard.mjs`。这是按文档规则做的本地模拟，不是 API 实测。

```javascript
import { createHash } from "node:crypto";

const MCP_NAME = /^[A-Za-z0-9_-]+$/;
const NONSTANDARD_SCHEMA_KEYS = new Set(["nullable"]);

function canonicalize(value) {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map(canonicalize).join(",")}]`;
  }
  const keys = Object.keys(value).sort();
  return `{${keys
    .map((key) => `${JSON.stringify(key)}:${canonicalize(value[key])}`)
    .join(",")}}`;
}

function sha256(value) {
  return createHash("sha256").update(canonicalize(value)).digest("hex");
}

function isThinkingBlock(block) {
  return Boolean(
    block && (block.type === "thinking" || block.type === "redacted_thinking"),
  );
}

function prefixBefore(request, messageIndex, blockIndex) {
  const messages = request.messages.slice(0, messageIndex).map((message) => ({
    role: message.role,
    content: message.content,
  }));
  const current = request.messages[messageIndex];
  if (Array.isArray(current.content) && blockIndex > 0) {
    messages.push({
      role: current.role,
      content: current.content.slice(0, blockIndex),
    });
  }
  return {
    system: request.system ?? null,
    tools: request.tools ?? [],
    messages,
  };
}

function collectThinkingAnchors(request) {
  const anchors = [];
  for (let messageIndex = 0; messageIndex < request.messages.length; messageIndex += 1) {
    const content = request.messages[messageIndex].content;
    if (!Array.isArray(content)) continue;
    for (let blockIndex = 0; blockIndex < content.length; blockIndex += 1) {
      const block = content[blockIndex];
      if (!isThinkingBlock(block)) continue;
      anchors.push({
        messageIndex,
        blockIndex,
        type: block.type,
        empty: block.type === "thinking" && block.thinking === "",
        signature: block.signature ?? null,
        fingerprint: sha256(prefixBefore(request, messageIndex, blockIndex)),
      });
    }
  }
  return anchors;
}

function thinkingSequence(messages) {
  const sequence = [];
  for (const message of messages) {
    if (!Array.isArray(message.content)) continue;
    for (const block of message.content) {
      if (isThinkingBlock(block)) {
        sequence.push({
          type: block.type,
          empty: block.type === "thinking" && block.thinking === "",
          signature: block.signature ?? null,
        });
      }
    }
  }
  return sequence;
}

function checkHistory(savedRequest, nextRequest) {
  const findings = [];
  const saved = collectThinkingAnchors(savedRequest);
  const next = collectThinkingAnchors(nextRequest);

  const savedSeq = thinkingSequence(savedRequest.messages);
  const nextSeq = thinkingSequence(nextRequest.messages);
  if (savedSeq.length !== nextSeq.length) {
    findings.push({
      code: "thinking_block_count_changed",
      saved: savedSeq.length,
      next: nextSeq.length,
    });
  }
  const limit = Math.min(savedSeq.length, nextSeq.length);
  for (let i = 0; i < limit; i += 1) {
    if (savedSeq[i].signature !== nextSeq[i].signature) {
      findings.push({ code: "thinking_block_moved_or_replaced", index: i });
    }
    if (savedSeq[i].empty && !nextSeq[i].empty) {
      findings.push({ code: "empty_thinking_block_dropped_or_rewritten", index: i });
    }
  }
  if (savedSeq.some((item, index) => item.empty && !nextSeq[index])) {
    findings.push({ code: "empty_thinking_block_missing" });
  }

  const nextBySig = new Map(next.map((item) => [item.signature, item]));
  for (const anchor of saved) {
    const current = nextBySig.get(anchor.signature);
    if (!current) {
      findings.push({
        code: "thinking_block_missing",
        signature: anchor.signature,
        empty: anchor.empty,
      });
      continue;
    }
    if (current.fingerprint !== anchor.fingerprint) {
      findings.push({
        code: "prefix_fingerprint_drift",
        signature: anchor.signature,
        saved: anchor.fingerprint,
        next: current.fingerprint,
      });
    }
  }
  return findings;
}

function checkMcpNames(names) {
  return names
    .filter((name) => !MCP_NAME.test(name))
    .map((name) => ({ code: "mcp_server_name_rejected_by_local_regex", name }));
}

function walkSchema(node, path, findings) {
  if (!node || typeof node !== "object") return;
  if (Array.isArray(node)) {
    node.forEach((item, index) => walkSchema(item, `${path}[${index}]`, findings));
    return;
  }
  for (const [key, value] of Object.entries(node)) {
    if (NONSTANDARD_SCHEMA_KEYS.has(key)) {
      findings.push({ code: "nonstandard_schema_keyword", path: `${path}.${key}` });
    }
    walkSchema(value, `${path}.${key}`, findings);
  }
}

function checkSchemas(schemas) {
  const findings = [];
  schemas.forEach((schema, index) => walkSchema(schema, `schemas[${index}]`, findings));
  return findings;
}

function handleResponse(response) {
  if (response.stop_reason === "schema_enforcement_failed") {
    return {
      action: "discard_and_retry",
      parseJson: false,
      runStrictTool: false,
    };
  }
  const serverTools = [];
  const clientTools = [];
  for (const block of response.content ?? []) {
    if (block.type === "server_tool_use" || block.type === "mcp_tool_use") {
      serverTools.push(block);
    } else if (block.type === "tool_use") {
      clientTools.push(block);
    }
  }
  return {
    action: "continue",
    parseJson: response.stop_reason === "end_turn",
    runStrictTool: response.stop_reason === "tool_use",
    serverTools,
    clientTools,
  };
}

function createIdleGuard(timeoutMs, now = () => Date.now()) {
  let lastEventAt = now();
  return {
    onSseEvent(event) {
      lastEventAt = now();
      return {
        reset: true,
        emptyThinkingDelta:
          event?.type === "content_block_delta" &&
          event?.delta?.type === "thinking_delta" &&
          event?.delta?.thinking === "",
      };
    },
    expired() {
      return now() - lastEventAt > timeoutMs;
    },
  };
}

function parseSseChunk(buffer) {
  const events = [];
  const parts = buffer.split("\n\n");
  const rest = parts.pop() ?? "";
  for (const part of parts) {
    const dataLine = part
      .split("\n")
      .find((line) => line.startsWith("data:"));
    if (!dataLine) continue;
    events.push(JSON.parse(dataLine.slice(5).trim()));
  }
  return { events, rest };
}

function assert(condition, message) {
  if (!condition) {
    throw new Error(message);
  }
}

const savedRequest = {
  system: "You are a coding agent. Today is 2026-12-22.",
  tools: [
    {
      name: "lookup",
      description: "Look up a record",
      input_schema: {
        type: "object",
        properties: { id: { type: "string" } },
        required: ["id"],
        additionalProperties: false,
      },
    },
  ],
  messages: [
    { role: "user", content: "Find record 42." },
    {
      role: "assistant",
      content: [
        { type: "thinking", thinking: "", signature: "sig-empty-1" },
        { type: "thinking", thinking: "Need the lookup tool.", signature: "sig-2" },
        { type: "tool_use", id: "tool-1", name: "lookup", input: { id: "42" } },
      ],
    },
  ],
};

const driftedRequest = {
  ...savedRequest,
  system: "You are a coding agent. Today is 2026-12-23.",
  messages: [
    savedRequest.messages[0],
    {
      role: "assistant",
      content: [
        { type: "thinking", thinking: "Need the lookup tool.", signature: "sig-2" },
        { type: "tool_use", id: "tool-1", name: "lookup", input: { id: "42" } },
      ],
    },
  ],
};

const historyFindings = checkHistory(savedRequest, driftedRequest);
assert(
  historyFindings.some((item) => item.code === "prefix_fingerprint_drift"),
  "expected prefix drift",
);
assert(
  historyFindings.some(
    (item) =>
      item.code === "thinking_block_missing" ||
      item.code === "empty_thinking_block_missing" ||
      item.code === "thinking_block_count_changed",
  ),
  "expected missing empty thinking block",
);

const stableFindings = checkHistory(savedRequest, savedRequest);
assert(stableFindings.length === 0, "unchanged history should pass");

const mcpFindings = checkMcpNames(["example-mcp", "localhost:8080", "docs_v1"]);
assert(mcpFindings.length === 1, "only localhost:8080 should fail the regex");
assert(mcpFindings[0].name === "localhost:8080", "colon name should be reported");

const schemaFindings = checkSchemas([
  {
    type: "object",
    properties: {
      note: { type: "string", nullable: true },
    },
  },
]);
assert(
  schemaFindings.some((item) => item.path.endsWith(".nullable")),
  "nullable should be flagged",
);

const failed = handleResponse({
  stop_reason: "schema_enforcement_failed",
  content: [{ type: "text", text: "{not-json" }],
});
assert(failed.parseJson === false, "must not parse JSON after schema_enforcement_failed");
assert(failed.runStrictTool === false, "must not run strict tools after schema_enforcement_failed");

const mixed = handleResponse({
  stop_reason: "tool_use",
  content: [
    { type: "server_tool_use", id: "srv-1", name: "web_search", input: { query: "opus" } },
    { type: "tool_use", id: "cli-1", name: "lookup", input: { id: "42" } },
  ],
});
assert(mixed.serverTools.length === 1 && mixed.clientTools.length === 1, "mixed tools");

let clock = 0;
const guard = createIdleGuard(1500, () => clock);
const sse = [
  'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":""}}\n\n',
  'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"thinking_delta","thinking":"done"}}\n\n',
].join("");
const parsed = parseSseChunk(sse);
assert(parsed.events.length === 2, "two SSE events");
clock = 1000;
const first = guard.onSseEvent(parsed.events[0]);
assert(first.emptyThinkingDelta === true, "empty thinking_delta detected");
clock = 2000;
assert(guard.expired() === false, "empty thinking_delta should reset idle timer");
clock = 4000;
assert(guard.expired() === true, "idle timer expires after silence");

console.log(
  JSON.stringify(
    {
      historyFindings: historyFindings.map((item) => item.code),
      mcpFindings,
      schemaFindings,
      failed,
      mixed: {
        server: mixed.serverTools.length,
        client: mixed.clientTools.length,
      },
      emptyThinkingDeltaResetsIdle: true,
    },
    null,
    2,
  ),
);
console.log("result=pass");
```

夹具故意做了两处漂移：system 日期从 2026-12-22 改到 2026-12-23，同时拿掉空 thinking block。MCP 名称里只有 `localhost:8080` 过不了本地正则。schema 里的 `nullable` 会被点名。`schema_enforcement_failed` 之后，`parseJson` 和 `runStrictTool` 都是 false。空 `thinking_delta` 会把 idle timer 续上。

我在 2026-12-23 08:33（Asia/Shanghai）连跑两次，最后一行都是 `result=pass`。没有网络。没有调用 Claude API。本地指纹对不上，只说明这份请求和保存时的前缀不一致。API 最终拒不拒绝，仍以它写在 `signature` 里的校验为准。

## 上线前核对这几条

- 先确认流量会不会被默认切到 5.6。Claude Code 2.1.354 会迁移账号里保存的 5.5 选项；settings 里写死的 model ID 不变。Enterprise 要等管理员打开。
- 回传 thinking block 的会话改成 append-only。不要改已经生成过 thinking 的 system、tools 和历史消息。空 thinking block 按原样送回。
- MCP connector 先 pin 工具表。server 名称先改成文档写明无需改动的短名称。`localhost:8080` 这种带冒号的名字，在 5.6 上会 400。
- structured output 和 strict tool 先扫掉 `nullable` 这类非标准关键字。响应处理先看 `stop_reason`，再 `JSON.parse` 或执行工具。
- 流式客户端对每一个 SSE 事件重置 idle timer，包括空的 `thinking_delta`。不要只在非空文本到达时续期。
- 同一轮如果同时出现 server tool 和 client tool，按类型拆开处理。回复时只送 `tool_result`。
- 切流前核对该组织或工作区的 30 天留存，以及 ZDR 资格。Claude API 不满足是 400，Google managed 不满足是 403。
- 为修迁移问题而改 system、tools 或 schema 时，放到新会话。已经 400 的旧会话，文档给的止损是 `drop_block`，并写明这是 stopgap。
- `/effort` 和 `/autocompact` 在 5.6 上要重设。5.5 保存过的等级和窗口不会继承。
- 窗口和 task budget 把 API 注入的写入速度提示算进去。这段不能关。

作者的判断：可靠做法是把“模型 ID 改了”和“请求契约还能沿用 5.5”分成两步。前一步看配置和默认模型。后一步看回传 thinking 时的前缀、MCP 名称和工具表、schema、stop reason、流式心跳，以及留存门禁。

## 改模型 ID，只说明请求会打到 5.6

团队把 Harness 的模型改成 `claude-opus-5-6`，第一轮还能返回。这可以和第二轮因为改了 system 日期、漏传空 thinking block，或 MCP 工具表变化而直接 400 同时成立。也可以和 HTTP 200 但 `stop_reason` 为 `schema_enforcement_failed` 同时成立。改模型 ID，只说明请求会打到 5.6。旧会话还能不能续上，要看回传 thinking block 时的前缀有没有被改过，以及守卫层有没有先拦住这些契约。

## 扩展阅读

* [What's new in Claude Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/whats-new-opus-5-6)
* [Claude Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/overview)
* [Claude Opus 5.6 migration guide](https://platform.claude.com/docs/en/models/opus-5-6/migration-guide)
* [Prefix checks on thinking blocks](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking/prefix-checks)
* [Preserved thinking](https://platform.claude.com/docs/en/build-with-claude/preserved-thinking)
* [MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector)
* [API and data retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)
* [Streaming messages](https://platform.claude.com/docs/en/build-with-claude/streaming)
* [Thinking blocks](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/blocks)
* [Introducing Claude Opus 5.6 and Claude Sonnet 5.6](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6)
* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.354](https://github.com/anthropics/claude-code/releases/tag/v2.1.354)
* [别把写进 sandbox.filesystem.ask 当成访问前会先问你](https://cfireworks.github.io/2026/12/22/2026-12-22-sandbox-filesystem-ask/)

## 讨论

你的 Harness 是自己拼 Messages 历史，还是交给 Claude Agent SDK 或 Claude Code？回传 thinking block 之前，有没有改过 system 里的日期、动态 MCP 工具表，或丢掉空 thinking block？流式客户端的 idle timer，是按任意 SSE 事件续期，还是只看非空文本？我没有调用 Claude API。夹具按 2026-12-23 上午打开的官方文档做本地模拟。
