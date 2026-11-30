# 五种 hook type 的本地对照

本地脚本。按 2026-11-30 08:35（Asia/Shanghai）打开的 [Hooks reference](https://code.claude.com/docs/en/hooks) 里五种 `type`、事件支持、timeout、HTTP 响应、prompt / agent 的 `ok` / `reason`，以及 async，[Hooks guide](https://code.claude.com/docs/en/hooks-guide) 里 prompt、agent、HTTP 三节，还有 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.332**，在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。

这是按官方页做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。五种 type 都不是 2.1.332 的新能力。agent hooks 和 async hooks 在 changelog 里没有单独的 Added 行，夹具不编首发版本。`mcp_tool` 首次出现在 **2.1.118** 的 Changed，不在 Added 标题下。

```bash
python3 demos/hook-types/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0`。

## 夹具在断言什么

`PreToolUse` 的 command，exit 2：`blocked=1`，`claude_waited=1`。同一条 exit 2 加上 `async: true`：`blocked=0`，`timeout_enforced=0`。async 的 deny JSON：`decision=deny`，`decision_effect=0`。`onFailure: "block"` 配在 async command 上：`onfailure_effect=0`。`asyncRewake` 且 exit 2：`rewake=1`，`blocked=0`，`timeout_enforced=1`。

HTTP 不打开连接。非 2xx：`blocked=0`，`nonblocking_error=1`。2xx 加 `permissionDecision: "deny"`：`blocked=1`。2xx 纯文本：`text_added_to_context=0`。500 且 `onFailure: "block"`：`blocked=1`，`since=2.1.295`。header 插值只用夹具字典里的 `fixture-token`，不读进程环境。写了 `allowedEnvVars` 才解析；未列出的名字变成空字符串；不写这份名单则 `interpolation=0`。

`Setup` 的 `mcp_tool`：`supported=0`，`tool_called=0`，debug 日志点名 Setup。launch、`--continue`、`--resume` 的 `SessionStart`：type 仍算支持，但 `tool_called=0`，日志点名 SessionStart。`/clear` 与 compaction 再次 `SessionStart`：`tool_called=1`。`isError: true` 默认 `blocked=0`；`onFailure: "block"` 时 `blocked=1`，`since=2.1.328`。读不出 verdict 时，`PreToolUse` 拒绝这次工具调用，`Stop` 是非阻塞错误。插件 server 的裸 key：`accepted=0`。`oauth_started=0`。

`Setup` 的 prompt 和 agent：`ran=0`，`error_text=not_on_page`。`PermissionRequest` 的 agent：`skipped=1`，权限流不变。同一事件的 prompt 且 `ok: false`：`denied=0`。command 返回 `decision.behavior: "deny"`：`denied=1`。`PermissionDenied` 的 prompt 和 agent：`output_discarded=1`，`retry=0`。command 的 `retry=1` 不撤销拒绝；无 verdict 时 `no_verdict_retry_ignored=1`，这条不另起进程。

`Stop` 的 prompt 且 `ok: false`、没有 `impossible`：`turn_continues=1`，`reason_fed=1`。带 `impossible: true`：`stop_allowed=1`。agent 忽略 `impossible`。`PreToolUse` 的 prompt 默认结束轮次；`continueOnBlock: true` 则轮次继续。agent 在 `PreToolUse` 上按后者处理，自己没有 `continueOnBlock` 字段。

同一事件 13 个 prompt 或 agent：`cap=12`，`used_session_cap_24=0`。同一 handler 出现在两份 settings 里：`runs=1`。再加上 plugin 和 skill 的副本：`runs=3`。两个 command 并行，exit 2 不取消另一个：`sibling_suppressed=0`。

`model_invoked=0`。八次本地 `python3` 之外不再起进程。六次 `tool_called` 只是计数，没有连接 MCP。
