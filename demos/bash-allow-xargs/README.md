# demos/bash-allow-xargs

本地夹具：一条 Bash allow 规则不等于「这个程序不管用什么方式调用都会被放行」。Claude Code 2.1.347 起，像 `Bash(rm *)`、`Bash(sed *)` 这样的 allow 规则不再覆盖 `xargs` 运行这些命令的情况：交互会话里会询问，`claude -p` 里会被拒绝。

依据：changelog 2.1.347 的 Changed (breaking) 一条；Permissions 页「Wrappers」里「xargs with no flags」一条。后者在 2026-12-15 08:21（Asia/Shanghai）仍写着 allow 规则会匹配不带旗标的 xargs，与 2026-12-13 的快照相同。

不联网，不运行 Claude Code。2.1.347 之前的「不带旗标」一列按 Permissions 页这条仍在发布的说明建模。只读的内部命令（如 grep）、deny/ask 规则、管道里的 xargs 是否同样变化，文档没写，输出里标 unverified。

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
