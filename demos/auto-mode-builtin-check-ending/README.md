# auto 模式内置安全检查要结束了：本地对照

本地脚本。按 2026-12-08 08:39:01–08:39:02（Asia/Shanghai）打开的 changelog（GitHub 仓库 `CHANGELOG.md`，2.1.339）、[Permission modes](https://code.claude.com/docs/en/permission-modes.md#server-side-classifier-review)、[Hooks reference](https://code.claude.com/docs/en/hooks.md#pretooluse-updatedinput-in-auto-mode)、[Errors](https://code.claude.com/docs/en/errors.md#hook-changed-input-after-review) 和 [Auto mode classifier request charges](https://code.claude.com/docs/en/auto-mode-classifier-billing.md)，把两件事在本地走一遍：

1. 一场 auto 模式会话里，现在是哪一路检查在起作用：服务端检查、Claude Code 自己的分类器请求（内置检查），还是两者都没有、改由人批准。
2. PreToolUse hook 用 `updatedInput` 改了工具输入之后，服务端审查过的是不是真正会执行的那份输入。

不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。没有在真实会话里见过 2.1.339 的两条警告。

```bash
python3 demos/auto-mode-builtin-check-ending/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具不断言的事

- 2.1.339 的两条警告原文长什么样：changelog 只说「Added a warning」，没有给出警告文案。夹具不模拟警告本身。
- 内置检查结束之后，仍靠内置检查的会话里，hook 改输入会怎样：changelog 说有一条警告讲「what will change」，官方页没有写出变化内容。夹具记为 `unverified_future_change`。
