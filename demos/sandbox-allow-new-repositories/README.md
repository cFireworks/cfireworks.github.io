# demos/sandbox-allow-new-repositories

本地夹具：模拟 Claude Code `sandbox.allowNewRepositories`（2.1.346 起，macOS）文档里写明的几条规则。

不联网，不运行 Claude Code，不执行 git。文档没写的情况输出 `unverified`。

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
