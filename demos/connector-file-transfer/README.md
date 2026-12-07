# 第一次把文件送到连接器：本地对照

本地脚本。按 2026-12-07 08:27:19（Asia/Shanghai）打开的 [Send files to a connector](https://code.claude.com/docs/en/mcp.md#send-files-to-a-connector)、[Approve files sent to a connector](https://code.claude.com/docs/en/mcp.md#approve-files-sent-to-a-connector)、[permission modes](https://code.claude.com/docs/en/permission-modes.md) 和 [errors](https://code.claude.com/docs/en/errors.md)，把「允许规则 / auto / bypassPermissions 能不能让第一次传文件直接走」在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖。没有跑过真实的文件传输或权限提示。

这是按今天打开的官方页做的本地模拟，不是 Claude Code 运行时。changelog 页首仍是 2.1.337，里面没有这条；功能要求写的是 Claude Code v2.1.333 或更高。不要把今天的文档补全写成一次新版本发布。

```bash
python3 demos/connector-file-transfer/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

第一次把文件从这台电脑送到 Anthropic Directory 里的连接器：

- auto 模式仍弹出权限提示，文件还没送出。
- 即使有 allow 规则，或分类器已经放行，仍弹出提示。
- bypassPermissions 同样仍弹出提示。
- dontAsk 下这次传输失败，文案对上 errors 里的 `No file was sent: the first time that Claude Code sends a file to a connector`。allow 规则或 PreToolUse hook 的 `"allow"` 也批准不了。

同台电脑上，已经对这个连接器做过第一次传输之后的文件，以及每一次送到 Google Drive、Gmail、Microsoft 365 的文件：不再走这条特殊的第一次提示，夹具按「跟着权限模式和规则走」处理（这里用一条匹配的 allow 规则表示可以送出）。文档写这三个连接器走它们自己的文件工具；组织的 **File uploads to connectors** 开关也挡不住它们。

功能要求不满足时（关掉 feature-flag fetching、打开 Code Mode、自定义 `ANTHROPIC_BASE_URL`、组织策略不允许上传），夹具只断言「要求没满足、文件没送出」，不发明这时会不会弹提示。
