---
title: "别把 Bash allow 规则当成 xargs 调它也会放行：2.1.347 起 Bash(rm *) 这类规则不再覆盖 xargs 运行的命令，会询问，claude -p 里会被拒绝"
date: 2026-12-15 10:00:00
updated: 2026-12-15 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 权限模式
  - Bash
  - 控制环
  - 安全
description: "不要把一条 Bash allow 规则当成这个程序不管用什么方式被调用都会被放行。Claude Code 2.1.347 起，像 Bash(rm *)、Bash(sed *) 这样的 allow 规则不再覆盖 xargs 运行这些命令的情况：会询问，在 claude -p 里会被拒绝。"
draft: false
---

你在 settings 里写了 `Bash(rm *)`，是为了让清理构建产物不再弹窗。某天 Claude 写成 `find build -name '*.o' | xargs rm`，或者单独一行 `xargs rm`。行里仍然有 `rm`，规则里也写了 `rm`。升到 2.1.347 之后，这两件事不再自动对上。

不要把一条 Bash allow 规则当成「这个程序不管用什么方式被调用都会被放行」。allow 规则管的是命令文本的写法。Claude Code 2.1.347 起，像 `Bash(rm *)`、`Bash(sed *)` 这样的 allow 规则不再覆盖 `xargs` 运行这些命令的情况：会询问，在 `claude -p` 里会被拒绝。

我在 2026-12-15 08:23（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.347`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 14, 2026）、[v2.1.347](https://github.com/anthropics/claude-code/releases/tag/v2.1.347)（`published_at` `2026-12-14T19:55:28Z`，北京时间 2026-12-15 03:55:28，不是 draft，也不是 prerelease；前一条 v2.1.346 是 `2026-12-11T19:54:56Z`）和 [Permissions](https://code.claude.com/docs/en/permissions) 的 Wrappers、Exec wrappers and `find` actions、What a Bash rule doesn't match。GitHub `CHANGELOG.md`、文档站 changelog 和 release 正文里，下面这句 breaking 是同一句。没有跑过 Claude Code。夹具是本地模拟。2.1.347 之前「不带旗标的 xargs 会被剥掉」这一列，按 Permissions 页今天仍在发布的那一条推断。

[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱按执行者划的读边界：同一个 `~/.aws`，沙箱里的命令读不到，Read 工具仍可能读到。今天不重写那一层。今天看的是权限规则本身：一条 allow 规则到底覆盖命令的哪些写法。

<!-- more -->

## allow 规则对上的是写出来的那一行

[Permissions](https://code.claude.com/docs/en/permissions) 的 Bash 一节开头是：

> Bash rules match the whole command text, with `*` standing in for any text.

复合命令会先拆开。页上点名的分隔符是 `&&`、`||`、`;`、`|`、`|&`、`&` 和换行。一条复合命令要免提示跑完，每个子命令都得被允许。这句解释的是拆分。`find build -name '*.o' | xargs rm` 里，管道后面那一半算不算 changelog 说的 when `xargs` runs them，原文没有分开写。未核实。

匹配之前还会剥掉一组固定的 wrapper。Wrappers 写，`timeout`、`time`、`nice`、`nohup`、`stdbuf`，加上 shell 内建的 `command`、`builtin`，以及 zsh 的 `noglob`，都会被剥掉，所以 `Bash(npm test *)` 也能对上 `timeout 30 npm test`。同一节接着写，还会剥这些前缀：

> * **Environment variable assignments**: an allow rule matches past only certain known-safe variables, so `Bash(npm test *)` matches `NODE_ENV=test npm test`. A deny or ask rule matches past any leading assignment, so `Bash(rm *)` in deny still matches `FOO=bar rm -rf tmp/`.
> * **`xargs` with no flags**: an allow rule such as `Bash(grep *)` matches `xargs grep pattern`, but not `xargs -n1 grep pattern`.

按这页今天的文字，不带旗标的 `xargs grep pattern` 会先被剥掉，再去对 `Bash(grep *)`。带旗标的 `xargs -n1 grep pattern` 留在原地，内部命令的规则覆盖不了它。

`xargs` 和 `timeout` 不一样。`timeout 30 npm test` 的真正参数已经写在这一行里。`xargs rm` 这一行里往往只有程序名，要删的路径来自标准输入，是上一条命令的输出决定的。规则若在剥掉 `xargs` 之后去匹配 `rm`，对上的是程序名，不是那张路径表。

同一页 [What a Bash rule doesn't match](https://code.claude.com/docs/en/permissions#bash-rule-limits) 把这件事说成文本边界：

> A Bash rule matches the command text Claude writes, after Claude Code splits compound commands and strips wrappers. It doesn't match the same program invoked in a different form, so a deny or ask rule covers the invocation Claude usually produces and isn't a security boundary around the program.

下一句把与文本无关的约束指到别处：

> For filesystem and network enforcement that doesn't depend on the command text, use sandboxing. To inspect the full command text with your own logic before it runs, use a PreToolUse hook.

作者的判断，不是页上的句子：以前剥掉不带旗标的 `xargs` 再匹配，等于把「允许 rm」延伸成「允许 xargs 喂给 rm 的任意路径」。2.1.347 把这些看不见的参数交回去。交互里有人可问，就询问；`claude -p` 没有人可问，就拒绝。同一节已经写 Bash 规则不是安全边界，并建议用沙箱或 PreToolUse 钩子做与命令文本无关的约束。这次收回和那两句是同一个方向：文本匹配只能管住写出来的那部分。

对照一句，不展开。[Exec wrappers and `find` actions](https://code.claude.com/docs/en/permissions#exec-wrappers-and-find-actions) 写，前缀规则如 `Bash(find *)` 不能自动批准带 `-exec`、`-delete`、`-rm`、`-fprint` 或 `-files0-from` 的 `find`，Manual mode 里会提示。`find -exec` 早就不由前缀规则自动批准。`xargs` 是这次才从 allow 规则的覆盖里收紧，而且 changelog 点名的是 `rm` 和 `sed`。

## 2.1.347 写了什么，页上还写着什么

changelog **2.1.347** Changed (breaking) 的原文是：

> Changed (breaking) Bash allow rules such as `Bash(rm *)` and `Bash(sed *)` to no longer cover those commands when `xargs` runs them: they now ask, or are refused in `claude -p`

主语是 Bash allow rules。例子是 `Bash(rm *)` 和 `Bash(sed *)`，用了 such as。范围是 when `xargs` runs them。结果是 they now ask, or are refused in `claude -p`。直接写出来的 `rm -rf build/` 不在这个 when 里。按这句的范围读，直接调用仍走「整条命令文本」那条匹配。这是按句子读，不是我在 Claude Code 里见过的放行。

张力在下一处。changelog 的例子是会改文件的 `rm` 和 `sed`。Permissions 页的例子是 `grep`，而且「`xargs` with no flags」这一条今天仍写着 `Bash(grep *)` 能匹配 `xargs grep pattern`。such as 没有把名单封死，所以不能断言所有经 `xargs` 调用的命令都不再被 allow 规则覆盖。只读命令是否同样变化，未核实。

另外几处，这次打开的页没有写：

- deny 规则和 ask 规则是否跟着变。changelog 只写了 Bash allow rules。未核实。
- `Bash(xargs *)` 或 `Bash(xargs rm *)` 这种把 xargs 写进规则的写法，能不能批准 `xargs` 运行的命令。未核实。
- auto 模式里这次 ask 是权限提示，还是交给分类器。changelog 只写了 ask。未核实。
- 带旗标的 `xargs -n1 rm`。Permissions 页今天仍写：带旗标就不按内部命令的规则匹配。breaking 那句没有把「带旗标」和「不带旗标」分开。带旗标会不会被另算成这句里的 ask 或 `claude -p` 拒绝，未核实。

```mermaid
flowchart TD
  Cmd["一条要跑的命令"] --> Via{"xargs 在运行内部命令吗"}
  Via -->|"否，文本里直接写 rm"| Direct["按命令文本匹配。Bash(rm *) 仍覆盖直接的 rm"]
  Via -->|是| Flags{"xargs 带旗标吗"}
  Flags -->|"是，例如 xargs -n1"| Flagged["Permissions 页：不按内部命令的规则匹配。会不会被 2.1.347 另算成询问或拒绝，未核实"]
  Flags -->|否| Ver{"版本至少 2.1.347 吗"}
  Ver -->|否| Old["推断：按仍在发布的 Permissions 页，不带旗标的 xargs 被剥掉，allow 规则匹配内部命令"]
  Ver -->|是| Kind{"内部命令是 changelog 点名的那一类吗"}
  Kind -->|"是，such as rm、sed"| Mode{"是 claude -p 吗"}
  Mode -->|是| Refuse["拒绝"]
  Mode -->|否| Ask["询问。auto 模式里这次询问长什么样，未核实"]
  Kind -->|"只读例子，例如 grep"| Unv["未核实。Permissions 页的 grep 例子今天仍写会匹配"]
```

## 五种写法并排

「推断」只用于 2.1.347 之前、不带旗标的那一列：依据是今天仍在发布的「`xargs` with no flags」会被剥掉再匹配。我没有在 2.1.346 上见过这个行为。2.1.347 的询问和 `claude -p` 拒绝，只落在 changelog 点名的那一类，例子是 `rm` 和 `sed`。

| 写法 | 2.1.347 之前 | 2.1.347 起，交互会话 | 2.1.347 起，`claude -p` |
| --- | --- | --- | --- |
| 直接 `rm -rf build/` | 按整条命令文本匹配，`Bash(rm *)` 覆盖这一行 | 仍按文本匹配。变化写在 when `xargs` runs them | 这句没有把直接调用改成拒绝 |
| `xargs rm`，不带旗标 | 推断：剥掉 `xargs` 再匹配，`Bash(rm *)` 能覆盖 | 询问 | 拒绝 |
| `xargs -n1 rm` | Permissions 页：带旗标，不按内部命令的规则匹配 | 这页今天仍这么写。会不会被 breaking 另算成询问，未核实 | 带旗标会不会被这句拒绝，未核实 |
| `xargs grep`，不带旗标 | 页上的例子：`Bash(grep *)` 匹配 `xargs grep pattern` | 未核实。such as 举的是 `rm` 和 `sed` | 未核实 |
| `find build -type f -exec rm {} +` | `Bash(find *)` 不能自动批准带 `-exec` 的 `find`。这是对照 | 同一节仍写 Manual mode 会提示 | 这节没写 `claude -p`。未核实 |

## 先把规则和 xargs 写在同一张纸上

升级前，把 settings 里的 Bash allow 规则列出来，再看仓库里谁在用 `xargs`。下面这份是 Permissions 页那种形状，换成 changelog 点名的两条，不是我在 Claude Code 里保存过的文件：

```json
{
  "permissions": {
    "allow": [
      "Bash(rm *)",
      "Bash(sed *)",
      "Bash(npm test *)"
    ]
  }
}
```

`Bash(rm *)` 和 `Bash(sed *)` 是 changelog 点名的那种。`Bash(npm test *)` 放在旁边，是为了把其余 Bash allow 也列进盘点。`npm` 经不经 `xargs`、会不会被这次变化覆盖，文档没写。未核实。

盘点脚本只读文本。它不调用 Claude Code，也不判断一条规则会不会放行。命中 `xargs` 只说明仓库文本里有这个词：

```bash
for f in "$HOME/.claude/settings.json" .claude/settings.json .claude/settings.local.json; do
  [ -f "$f" ] || continue
  echo "== $f"
  jq -r '.permissions.allow[]? | select(startswith("Bash("))' "$f"
done

rg -n --glob '!node_modules/**' --glob '!public/**' '\bxargs\b' .
```

Permissions 页把这三份分别写成用户设置 `~/.claude/settings.json`、项目设置 `.claude/settings.json`、本地设置 `.claude/settings.local.json`。选了 “Yes, and don't ask again”、并且批准被永久保存时，规则写进仓库根的 `.claude/settings.local.json`。仓库外或 Windows 上，本地文件不一定在仓库根，页上另有说明，这里不展开。托管设置也不在这个循环里。常和 `xargs` 一起出现、allow 里又写成 `Bash(rm *)` 或 `Bash(sed *)` 的，升级后优先看。

升级之后，在测试项目里看这类 `xargs` 调用是不是开始询问。我没有跑过这次询问。CI 里用 `claude -p` 的，changelog 写这类命令会被拒绝。提前定一件事：把命令改成不经 `xargs` 的写法、在流水线里处理这次拒绝，还是接受这次失败。约束如果与命令文本无关，同一页的建议是沙箱，或用 PreToolUse 钩子在运行前看完整命令文本。钩子怎么写，这篇不展开。

## 夹具按两页已经写出来的句子走

`python3 demos/bash-allow-xargs/run_demo.py` 在本地把这些格子走了一遍。我在 2026-12-15 08:25（Asia/Shanghai）跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0`。没有网络，没有启动 Claude Code。

2.1.347 之前、不带旗标的那一列，夹具按 Permissions 页今天仍在发布的「`xargs` with no flags」建模，不是旧版本的运行记录。只读内部命令在输出里是 `unverified`。带旗标的两格沿用 Permissions 页那条，2.1.347 前后都记成规则覆盖不了；changelog 没有单独写旗标，夹具也不把旗标改写成 ask 或拒绝。

```python
# 不是 xargs，或 xargs 带旗标，在更前面就返回了
if s["version"] < (2, 1, 347):
    return "allow-rule-matches(xargs no flags stripped; Permissions bullet)"
if s.get("inner_readonly_example"):
    return "unverified(read-only inner command; docs bullet still says matches)"
return "refused(claude -p)" if s.get("print_mode") else "ask"
```

| 夹具输入 | 输出 |
| --- | --- |
| 2.1.347，直接命令 | `allow-rule-matches(direct command)` |
| 2.1.346，不带旗标的 xargs | `allow-rule-matches(xargs no flags stripped; Permissions bullet)` |
| 2.1.347，不带旗标的 xargs | `ask` |
| 同上，并且是 `claude -p` | `refused(claude -p)` |
| 2.1.346 或 2.1.347，xargs 带旗标 | `not-covered(xargs with flags; Permissions bullet)` |
| 2.1.347，只读内部命令的例子 | `unverified(read-only inner command; docs bullet still says matches)` |

## 行里看见的是程序名，路径在标准输入里

权限规则写的是文本。真正执行的是展开之后的命令。`xargs` 把两者拉开：行里看见的是 `rm`，要删的路径在标准输入里。2.1.347 起，`Bash(rm *)` 不再替这张看不见的参数表放行。会话里会询问，`claude -p` 里会被拒绝。只读命令、deny 和 ask、带旗标的写法、管道后半截，今天这两页还对不齐。先标未核实，再决定要不要改规则或改命令。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.347](https://github.com/anthropics/claude-code/releases/tag/v2.1.347)
* [Permissions](https://code.claude.com/docs/en/permissions)
* [Wrappers](https://code.claude.com/docs/en/permissions#process-wrappers)
* [What a Bash rule doesn't match](https://code.claude.com/docs/en/permissions#bash-rule-limits)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你的 allow 列表里，有多少条 `Bash(rm *)`、`Bash(sed *)` 是准备给 `xargs` 用的？我没有在 Claude Code 里见过这次询问或拒绝。夹具按 2026-12-15 08:23（Asia/Shanghai）打开的 changelog 和 Permissions 页模拟，不探测本机 Claude Code 版本。
