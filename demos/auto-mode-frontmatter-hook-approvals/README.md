# auto 模式与 frontmatter 钩子的批准：本地对照

按 Claude Code changelog **2.1.345** 的一条 Changed：

> Changed auto mode to ignore approvals from hooks of skills, commands and agents; hooks in your settings and plugins can still approve

在本地走一遍：「钩子返回了 allow」是不是等于「auto 模式已经放行」。

不访问网络，不启动 Claude Code，不执行任何钩子，不装依赖。

```bash
python3 demos/auto-mode-frontmatter-hook-approvals/run_demo.py
```

stdout 最后一行是 `result=pass`。

## 夹具不断言的事

- 被忽略的批准之后，这次调用是交给分类器、弹提示还是被拒：changelog 没写，记为未说明。
- 这些钩子的 deny / ask 是否照常生效：句子只讲 approvals。
- 非 auto 模式：句子只点名 auto mode。
- mod 的 `tool.check` 批准：句子没点名。
