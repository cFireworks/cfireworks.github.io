# auto 模式拦 MCP 浏览器/模拟器动作：本地对照

本地脚本。按 Claude Code changelog **2.1.340**（GitHub release `published_at` `2026-12-08T22:05:51Z`，北京时间 2026-12-09 06:05:51）的一条 Changed：

> Changed auto mode to block browser and simulator actions from MCP servers, such as Playwright clicks, when its safety check flags them, even if a rule allows them

把一个问题在本地走一遍：auto 模式里，一条权限 allow 规则命中了来自 MCP 服务器的浏览器动作或模拟器动作（例如 Playwright 点击），安全检查又标了它，这条规则还能不能让它过去。

不访问网络，不启动 Claude Code，不调用模型，不打开浏览器，不装依赖。

```bash
python3 demos/auto-mode-mcp-browser-simulator/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 browser_invoked=0 runtime_version_probe=0`。

## 夹具不断言的事

- 「a rule」指的是 `permissions.allow`，还是分类器内部的 `autoMode.allow` 例外：changelog 只写 a rule。
- 安全检查没标的 MCP 浏览器动作会怎样。
- auto 模式以外的模式会怎样。
- Claude in Chrome 扩展的浏览器动作：文档另有一条，记为 `separate_documented_path`。
- 内置 MCP 服务器 `computer-use` 的模拟器动作是否在这句话范围内：changelog 没点名，记为 `unverified`。
