# asyncRewake 连续叫醒上限的本地对照

本地脚本。按 2026-12-01 08:29:32–08:29:33（Asia/Shanghai）打开的 [Hooks reference](https://code.claude.com/docs/en/hooks)、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)、[环境变量](https://code.claude.com/docs/en/env-vars) 和 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.333**，把 `asyncRewake` 的 exit 2 和 Stop 的续轮上限在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。不读取进程里的 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。上限只来自夹具参数。

这是按官方页和 2.1.333 changelog 做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。

```bash
python3 demos/asyncrewake-wake-cap/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 read_process_env=0`。

## 夹具在断言什么

会话空闲，`async: true`，exit 2：`immediate_wake=0`，`waits_for_interaction=1`，`blocked=0`，`timeout_enforced=0`。

会话空闲，`asyncRewake`，exit 2：`immediate_wake=1`，`timeout_enforced=1`，`blocked=0`。stderr 非空时 `reminder=stderr`；stderr 为空时用 stdout，`reminder=stdout`。同一字段在 exit 0 时 `immediate_wake=0`，仍等到下次交互。

`asyncRewake` 连续快速 exit 2，默认上限 8：前 8 次 `wake=1`，第 9 次 `wake=0`。这是 changelog **2.1.333** 的句子。Stop 连续拦截、中间没有工具调用：前 8 次续轮，第 9 次 `overridden=1`，`turn_ended=1`。这是 Stop input 的旧契约，changelog **2.1.143**。两条计数不共享。变量名都是 `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`。

Stop 的续轮计数在工具调用时归零，下一回 exit 2 重新算第 1 次。这句只写在 Stop input。`asyncRewake` 一侧 `tool_call_resets=unverified`，`row_break_rule=unverified`，调度器不实现这条重置。

把参数提高到 `12` 之后，Stop 按参考页放行 12 次、第 13 次覆盖；`asyncRewake` 按 changelog 的 “changes it” 叫醒 12 次、第 13 次停止。参数设为 `0` 时，Stop / SubagentStop 那条句子是关掉上限，9 次拦截都 `continued=1`。`asyncRewake` 在 `0` 上 `wake=unverified`，`attempts=0`，不演示「设为 0 一定关掉叫醒上限」。

`stop_hook_active` 只记在 Stop 上。指南那种「读到 true 就 exit 0」记成轮次结束，不消耗一次拦截。`asyncRewake` 有没有对应输入字段，`asyncrewake_stop_hook_active=unverified`。撞上限时的提示原文，`asyncrewake_warning_text=unverified`。

`TeammateIdle` 的 exit 2 让队友继续干活，`cap_applied=0`。环境变量条目没有点它的名。SubagentStop 的生命周期不在这个夹具里重放，只记环境变量页点了名。

三次本地 `python3` 之外不再起进程。连续次数是重放这三次里读到的 exit code。
