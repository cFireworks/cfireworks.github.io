# Interrupt 钩子事件的本地对照

本地脚本。按 2026-12-03 08:30:58（Asia/Shanghai）打开的 [Hooks reference](https://code.claude.com/docs/en/hooks)、[Hooks guide](https://code.claude.com/docs/en/hooks-guide) 和 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.335**，把「这一轮怎么停」在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。

这是按官方页和 2.1.335 changelog 做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。三种来源的键名 `fixture_stopped_by` 是夹具自己的标签，不是运行时 schema。

```bash
python3 demos/interrupt-hook-event/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

正常说完：只调度 `Stop`，不调度 `Interrupt`，也不调度 `StopFailure`。`Stop` 的 exit 2 仍按参考页记成可以续轮。依据是 Hooks reference，不是把续轮能力抄到 `Interrupt` 上。

用户中断：不调度 `Stop`。依据是参考页那句用户中断不跑 `Stop`。版本是 `2.1.335` 时调度 `Interrupt`，`fixture_stopped_by=person`，`label_is_official_field=0`。`2.1.334` 不调度 `Interrupt`。更早版本会不会弹出未知事件警告，`unknown_event_warning=unverified`，不抄 `PreSkillShellCommand` 那句警告原文。

`another_session` 和 `system`：都调度 `Interrupt`，两个标签彼此不同，也和 `person` 不同。`Stop`、`StopFailure`、`SessionEnd` 是否同时开火，值是 `unverified`，`simulated=0`。`system` 不等于、也不被断言为不等于 `StopFailure`。`another session` 具体指哪一种会话，未核实。

API 错误：调度 `StopFailure`，不调度 `Stop`。不调度成 `Interrupt`。`interrupt_scheduled=unverified`，`equals_system_interrupt=unverified`。

会话退出：调度 `SessionEnd`，`reason=prompt_input_exit`。不画成 `Interrupt`。`reason` 表里没有 `interrupted`，也没有 `completed`。

`Interrupt` 上的 exit 2、`decision: "block"`、`additionalContext` 能不能撤销中断：`unverified`，`exit2_undo_simulated=0`。

`PermissionRequest` 的 `interrupt`、`PostToolUseFailure` 的 `is_interrupt`、PostToolUse after an interrupt、mod 的 `session.stop`、自托管 runner 的 post-session 结束原因，都标成不是这只事件。子代理被打断走哪只，`unverified`，不模拟。
