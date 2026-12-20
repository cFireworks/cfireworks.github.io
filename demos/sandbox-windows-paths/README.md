# demos/sandbox-windows-paths

本地审计脚本：找出 sandbox.filesystem 四个路径列表（allowWrite、denyWrite、denyRead、allowRead）里为 Windows 写的条目，并按 claude doctor 2.1.353 警告下的 Fix 原文判断 doctor 会不会点名这个列表。

脚本不运行 Claude Code，也不启动沙箱。

## 运行

    python3 run_demo.py
    python3 run_demo.py path/to/settings.json

第一条跑内置用例并自检，最后一行是 result=pass。第二条逐个列表打印：Windows 条目、doctor 是否会点名、是否「含有 Windows 条目但 doctor 不会点名」。

## 判断规则

- 为 Windows 写的条目：盘符路径（C:\... 或 C:/...）和 UNC 路径（\\server\share）。只有反斜杠的相对路径不算。
- 为本机写的条目：以 / 开头的绝对路径，或以 ~ 开头的路径。./out、notes 这类相对写法不算。
- 列表里有 Windows 条目、且没有为本机写的条目：doctor 点名。
- 同一列表里有一条为本机写的条目：doctor 不点名，但 Windows 条目仍在，仍按相对路径读。

2026-12-20 08:25（Asia/Shanghai）在 linux-x64 上用 2.1.353 和 2.1.352 实测过这些用例，脚本的判断与实测一致。2.1.352 的 doctor 对这些文件都不打印这条警告。
