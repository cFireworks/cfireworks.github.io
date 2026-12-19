# demos/mcp-skills-ga

本地夹具：按 Claude Code 文档描述，推演「MCP 技能在某种会话里是否可用」，并列出 MCP 技能里被忽略的本地技能特性。

- 依据 changelog 2.1.353（Changed）：「Skills from MCP servers are now generally available」
- 依据 MCP 文档「Use skills from MCP servers」：可用性按登录方式、套餐、会话类型、连接方式区分；Team/Enterprise 用 `/login` 时在组织打开之前关闭，2027-01-21 起默认打开；`claude -p`、Agent SDK、部分云会话不支持。
- 依据 Skills 文档「Features Claude Code ignores in MCP skills」。
- 夹具不把 GA 作为判断输入：用来说明「GA」这个标签本身不决定某个会话能不能用 MCP 技能。

没有运行 Claude Code。文档页没有标版本号，夹具不代表真实 Claude Code 行为。

运行：

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
