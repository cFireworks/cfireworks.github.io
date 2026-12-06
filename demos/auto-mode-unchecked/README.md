# auto 模式未检查动作的结果合同：本地对照

本地脚本。按 2026-12-06 08:23–08:24（Asia/Shanghai）打开的 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.337**、[SDKPermissionDenial](https://code.claude.com/docs/en/agent-sdk/typescript.md#sdkpermissiondenial) 和 [CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR](https://code.claude.com/docs/en/env-vars.md#variables)，把「subtype: success 能不能当成动作已经检查过」在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。没有跑过 claude -p 或 Agent SDK。

这是按官方页和 2.1.337 changelog 做的本地模拟，不是 Claude Code 运行时。夹具里的 permission_denials JSON 是按今天 SDK 类型写的形状，不是真实会话抓到的结果。

runtime_version_probe=0。分类器「有裁决的拒绝」和「没给出裁决」分开断言。claude -p / SDK 的默认起始模式是 Manual，本契约要先进入 auto 模式。

选择退出 is_error 翻转之后，若字段是 no_verdict，text/JSON 的 claude -p 退出码文档没写死，夹具标 unverified_after_opt_out，不编成 0 或 1。字段是 no_check_in_session 时，文档写了仍可能是退出码 1。

```bash
python3 demos/auto-mode-unchecked/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

干净的 success + is_error: false + 空的 permission_denials：新旧闸都通过，预测退出码 0。

success + is_error: true + auto_mode_unchecked: no_verdict：只看 subtype 的旧闸会放行；新闸失败；预测退出码 1。

success + is_error: true + auto_mode_unchecked: no_check_in_session：同样，旧闸放行，新闸失败，预测退出码 1。

选择退出 is_error 翻转（模拟 launch environment 里的 CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1）后，no_verdict 的 is_error 为 false。只看 is_error 的闸会放行；新闸仍读字段并失败。退出码标未核实。

同样选择退出后，no_check_in_session 的 is_error 为 false，但预测退出码仍是 1（文档对「会话没跑 check」写了 text/JSON 的 claude -p 仍可能退出 1）。

只有普通 permission_denials、没有 auto_mode_unchecked：这是有裁决的拒绝，不是今天这条合同。夹具不把它当成未检查，也不发明 is_error。

Manual 模式（permission_mode: default）的干净成功：不把本契约套上去。

subtype: error_during_execution：走结果类型的另一臂，不是「success 但 is_error」。

变量只从 launch environment 读：settings_env_counted=0。
