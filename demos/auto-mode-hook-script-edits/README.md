# demos/auto-mode-hook-script-edits

本地夹具：在 auto 模式下，修改 PreToolUse / PermissionRequest 钩子所运行的脚本，和修改普通项目文件不是一回事。

依据：changelog 2.1.346 的 Changed 一条；Permission modes 页「How the classifier evaluates actions」第 2 步与「Protected paths」。

不联网，不运行 Claude Code。2.1.346 的「check」具体结果、其他钩子事件的脚本，文档没写，输出里标 `unverified`。

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
