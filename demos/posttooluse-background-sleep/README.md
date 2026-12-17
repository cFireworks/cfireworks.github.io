# demos/posttooluse-background-sleep

本地夹具：模拟一只在 `PostToolUse` 里扫描 Bash `tool_response.stdout` 的审计钩子。

- `naive_audit`：stdout 里没扫到密钥就报 `clean`。
- `careful_audit`：命令进了后台，或 stdout 为空、只有「moved to the background」提示时，报 `unknown`，不当成干净。
- 最后一步：后台任务写完后，再读输出文件，能扫到真正的输出。

依据：Claude Code changelog 2.1.349「Changed `PostToolUse` hooks to get little or no output from a command with `sleep` that moves to the background」；Tools reference「Foreground commands that move to the background」；Interactive mode「Background Bash commands」。

没有运行 Claude Code。样例输入按文档描述构造，不是真实会话抓取的。真实会话里 `PostToolUse` 对这类命令拿到的 `tool_response` 具体长什么样，未核实。`backgrounded` 是夹具为了表达「已转入后台」加的示意字段，不是文档写明的字段。

运行：

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
