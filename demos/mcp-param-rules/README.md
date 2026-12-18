# demos/mcp-param-rules

本地夹具：按 Claude Code 权限文档描述的参数匹配规则，模拟 MCP 工具上的 deny / ask 参数规则。

- 依据 changelog 2.1.352：「Added support in settings files for deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)`」
- 依据 Permissions 页「Match by input parameter」：参数必须是顶层字段；一条规则一个参数；`*` 通配；省略的参数不匹配；比较字面输入。
- 同一页（2026-12-18 上午核对时）仍写：「When Claude Code loads a settings file, it skips any `mcp__` rule that has parentheses.」以及 MCP 工具的参数 deny 要经 `--disallowedTools` 传入。
- 所以夹具对同一组调用算两遍：`changelog_2_1_352` 按 settings 里的参数规则生效算，`permissions_page_as_read` 按 settings 跳过带括号的 `mcp__` 规则算。夹具不判断真实 Claude Code 走哪一种。

没有运行 Claude Code。样例调用是按文档构造的，不是真实会话抓取的。

运行：

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
