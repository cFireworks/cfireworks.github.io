# 托管 PostToolUse 改写形状的本地对照

本地脚本。按 2026-12-02 08:28:17–08:28:18（Asia/Shanghai）打开的 [Hooks reference](https://code.claude.com/docs/en/hooks)、[changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.334** 和 [managed settings](https://code.claude.com/docs/en/managed-settings)，把托管 `PostToolUse` 的改写失败在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。

这是按官方页和 2.1.334 changelog 做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。错误说明是夹具自拟的，不是运行时原文。

```bash
python3 demos/managed-posttooluse-rewrite-shape/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

Bash 交回带 `stdout`、`stderr`、`interrupted`、`isImage` 的对象：托管路径 `rewrite_kept=1`，`model_view=replacement`。依据是 changelog 2.1.334 和参考页都要求这个形状。

托管 `PostToolUse` 加上纯字符串 `"[redacted]"`：`claude_error=1`，`rewrite_kept=0`，`silent_fallback=0`。`error_text` 以 `fixture:` 开头，`error_is_runtime_wording=0`。`original_in_context=unverified`，`error_replaces_original=unverified`，`model_view=unverified`。不演示原文一定消失，也不演示原文一定还在。

同一段纯字符串，按参考页对内置工具的表述：`silent_fallback=1`，`model_view=original`，`claude_error=0`。`basis=hooks_reference`，`runtime_after_2_1_334=unverified`。这是文档对照，不是 2.1.334 已核实改了用户、项目或插件钩子。

MCP 按参考页：`schema_checked=0`，一段字符串 `rewrite_kept=1`。`managed_split=unverified`。另有一条 `managed_mcp_string`，`simulated=0`，不演示托管 MCP 因形状报错。

Cowork 里参考页点名的 `AskUserQuestion`、`ExitPlanMode`：`reference_ignores_rewrite=1`，`model_view=original`。`managed_error=unverified`。`equated_with_cant_use_rewrite=0`。

失败调用：参考页已写主会话里托管 `PostToolUse` 在某些失败之后也会跑，`sentence_new_in_2_1_334=0`。`updated_tool_output_replaces_error=unverified`，`simulated_replacement=0`。

`classifierContext`：参考页写改写被拒绝则丢掉笔记。这条形状错误算不算拒绝，`managed_shape_error_counts_as_rejected=unverified`，`simulated_drop=0`。

少一个 Bash 字段会不会被丢掉，`missing_field_ignored=unverified`，不编。

没有本地进程。`exec_calls=0`。
