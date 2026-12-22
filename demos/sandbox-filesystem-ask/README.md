# demos/sandbox-filesystem-ask

本地模拟：按 Claude Code 2.1.354 的 `sandbox.filesystem.ask` 文档条目，判断一次访问会不会被 ask 拦住、会不会出现提示、批准后能不能访问。

依据 Settings reference 的 `sandbox.filesystem.ask`、`allowRead`、`sandbox.filesystem.disabled`，以及 changelog 那句 Added。夹具是按文档构造的 settings，不是某次真实会话导出的文件。

不访问网络，不运行 Claude Code，不启动沙箱。文档没写的情况输出 `unverified`。例如 macOS 上会话起始目录是否仍可读，文档只写了 Linux and WSL2。

## 运行

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。上一行是 `network=0 claude_invoked=0 sandbox_invoked=0`。

## 夹具

- `fixtures/user-settings.json`：文档里的用户设置示例，`~/Notes` 拦读写，`~/Reports` 只拦写入
- `fixtures/project-settings.json`：项目设置里的 ask。`reason` 在项目和本地设置里被忽略
- `fixtures/parent-settings.json`：parent settings 里的 ask。文档写这类条目拦住但不提问
- `fixtures/deny-overlay.json`：ask 旁边同时有 `denyRead`、`denyWrite` 和 Read/Edit deny。批准后 deny 仍然拦住
- `fixtures/permissions-ask.json`：`permissions.ask` 里的 Read/Edit 规则。这是另一条路，不由沙箱 ask 判定

## 夹具不断言的事

- 提示的具体文案、按钮文字
- 被拦命令的错误在什么条件下不点名路径
- 原生 Windows
- 任何 Claude Code 实测结果
