---
title: "别把 PostToolUse 拿到的结果当成命令跑完的输出：2.1.349 起带 sleep 的命令转入后台后，钩子只拿到很少或没有输出"
date: 2026-12-17 10:00:00
updated: 2026-12-17 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - PostToolUse
  - 控制环
description: "不要把 PostToolUse 拿到的 tool_response 当成命令已经跑完的输出。Claude Code 2.1.349 起，带长 sleep 的命令转入后台后，钩子只拿到很少或没有输出。钩子触发了，不等于它看到了最终打印的内容。"
draft: false
---

你给团队挂了一只 `PostToolUse` 钩子，扫 Bash 输出里有没有密钥，扫到就记一条告警。某次 Claude 跑了一个「等一会儿再打印」的脚本，里面有 `sleep`。命令超时，转入后台。钩子照常触发，日志里写着 `clean`。

不要把 `PostToolUse` 拿到的结果当成命令已经跑完的输出。钩子在工具调用返回时触发，从 `tool_response` 里读这一次交回来的东西。Claude Code 2.1.349 起，带长 `sleep` 的命令不再被拦，会照常运行，并在超时或你发消息时转入后台。这类命令转入后台之后，`PostToolUse` 只拿到很少或没有输出。钩子触发了，不等于它看到了命令最终打印的内容。用它做输出审计、脱敏或记录，可能把「没看到」当成「没问题」。changelog 给的规避是 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`，代价是关掉所有后台任务。

我在 2026-12-17 08:28（Asia/Shanghai）核对了文档站 [changelog](https://code.claude.com/docs/en/changelog)（**2.1.349** 标 December 16, 2026；页首此时是 **2.1.351**，同样标 December 16, 2026）、GitHub [v2.1.349](https://github.com/anthropics/claude-code/releases/tag/v2.1.349)（`published_at` `2026-12-16T18:15:07Z`，北京时间 2026-12-17 02:15:07，`draft` 为 false，`prerelease` 为 false）、[v2.1.350](https://github.com/anthropics/claude-code/releases/tag/v2.1.350)（`2026-12-16T19:45:09Z`）、[v2.1.351](https://github.com/anthropics/claude-code/releases/tag/v2.1.351)（`2026-12-16T23:15:14Z`；这两条正文都只有 Bug fixes and reliability improvements）和前一条 [v2.1.348](https://github.com/anthropics/claude-code/releases/tag/v2.1.348)（`2026-12-15T20:07:02Z`，文档站标 December 15, 2026）。同一轮打开了 [Tools reference](https://code.claude.com/docs/en/tools-reference)、[Interactive mode](https://code.claude.com/docs/en/interactive-mode) 和 [Hooks reference](https://code.claude.com/docs/en/hooks)。没有跑过 Claude Code。夹具是本地模拟。

[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)写过事后装不了闸门：能拦的是 `PreToolUse`，`PostToolUse` 触发时工具已经跑完。[12 月 2 日](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)写过托管 `PostToolUse` 的改写：工具用不了这份 rewrite，Claude 会收到错误，要留下改写就交回这个工具自己的输出形状。今天不重写拦截，也不重写改写。只看钩子看到的结果完不完整。前几天看的是闸门看到什么。今天看控制环里事后观察这一段。

<!-- more -->

## 2.1.349 改了两件事

changelog **2.1.349** Changed 里，和这次有关的原文是两句：

> Changed commands with a long `sleep` to run instead of being blocked, now on every provider; they move to the background at their timeout, or when you send a message

> Changed `PostToolUse` hooks to get little or no output from a command with `sleep` that moves to the background; `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` avoids this but turns off all background tasks

第一句的主语是带长 `sleep` 的命令。变化是改为运行，不再被拦，而且 now on every provider。转入后台的时机是到达超时，或者你发一条消息。2.1.349 之前，这些命令在哪些 provider 上被拦、怎么被拦，changelog 只写了 now on every provider。未核实。「long」多长算 long，文档没给阈值。未核实。

第二句的主语是 `PostToolUse` hooks。对象是 a command with `sleep` that moves to the background。钩子拿到 little or no output。那个环境变量能避开这件事，同时关掉所有后台任务。不带 `sleep` 的命令转入后台时，钩子是不是也只拿到很少输出，changelog 只点名了 with `sleep`。未核实。

2.1.350 和 2.1.351 没有改写这两句。文档站上它们各只有一行：Bug fixes and reliability improvements。

## 钩子站在工具交回的那一刻

[PostToolUse](https://code.claude.com/docs/en/hooks#posttooluse) 开头是：

> Runs immediately after a tool completes successfully.

输入里同时有 `tool_input` 和 `tool_response`。页上对后者的解释是 the result it returned，精确形状依工具而定。同一页讲 `updatedToolOutput` 时写，Bash 返回对象，字段是 `stdout`、`stderr`、`interrupted`、`isImage`。这是改写要交回的形状。转入后台之后，`tool_response` 是空字符串、一段后台提示，还是别的形状，changelog 只写了 little or no output。未核实。

[Foreground commands that move to the background](https://code.claude.com/docs/en/tools-reference) 说的 result，是交回给 Claude 的工具结果。文档没有把这个 result 写成 `PostToolUse` 的 `tool_response`。交给 Claude 的结果里，超时转入会写明已经转入后台，并带上 task ID 和输出文件路径。钩子那一侧，changelog 只写了 little or no output。

那一节的两句是：

> When a foreground command reaches its timeout, Claude Code can move it to the background.

> Setting `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` or running in bare mode disables auto-backgrounding, so a command that reaches its timeout stops instead.

超时触发这次转入时，交给 Claude 的结果会写明：

> Command did not complete within its 120s timeout and was moved to the background

秒数对应当时生效的超时，后面跟着 task ID，以及输出正在写入的文件路径。交互会话里还有另一种交给 Claude 的句子：后台子代理的命令可以在超时之前、跑满 3 分钟后转入，结果里包含 `Command was moved to the background (ID: <id>) after running for 180s`。这仍是交给 Claude 的 result 怎么写。

[How backgrounding works](https://code.claude.com/docs/en/interactive-mode) 写：

> Output is written to a file and Claude can retrieve it using the Read tool

关掉后台的那句是：

> To turn off background commands, set the `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` environment variable to `1`. With it set, you also lose the `Ctrl+B` shortcut and other background features, such as running skills in the background.

三个时刻因此是分开的。命令开始跑。工具调用把这一次的结果交回来，`PostToolUse` 站在这里。后台进程之后结束，输出在文件里。Tools reference 还写，`TaskOutput` 已在 v2.1.277 移除，Claude 用 Read 去读那个文件。钩子触发，只说明第二个时刻到了。

changelog 里的 when you send a message，和交互模式里的按键没有互相引用。交互模式写，按下 `Ctrl+Enter` 时，还能转入后台的 shell 命令会转走，Claude 在同一轮里读你的消息。用 `Enter` 排队的消息，要等当前这些工具调用结束。这两句是不是 changelog 说的那一种「发消息」，页上没有对上。未核实。用户发消息导致转入后台时，钩子拿到的和超时那一支是不是一样，也未核实。超时那句提示文案，工具参考只写在 timeout triggers the move 下面。

作者的判断，不是页上的句子：事后钩子观察的是「这次工具调用交回来的东西」，不是「这个进程最终的输出」。命令转入后台之后，这两件事分开了。真正的输出按文档写进文件，Claude 之后可以去读。控制环里的观察点要知道自己站在哪一刻。更稳的做法是让钩子把「输出不完整，或命令已转入后台」记成未检查，之后再从输出文件或任务结果补查。为了让钩子当场看到全文而关掉全部后台，代价写在环境变量那一句里。后台任务结束时，有没有任何钩子事件能看到最终输出，文档没写。未核实。`-p`、Agent SDK、子代理里是不是同一条，changelog 这两句没有点名。未核实。

## 三条路，钩子看到的不一样

```mermaid
flowchart TD
  Cmd["Bash 命令"] --> Sleep{"含长 sleep"}
  Sleep -->|"否，并且在前台跑完"| Full["PostToolUse 拿到这次交回的完整输出"]
  Sleep -->|"是。2.1.349 起照常运行"| When{"超时，或用户发消息"}
  When --> Bg["转入后台"]
  Bg --> Little["PostToolUse 拿到 little or no output"]
  Little --> File["最终输出写进文件"]
  Cmd --> Off["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1"]
  Off --> Stop["超时即停"]
  Stop --> All["所有后台任务关闭，包括 Ctrl+B 和后台 skills"]
```

图上「前台跑完」是对照。不带 `sleep` 的命令也会转入后台：工具参考写的是前台命令到达超时就可以转。那种转入之后 `PostToolUse` 拿到多少，changelog 没写，图上不画成已经核实。

| 这次命令 | 工具交回时钩子可能看到什么 | 命令最终的输出在哪 |
| --- | --- | --- |
| 前台跑完 | 这次交回的结果。参考页里 Bash 的对象含 `stdout`、`stderr`、`interrupted`、`isImage` | 就在这次交回的输出里 |
| 带 `sleep`，超时后转入后台 | changelog：little or no output。交给 Claude 的结果会写明已转入后台、task ID 和输出文件路径。文档没有把这个 result 写成 `tool_response` | 文档写在文件里，Claude 可以用 Read 读。`tool_response` 是空、是那段提示，还是别的形状：未核实 |
| 带 `sleep`，用户发消息后转入后台 | changelog 把这种转入和超时写在同一句，没有单独写钩子看到什么 | 转入后台之后，输出仍按「写进文件」理解。和超时那一支钩子拿到的是否一样：未核实 |
| 设了 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` 之后超时 | 自动转入后台关掉，命令在超时处停下。changelog 说这样可以避开 little or no output | 没有「转入后台后的那个输出文件」这条路。停下时已经打出的内容会不会整段交回：未核实 |

## 空输出记成未检查

匹配 Bash 的注册，形状来自 Hooks reference 的 `PostToolUse` 例子，matcher 换成 `Bash`。这不是从一次真实会话里导出的 settings：

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 /path/to/audit_bash_output.py"
          }
        ]
      }
    ]
  }
}
```

脚本从 stdin 读 JSON。交回来的不是带 `stdout` 字符串的对象，或者 `stdout` 为空，或者文字里有 `moved to the background`，就记 `unchecked`。路径只在这段文字里真的出现时才留得下。文档没有给一个名叫输出路径的 `tool_response` 字段。其余情况再扫 `stdout`。结论写到审计日志。stdout 不打一份自造的 JSON：参考页写，exit 0 但 JSON 对不上 schema 时，这次会变成非阻塞错误，字段也不会按你的意思生效。

```python
#!/usr/bin/env python3
"""把空输出或后台提示记成 unchecked，不当成 clean。"""
import json
import re
import sys

MOVED = re.compile(r"moved to the background")
SECRET = re.compile(r"(?i)(api[_-]?key|password|token)\s*[:=]\s*\S+")


def classify(tool_response):
    if not isinstance(tool_response, dict):
        return "unchecked", ""
    out = tool_response.get("stdout", "")
    if not isinstance(out, str) or out.strip() == "" or MOVED.search(out):
        notice = out.strip() if isinstance(out, str) else ""
        return "unchecked", notice
    if SECRET.search(out):
        return "flag", ""
    return "clean", ""


def main():
    payload = json.load(sys.stdin)
    status, notice = classify(payload.get("tool_response"))
    line = json.dumps({"status": status, "notice": notice}, ensure_ascii=False)
    with open("/tmp/bash-audit.log", "a", encoding="utf-8") as log:
        log.write(line + "\n")


if __name__ == "__main__":
    main()
```

`/tmp/bash-audit.log` 是示意路径。`unchecked` 的 `notice` 在文字里带了文件路径时，留的就是那段提示，供之后去读文件。用 `updatedToolOutput` 做脱敏的钩子，改的也只是这一次交回的结果。文件里后来写上的内容，不经过这次改写。形状要对，[12 月 2 日](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)已经写过，这里不重复。

这只脚本不负责拦住命令。[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)写过，事后的 exit 2 撤不回已经跑过的命令。命令转入后台时，进程还在跑，密钥可能写在后面的文件里。

## 升级之后先改判定

- 升到 2.1.349 之后，把现有 `PostToolUse` 审计和脱敏钩子过一遍。空的 `stdout` 如果被记成通过，这条规则在转入后台之后会漏。
- 空输出，或文字里出现 `moved to the background`，记成未检查，不记成通过。
- 需要完整输出时，再读后台任务的输出文件。交给 Claude 的结果里，超时转入会带上这个路径。钩子当时有没有拿到同一段文字，未核实，所以「未检查」要留到补查做完。
- 不要为了这件事把 `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` 设成 `1`。changelog、工具参考和交互模式写的是同一笔代价：所有后台任务关掉，`Ctrl+B` 没有了，后台 skills 也没有了。bare mode 同样关掉自动转入后台。
- 用 `updatedToolOutput` 脱敏时，记住它只能换掉这一次交回的结果。

## 夹具把「没扫到」和「没看到」拆开

`python3 demos/posttooluse-background-sleep/run_demo.py` 在本地把这两种判定走了一遍。我在 2026-12-17 08:32（Asia/Shanghai）跑过这条命令。四条样例都是 `ok`，下一行是 `ok   later read of output file: flag`，stdout 最后一行是 `result=pass`。没有网络，没有启动 Claude Code。

样例输入按文档描述构造，不是真实会话抓到的 `tool_response`。`backgrounded` 是夹具加的示意字段，不是文档字段。changelog 只写 little or no output，夹具因此把空的 `stdout`，或只有 `moved to the background` 提示的 `stdout`，都当成「还不是命令真正的输出」。提示里的文件路径是夹具按「后面跟着 task ID 和路径」补的示意句子，不是文档逐字印出的后半句。

`naive_audit` 在 `stdout` 里没扫到密钥就报 `clean`。空输出因此变成 `clean`。`careful_audit` 在 `backgrounded` 为真、`stdout` 为空，或只有那段提示时，报 `unknown`。最后一步再读夹具里的输出文件，里面有 `TOKEN=abc123`，扫到 `flag`。那是事后补查，不是钩子当场看到的。

```python
def careful_audit(tool_response: dict) -> str:
    """Same scan, but refuses to call it clean when the command went to the background."""
    out = tool_response.get("stdout", "")
    if tool_response.get("backgrounded") or MOVED.search(out) or out.strip() == "":
        return "unknown(backgrounded or empty: check the output file later)"
    return "flag" if SECRET.search(out) else "clean"
```

| 夹具 | `naive_audit` | `careful_audit` |
| --- | --- | --- |
| 前台跑完，输出里有密钥 | `flag` | `flag` |
| 前台跑完，输出干净 | `clean` | `clean` |
| `sleep` 转入后台，`stdout` 为空 | `clean` | `unknown` |
| `sleep` 转入后台，`stdout` 只有后台提示 | `clean` | `unknown` |
| 之后再读输出文件 | 结果是 `flag` | 这一步只扫文件，不调用两只函数 |

后台任务结束时会不会再来一次 `PostToolUse`，文档没写。夹具不编第二次事件。

## 交回的那一刻，还不是结束

事后钩子看到的是工具交回的那一刻。命令转入后台之后，那一刻不等于进程结束，也不等于输出已经到齐。审计和脱敏先问这次交回的是不是完整输出。不完整就记未检查，等输出文件或任务结果再补。观察点要站在自己的那一刻上。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.349](https://github.com/anthropics/claude-code/releases/tag/v2.1.349)
* [Foreground commands that move to the background](https://code.claude.com/docs/en/tools-reference)
* [How backgrounding works](https://code.claude.com/docs/en/interactive-mode)
* [PostToolUse](https://code.claude.com/docs/en/hooks#posttooluse)
* [别在事后装闸门](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)

## 讨论

你的 `PostToolUse` 审计在 `stdout` 为空时记的是通过，还是未检查？我没有在 Claude Code 里跑过带 `sleep` 的命令，也没有抓到真实的 `tool_response`。夹具按 2026-12-17 08:28（Asia/Shanghai）打开的 changelog 和官方页模拟。
