# demos/plugin-uninstall-saved-secrets

本地夹具：模拟 Claude Code 插件卸载时「保存的选项和密钥」以及数据目录会删还是会留。

依据：changelog 2.1.346 的 Added 一条，以及 Plugin commands reference 的「What an uninstall deletes and keeps」。

不联网，不运行 Claude Code。文档没写的情况输出 `unverified`。

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
