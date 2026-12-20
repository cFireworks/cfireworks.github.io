#!/usr/bin/env python3
r"""本地审计脚本：找出沙箱路径列表里「为 Windows 写的」条目，并判断 claude doctor（2.1.353）会不会点名这个列表。

背景：Claude Code 2.1.353 的 changelog 写：
  Added claude doctor warnings on macOS and Linux for Windows-style sandbox paths in your own settings,
  and for a managed sandbox.enabled: false that turns off your own sandbox setting

doctor 警告下面的 Fix 原文（2026-12-20 08:25 Asia/Shanghai 在 linux-x64 上实测）：
  Here each is read as a relative path, so a deny protects nothing and an allow opens nothing,
  and on Linux a write deny can leave an empty folder of that name while a command runs.
  To cover this computer too, add the path as it is spelled here to the same list.
  A list that holds a path spelled for this computer is taken as shared across systems and is not named here.

本脚本不运行 Claude Code，也不启动沙箱。它按上面这句 Fix 和当天的实测结果，复现「doctor 会不会点名某个列表」：
  - 为 Windows 写的条目：盘符路径（C:\... 或 C:/...）和 UNC 路径（\\server\share）。只有反斜杠的相对路径（..\x）不算。
  - 「为本机写的」条目：以 / 开头的绝对路径，或以 ~ 开头的路径。./x、x 这类相对写法不算。
  - 一个列表里有为 Windows 写的条目、且没有任何为本机写的条目时，doctor 会点名；同一列表里只要有一条为本机写的，就不点名。
  - 实测中 doctor 点名了用户设置 ~/.claude/settings.json 和项目本地设置 .claude/settings.local.json，
    没有点名项目共享设置 .claude/settings.json（目录未信任）。

关键点：doctor 不点名，不等于列表里没有 Windows 路径。混合列表里的 Windows 条目仍然在，仍然按相对路径读。
所以脚本另外列出「doctor 不会点名、但仍然含有 Windows 路径」的列表。

用法：
  python3 run_demo.py            # 跑内置用例并自检，最后一行 result=pass 或 result=fail
  python3 run_demo.py 文件.json  # 审计一个 settings 文件
"""
import json
import re
import sys

LISTS = ("allowWrite", "denyWrite", "denyRead", "allowRead")
BS = "\\"
WIN = re.compile(r"^(?:[A-Za-z]:[" + BS + BS + r"/]|[" + BS + BS + r"]{2}[^" + BS + BS + r"/]+[" + BS + BS + r"/])")


def is_windows_style(p):
    return bool(WIN.match(p))


def is_local_style(p):
    return p.startswith("/") or p.startswith("~")


def audit_list(entries):
    win = [p for p in entries if is_windows_style(p)]
    local = [p for p in entries if is_local_style(p)]
    return {
        "windows": win,
        "local": local,
        "doctor_names": bool(win) and not local,
        "windows_hidden_from_doctor": bool(win) and bool(local),
    }


def audit_settings(obj):
    fs = (obj.get("sandbox") or {}).get("filesystem") or {}
    return {k: audit_list(fs.get(k) or []) for k in LISTS if isinstance(fs.get(k), list)}


CASES = [
    # (说明, 列表内容, 期望 doctor 点名, 期望「有 Windows 路径但 doctor 不点名」)
    ("只有 Windows 盘符路径", ["C:" + BS + "Users" + BS + "lab" + BS + "project", "D:" + BS + "build"], True, False),
    ("Windows 路径加本机绝对路径 /tmp/ok", ["C:" + BS + "Users" + BS + "lab" + BS + "project", "/tmp/ok"], False, True),
    ("Windows 路径加 ~/lab", ["C:" + BS + "Users" + BS + "lab" + BS + "project", "~/lab"], False, True),
    ("Windows 路径加相对路径 ./out", ["C:" + BS + "Users" + BS + "lab" + BS + "project", "./out"], True, False),
    ("正斜杠盘符路径 C:/Users/lab/secrets", ["C:/Users/lab/secrets"], True, False),
    ("UNC 路径", [BS + BS + "server" + BS + "share" + BS + "data"], True, False),
    ("只有反斜杠的相对路径", [".." + BS + "Users" + BS + "lab"], False, False),
    ("只有本机路径", ["~/.ssh", "/etc"], False, False),
]


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            res = audit_settings(json.load(f))
        for name, r in res.items():
            print(f"sandbox.filesystem.{name}: windows={r['windows']} doctor_names={r['doctor_names']} "
                  f"windows_hidden_from_doctor={r['windows_hidden_from_doctor']}")
        return 0
    ok = True
    for desc, entries, want_named, want_hidden in CASES:
        r = audit_list(entries)
        good = r["doctor_names"] == want_named and r["windows_hidden_from_doctor"] == want_hidden
        ok = ok and good
        print(f"[{'ok' if good else 'BAD'}] {desc}: entries={entries} doctor_names={r['doctor_names']} "
              f"windows_hidden_from_doctor={r['windows_hidden_from_doctor']}")
    print("result=pass" if ok else "result=fail")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
