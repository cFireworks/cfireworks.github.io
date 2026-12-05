# hooks 里 MCP 服务器详情的本地对照

本地脚本。按 2026-12-05 08:26:30–08:26:34（Asia/Shanghai）打开的 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.337**、[Hooks reference](https://code.claude.com/docs/en/hooks) 和 [McpServerProvenance](https://code.claude.com/docs/en/agent-sdk/typescript#mcpserverprovenance)，把「hooks 收到的 MCP 服务器详情能不能只认 `name` 和 `source`」在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code 或 Claude Desktop，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。没有抓过真实 hook JSON。

这是按官方页和 2.1.337 changelog 做的本地模拟，不是 Claude Code 运行时。`built_in` 的 JSON 类型官方页没写。夹具用字符串 `set` 表示 changelog 那句 sets it。出现 boolean 就拒绝。占位名 `desktop-own-server` 不是文档里的服务器名。

`runtime_version_probe=0`。不把 OTEL 嵌套会话规则写进 hook 判断。`ui_group` 只放在 payload 旁边，证明钩子不抄 `/mcp` 的分组。

```bash
python3 demos/mcp-server-built-in/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

`Bash`：没有 `mcp_server`，`read_built_in=0`，状态是 `no_object`。

`2.1.336` 的 MCP 工具：有 `name` 和 `source`，没有 `built_in`。新钩子记 `absent`，`assumed_absent_means_not_desktop=0`。只看名字的旧钩子把这次调用当成不是 Desktop 自己的服务器，`old_treated_absence_as_not_desktop=1`。`mcp__` 前缀不参与判断。

`2.1.337`、占位名、键的值是 `set`：状态是 `set`。`source` 用了文档没写过的占位，不把它当成 `sdk`，也不拿它解释这个键。旧钩子因为名字不在保留名里，把标记漏掉。`only_computer_use_counts=0`。

同名 `computer-use`、`source` 为 `user`、没有这个键：新钩子仍是 `absent`。旧钩子因为保留名把它当成 Desktop 自己的服务器。加载时跳过保留名是另一条规则，夹具不模拟加载器。

`source: plugin`，旁边放着 `ui_group=built-in`：钩子记 `source_is_plugin=1`，`ui_group_copied=0`，键缺失仍是 `absent`。这不是在说 2.1.337 的 `/mcp` 仍会分错组。

`source: sdk`、没有这个键：`source_is_sdk=1`，`sdk_equated_with_built_in=0`。和上面那条带 `set` 的记录对照，两条信号分开断言。

`Elicitation` / `ElicitationResult`：状态是 `name_only`，`read_built_in=0`。前一条即使调用方误放了带标记的对象，也不读。

`built_in: true`：`typed_as_boolean=1`，状态是 `refused_boolean`。

payload 上另放 `tool_source=sdk_host_builtin_mcp`：`otel_consulted=0`，`nested_rule_applied=0`，hook 状态仍按键缺失记 `absent`。这不是在声称真实会话里两路信号的对应关系。

`PermissionRequest`、`PostToolUse`、`PostToolUseFailure`、`PermissionDenied`：对象在，键没有被夹具发明上去，`claimed_built_in_on_all_events=0`。changelog 没有按事件点名这个字段会不会都出现。
