# demos/agent-plugins-portable-hooks

本地模拟：按 Agent Plugins 1.1.0 规范，演示两件事。

1. 客户端不支持钩子时，按 §11.3 忽略 `hooks.json`，技能和 MCP 仍加载；不支持某组件本身不算错误。
2. 只认 `file.modify` 的 PostToolUse 处理器会漏掉 `shell`、`mcp` 和无画像的调用；带兜底的处理器会把这三种情况记下来。

不启动任何 agent 客户端。夹具里的工具名和路径是按规范构造的，不是某家客户端的实测输出。

## 运行

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。

也可以不启动客户端，直接把 JSON 喂给处理器（钩子作者指南里的做法）：

```bash
PLUGIN_ROOT="$PWD/plugin" PLUGIN_DATA="/tmp/plugin-data" \
  python3 plugin/hooks/check_edited_files.py < fixtures/post-shell.json
```

夹具里的 `PROJECT_ROOT` 需要先换成真实项目目录。`run_demo.py` 会做这一步。

## 目录

- `plugin/`：示例插件，含 `plugin.json`、`hooks.json`、`mcp.json`、一份技能和两个 PostToolUse 处理器
- `plugin/hooks/check_edited_files.py`：带兜底
- `plugin/hooks/check_file_modify_only.py`：只认 `file.modify`，用来对照漏检
- `plugin/hooks/check_project_state.py`：Stop 时按项目文件再查一次
- `fixtures/`：四种 PostToolUse 输入，以及一份 Stop 输入
