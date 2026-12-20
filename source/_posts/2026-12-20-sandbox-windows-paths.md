---
title: "别把 doctor 没点名当成沙箱路径已经写对本机：2.1.353 起会警告只含 Windows 写法的列表，同一列表里再加一条本机路径，警告就消失，Windows 条目还在"
date: 2026-12-20 10:00:00
updated: 2026-12-20 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 沙箱
  - 安全
  - 控制环
  - 开发工具
description: "不要把 doctor 没点名当成沙箱路径已经写对本机。Claude Code 2.1.353 起，claude doctor 在 macOS 和 Linux 上会警告只含 Windows 写法的沙箱路径列表。同一列表里再加一条 / 或 ~ 开头的本机路径，警告就消失，Windows 条目还在。"
draft: false
---

团队把一份在 Windows 上写的 settings 同步到 Linux 开发机和 CI。里面 `denyRead` 写着 `C:\Users\...\.ssh`。升级到 2.1.353，跑 `claude doctor`，没有看到沙箱路径警告，于是以为没问题。

不要把 doctor 没点名当成沙箱路径已经写对本机。Claude Code 2.1.353 起，`claude doctor` 在 macOS 和 Linux 上会警告自己设置里的 Windows 风格沙箱路径。警告下面的 Fix 说，这些路径在本机被当成相对路径读。同一句也说：一个列表里只要有一条按本机写法写的路径，这个列表就被当成跨系统共享的列表，不再点名。2026-12-20 上午在 linux-x64 上实测：`allowWrite` 只有 `C:\Users\lab\project` 和 `D:\build` 时会点名；同一列表加上 `/tmp/ok` 或 `~/lab` 后不再点名，Windows 条目仍在；加上 `./out` 仍会点名。所以 doctor 没点名，有两种可能：列表里没有 Windows 路径，或者列表里同时有本机写法的路径。

我在 2026-12-20 08:27–08:28（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.353`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 18, 2026）、[v2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)（`published_at` `2026-12-18T20:34:55Z`，北京时间 2026-12-19 04:34:55，`draft` 为 false，`prerelease` 为 false）和前一条 [v2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352)（`published_at` `2026-12-17T18:35:15Z`）。截至这一轮，没有更新的版本。同一轮打开了 [Settings reference](https://code.claude.com/docs/en/settings-reference) 的 [Sandbox path prefixes](https://code.claude.com/docs/en/settings-reference#sandbox-path-prefixes)。changelog 那句 Added，在 GitHub `CHANGELOG.md`、文档站和 release 正文里是同一句。随后在 linux-x64 上分别安装 2.1.353 和 2.1.352，每次用新的 HOME 和空工作目录，未登录，跑 `claude doctor`。退出码都是 0。没有启动沙箱。

[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写过沙箱命令默认读不到保存的登录。[12 月 12 日](https://cfireworks.github.io/2026/12/12/2026-12-12-sandbox-allow-new-repositories/)写过项目目录能写，不等于沙箱里能新建仓库。今天不重讲这两件事。今天看诊断输出：doctor 没报，检查有没有覆盖到这份列表。

<!-- more -->

## 这条警告说了什么

changelog **2.1.353** Added 的原文是：

> Added `claude doctor` warnings on macOS and Linux for Windows-style sandbox paths in your own settings, and for a managed `sandbox.enabled: false` that turns off your own sandbox setting

主语是 `claude doctor`，平台是 macOS and Linux，对象是 your own settings 里的 Windows-style sandbox paths。同一版还有一句 Fixed：invalid managed `sandbox` value, such as `false`, turning the sandbox on and blocking all sites on macOS (regression in 2.1.352)。managed 的 `sandbox` 值这一周行为变过。今天不展开。

2.1.353 在用户设置里只放 Windows 路径时，doctor 打印的警告原文是：

> Sandbox paths written for Windows name no folder on this computer: C:\Users\lab\project (sandbox.filesystem.allowWrite, user settings), D:\build (sandbox.filesystem.allowWrite, user settings)

Fix 原文是：

> Here each is read as a relative path, so a deny protects nothing and an allow opens nothing, and on Linux a write deny can leave an empty folder of that name while a command runs. To cover this computer too, add the path as it is spelled here to the same list. A list that holds a path spelled for this computer is taken as shared across systems and is not named here.

「按相对路径读」「deny 保护不了任何东西」「allow 也打不开任何东西」，以及「Linux 上写拒绝可能在命令运行期间留下同名空文件夹」，都来自这句 Fix。没有启动沙箱，没有在实际命令里验证这些效果。

[Sandbox path prefixes](https://code.claude.com/docs/en/settings-reference#sandbox-path-prefixes) 写：`/` 是绝对路径，`~/` 相对 home，`./` 或不带前缀时，项目设置相对项目根，用户设置相对 `~/.claude`。页面没有说 Windows 盘符路径在 macOS 或 Linux 上怎么解析。`plansDirectory` 一节写了另一种设置遇到反斜杠的处理：Backslash on macOS, Linux, and WSL: the resolved path contains a backslash。那是 `plansDirectory` 的规则，不要直接套到沙箱路径上。

作者的判断，不是页上的句子：这条警告检查的是「列表看起来像不像只给 Windows 写的」，不是「每一条路径在本机有没有意义」。跨系统共享配置恰恰最容易是混合列表，而混合列表正是它不报的情况。

## 什么时候点名，什么时候不点名

下面这张表是 2026-12-20 08:27–08:28（Asia/Shanghai）在 linux-x64 上的实测。每次新的 HOME 和空工作目录，未登录。doctor 退出码都是 0。

| 用例 | 放在哪 | 版本 | doctor 是否点名 Windows 路径 |
| --- | --- | --- | --- |
| `allowWrite`: `["C:\\Users\\lab\\project", "D:\\build"]` | 用户设置 | 2.1.353 | 点名，两条都列出 |
| 同上 | 用户设置 | 2.1.352 | 不点名。旧版没有这条检查 |
| `allowWrite`: `["C:\\Users\\lab\\project", "/tmp/ok"]` | 用户设置 | 2.1.353 | 不点名 |
| `allowWrite`: `["C:\\Users\\lab\\project", "~/lab"]` | 用户设置 | 2.1.353 | 不点名 |
| `allowWrite`: `["C:\\Users\\lab\\project", "./out"]` | 用户设置 | 2.1.353 | 点名 |
| `denyRead`: `["C:/Users/lab/secrets"]`（正斜杠盘符） | 用户设置 | 2.1.353 | 点名 |
| `denyWrite`: `["\\\\server\\share\\data"]`（UNC） | 用户设置 | 2.1.353 | 点名 |
| `allowWrite` 只有 Windows 路径，`allowRead`: `["/tmp/ok"]` | 用户设置 | 2.1.353 | 点名 `allowWrite`。别的列表里的本机路径不算 |
| `denyRead`: `["C:\\Users\\lab\\secrets"]` | `.claude/settings.local.json` | 2.1.353 | 点名，标注 project local settings |
| `denyRead`: `["C:\\Users\\lab\\secrets"]` | `.claude/settings.json`（项目共享） | 2.1.353 | 不点名 |

项目共享 `.claude/settings.json` 未被点名，是在未信任目录里观察到的。信任之后是否会检查，未核实。`claude doctor --help` 写：Reads settings files in the current directory without a trust prompt。帮助里的这句，和这次对项目共享文件的观察，没有对上。以这次实测为准。

[John Burns 在 2026-12-19 的文章](https://johnburns.io/post/claude-2-1-353-names-a-windows-sandbox-path-only-when-the-list-has-no-local-path/)报告了同样的混合列表现象，可以作为旁证。本文以当天实测为准。

```mermaid
flowchart TD
  Read["读取一个 sandbox.filesystem 列表"] --> Win{"有 Windows 写法的条目吗"}
  Win -->|否| Quiet["不点名。这次检查没有看到 Windows 路径"]
  Win -->|是| Local{"同一列表有 / 或 ~ 开头的条目吗"}
  Local -->|"有：/tmp/ok、~/lab"| Shared["不点名。Windows 条目仍在"]
  Local -->|"无：只有 Windows 路径，或只加了 ./out"| File{"该列表在哪个文件"}
  File -->|"用户设置，或项目本地 settings.local.json"| Named["点名"]
  File -->|"项目共享 settings.json，未信任目录"| Untrusted["这次实测未点名。信任之后是否检查，未核实"]
```

图按 2.1.353 在 linux-x64 上的实测画。2.1.352 对同一批文件都不打印这条警告。

## 三种输出，三种该做的事

| doctor 的输出 | 说明什么 | 该做什么 |
| --- | --- | --- |
| 点名了 Windows 路径 | 这个列表里有盘符或 UNC 条目，而且同一列表没有 `/` 或 `~` 开头的本机路径 | 按 Fix 原文，给同一列表补上本机写法的路径。同时确认 Windows 条目在本机仍按相对路径处理。这句话来自 Fix，未在沙箱命令里验证 |
| 没点名，但文件里仍有 Windows 条目 | 可能是混合列表，也可能是项目共享 `settings.json` 这次没被检查，也可能是 2.1.352 及更早版本 | 打开四个列表。凡是盘符或 UNC 开头的条目，确认同一列表有没有本机写法的对应条目 |
| 没点名，文件里也没有 Windows 条目 | 这次检查覆盖到的文件里，没有它认定的 Windows 写法 | 仍要自己打开项目共享 `settings.json`。2.1.352 的安静，也不代表列表干净 |

作者的判断：诊断工具的沉默有两种原因：没有问题，或者检查没有覆盖到。把「没报」当成「没问题」，是把检查范围当成了事实范围。

## 三种 settings 片段

只含 Windows 路径时，2.1.353 会点名。下面这份按实测用例写。我在用户设置里保存过同样的列表，doctor 列出了两条：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "allowWrite": ["C:\\Users\\lab\\project", "D:\\build"]
    }
  }
}
```

同一列表加上本机绝对路径后，doctor 不再点名。Windows 条目还在：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "allowWrite": ["C:\\Users\\lab\\project", "/tmp/ok"]
    }
  }
}
```

加上 `./out` 仍会点名。相对写法不算 Fix 里说的「为本机写的路径」：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "allowWrite": ["C:\\Users\\lab\\project", "./out"]
    }
  }
}
```

审计时，关键是按列表判断，而不是按整个文件判断。下面两个函数来自本地脚本：盘符或 UNC 算 Windows 写法，`/` 或 `~` 开头算本机写法。同一列表有 Windows 条目、又没有本机条目，才对应 doctor 会点名的形状：

```python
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
```

`windows_hidden_from_doctor` 为真时，doctor 不会点名，列表里仍有 Windows 路径。这正是混合列表。

## 另一半警告没有实测

changelog 同一句还写：doctor 会警告 managed `sandbox.enabled: false` 关掉了你自己的沙箱设置。这条需要管理员路径上的 managed settings。这次没有实测，也不声称它在什么条件下出现。要看本机实际合并了哪些来源，Settings reference 写：run `/status` and read the `Setting sources` line。我没有在交互会话里打开过 `/status`。

## 升级之后不要止于 doctor 的输出

- 升级到 2.1.353 之后跑 `claude doctor`，但不要止于它的输出。没点名，只说明这次检查没有把这个列表报出来。
- 用脚本或 `rg` 直接搜四个列表里的盘符和 UNC 路径：`allowWrite`、`denyWrite`、`denyRead`、`allowRead`。
- 跨系统共享的 settings，给每个 Windows 条目配上本机条目，并确认 Windows 条目在本机的含义。Fix 原文说它们按相对路径读。
- 项目共享 `.claude/settings.json` 要自己打开看。未信任目录里，这次实测 doctor 没有点名这份文件。
- 2.1.352 及更早版本的 doctor 不会报这条。安静不代表干净。

可靠的做法是直接看文件。作者的判断：四个列表逐个检查，凡是盘符或 UNC 开头的条目，都确认同一列表里有没有本机写法的对应条目，并且知道 Windows 条目在本机仍按相对路径处理。

## 本地脚本按 Fix 和实测复现判断

`python3 demos/sandbox-windows-paths/run_demo.py` 是纯本地审计脚本，不运行 Claude Code，也不启动沙箱。它按 Fix 原文和当天实测，判断 doctor 会不会点名某个列表，并另外列出「含有 Windows 路径但 doctor 不会点名」的列表。脚本不是 Claude Code 本身。

我在 2026-12-20 08:28（Asia/Shanghai）连跑两次，八行都是 `ok`，最后一行都是 `result=pass`。判断与当天 doctor 实测一致。

## 诊断没报，只说明这次检查没有发现问题

团队把 Windows 上的 settings 同步过来，升级后跑 doctor，没有看到沙箱路径警告。这可以和列表里仍有 `C:\Users\...\.ssh` 同时成立。doctor 没点名，有两种可能：没有 Windows 路径，或者同一列表里已经有本机写法的路径。检查的范围要自己确认。打开文件，四个列表逐个看。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.353](https://github.com/anthropics/claude-code/releases/tag/v2.1.353)
* [Sandbox path prefixes](https://code.claude.com/docs/en/settings-reference#sandbox-path-prefixes)
* [Claude Code 2.1.353 names a Windows sandbox path only when that list has no path for this computer](https://johnburns.io/post/claude-2-1-353-names-a-windows-sandbox-path-only-when-the-list-has-no-local-path/)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)
* [别把项目目录能写当成沙箱里能新建仓库](https://cfireworks.github.io/2026/12/12/2026-12-12-sandbox-allow-new-repositories/)

## 讨论

你的 `allowWrite`、`denyRead` 里，还有没有 `C:\` 或 `\\server\share` 这种写法？同一列表里有没有 `/` 或 `~` 开头的本机路径？doctor 没点名的时候，你打开过项目共享的 `.claude/settings.json` 吗？我在 linux-x64 上跑过 2.1.353 和 2.1.352 的 `claude doctor`。没有启动沙箱。
