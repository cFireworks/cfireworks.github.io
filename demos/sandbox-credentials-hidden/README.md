# 沙箱默认隐藏常见登录凭据：本地对照

本地脚本。按 Claude Code changelog **2.1.341**（GitHub release `published_at` `2026-12-09T20:25:55Z`，北京时间 2026-12-10 04:25:55）的一条 Changed：

> Changed sandboxed commands to no longer read saved SSH, cloud and similar logins by default; allow one with `sandbox.filesystem.allowRead`, or all with `sandbox.credentials.preset` set to `"none"`

把一个问题在本地走一遍：「沙箱已经打开」是不是等于「沙箱里的命令已经读不到保存的 SSH、云登录」。

不访问网络，不启动 Claude Code，不启动真实沙箱，不读取任何真实凭据文件，不装依赖。

```bash
python3 demos/sandbox-credentials-hidden/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 sandbox_invoked=0 credential_files_read=0`。

## 夹具不断言的事

- 原生 Windows：文档只写 macOS、Linux、WSL2，记为 `unverified`。
- Claude Desktop Code 标签页的部分会话：文档写「some sessions」仍可读，changelog 写 Desktop 里隐藏登录被暂停（有例外），具体哪些会话未逐一核实。
- 版本号比较是字符串比较，只用于演示，不是版本解析器。
