---
title: "别把 UserPromptSubmit 看到的 prompt 当成这一轮的全部输入：2.1.348 起钩子多了 attachments，但 @ 引用的文件不在里面"
date: 2026-12-16 10:00:00
updated: 2026-12-16 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - UserPromptSubmit
  - 安全
  - 控制环
description: "UserPromptSubmit 以前拿到的是 prompt 文本。随提示发送的图片和文档不在这段文本里。2.1.348 起钩子多了 attachments，但 @ 引用的文件不在里面。入口闸看得见一条路，不等于看得见这一轮的全部输入。"
draft: false
---

你给团队写了一只 `UserPromptSubmit` 钩子，扫 `prompt` 里有没有密钥，有就拦。同事把一张配置截图贴进对话，文字只写「帮我看看这个报错」。钩子放行了。截图里的 `api_key` 已经在这一轮里，`prompt` 这段文本里没有。

`prompt` 只是这一轮输入的一部分。Claude Code 2.1.348 起，`UserPromptSubmit` 的输入多了 `attachments`，列出随提示发送的图片和文档。用 `@` 按路径引用的文件不在这个数组里。只检查 `prompt` 的钩子，对截图和文档是看不见的。看见了 `attachments`，也不等于看见了这一轮交给模型的所有文件。

我在 2026-12-16 08:30 前后（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.348`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 15, 2026）、[v2.1.348](https://github.com/anthropics/claude-code/releases/tag/v2.1.348) 和 [Hooks reference](https://code.claude.com/docs/en/hooks) 的 UserPromptSubmit input。GitHub API 里这条 release 的 `published_at` 是 `2026-12-15T20:07:02Z`，北京时间 2026-12-16 04:07:02，不是 draft，也不是 prerelease。同一条的 `created_at` 是 `2026-12-15T20:06:24Z`。前一条 v2.1.347 的 `published_at` 是 `2026-12-14T19:55:28Z`。没有跑过 Claude Code。夹具是本地模拟。

[11 月 8 日](https://cfireworks.github.io/2026/11/08/2026-11-08-userpromptsubmit-vs-sessionstart/)写过：入口闸是 `UserPromptSubmit`，拦的是这一轮提示。能不能拦、`additionalContext` 放哪，那篇已经写过，这里不重写。[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱命令默认读不到哪些登录。今天回到入口闸，只看它的输入范围。

<!-- more -->

## 三条路进这一轮

changelog **2.1.348** Added 的原文是：

> Added `attachments` to the input of `UserPromptSubmit` hooks: the images and documents sent with the prompt, with a file path for each image

[UserPromptSubmit input](https://code.claude.com/docs/en/hooks#userpromptsubmit-input) 写得更谨慎：

> On v2.1.348 or later, they receive an `attachments` array for images and documents sent with the prompt. Each entry has a `type` of `image` or `document`, and can have a `media_type` and a saved image's `file_path`. Files referenced by path, such as with `@`, aren't listed.

changelog 写 with a file path for each image。Hooks 页写 can have：可以有 `media_type`，也可以有保存下来的图片的 `file_path`。以 Hooks 页为准，正文说「可以带 `file_path`」。

同一小节还有一句，正好对照文本和附件：

> Pasted content that collapsed to a `[Pasted text #N]` placeholder arrives expanded in place.

粘贴被收成占位符的长文本，到钩子这里是展开后的正文，所以在 `prompt` 里看得到。图片和文档不走这条。它们走 `attachments`。

这一轮进上下文，至少有三条路：

1. 键入或粘贴的文本，进 `prompt`。
2. 随提示发送的图片和文档。2.1.348 起进 `attachments`。更早的版本，按页上 On v2.1.348 or later 推断，钩子没有这个数组。别的字段里有没有附件，页上没写。未核实。
3. 按路径引用的文件，例如 `@`。文档写明不列进 `attachments`。路径字样还在 `prompt` 里，文件内容不在钩子输入里。

作者的判断，不是页上的句子：入口闸的检查范围取决于它能看到什么。2.1.348 让钩子看到了第二条。第三条仍要靠读 `prompt` 里的 `@` 自己去解析，或者在文件读取那一侧再设一道，例如 [11 月 5 日](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)写过的 `PreToolUse` 检查 Read。把入口钩子当成唯一的内容检查点，本身就有盲区。

同一页写，`UserPromptSubmit` 不只在你键入的提示上触发，也会在定时任务、后台子代理回报、别的会话发来的消息上触发。这些来源会不会带 `attachments`，文档没写。未核实。

## 字段只保证 type

每项有 `type`，取值 `image` 或 `document`。可以有 `media_type`。可以有保存下来的图片的 `file_path`。文档把 `file_path` 写在 saved image 上。`document` 会不会带 `file_path`，这句没说。未核实。

同一小节的输入例子只有 `prompt`，没有 `attachments`。没附件时，这个字段是空数组，还是干脆不出现，例子和正文都没写。未核实。文件放在哪里、保留多久、钩子有没有权限读，也没写。未核实。

`claude -p` 传入的图片或文件、IDE 里拖进去的文件，算不算 sent with the prompt、会不会出现在 `attachments` 里，文档没写。未核实。

钩子拿到的是保存下来的图片路径。图片里的文字要钩子自己识别。文档条目即使列出来，看了附件也不等于理解了附件。这是判断：路径不是内容，列出类型也不是读懂。

```mermaid
flowchart TD
  Sub["用户提交这一轮"] --> Text["键入或粘贴的文本"]
  Sub --> Att["随提示发送的图片和文档"]
  Sub --> At["按路径引用，例如 @file"]
  Text --> Prompt["进 prompt。粘贴的长文本在这里展开"]
  Att --> Ver{"版本至少 2.1.348 吗"}
  Ver -->|是| Arr["进 attachments。可以有 media_type，图片可以有 file_path"]
  Ver -->|否| Blind["按 On v2.1.348 or later 推断：钩子没有这个数组"]
  At --> Not["不进 attachments"]
  Not --> Else["钩子自己解析 prompt 里的 @，或在 Read 一侧再查"]
```

## 五样东西，分别落在哪

| 这一轮里的东西 | 2.1.348 之前 | 2.1.348 起 | 备注 |
| --- | --- | --- | --- |
| 键入的文本 | `prompt` | `prompt` | 输入小节一直有这个字段 |
| 粘贴的长文本 | `prompt`，占位符在这里展开 | 同左 | 原句是 arrives expanded in place |
| 粘贴的截图 | 推断钩子看不到。依据是 On v2.1.348 or later | `attachments`，`type` 为 `image`，可以有 `media_type` 和 `file_path` | 有没有路径，页上写 can have。图里的字要钩子自己认 |
| 附上的 PDF | 同样只是推断 | `attachments`，`type` 为 `document`，可以有 `media_type` | `file_path` 只写在 saved image 上。文档带不带路径，未核实 |
| `@file` 引用 | 路径字样在 `prompt` 里，内容不在钩子输入里 | 同左。不进 `attachments` | 原句 aren't listed |

「2.1.348 之前看不到附件」是从 On v2.1.348 or later 推出来的，不是我在旧版本里抓到的输入。`claude -p` 和 IDE 拖入算不算表里的「粘贴」或「附上」，未核实，表里不把它们算进去。

## 文本、附件、@ 要分开查

注册形状跟 Hooks 页的 command 钩子一样。`UserPromptSubmit` 没有 matcher，11 月 8 日写过，这里不写 matcher。下面这份我没有在 Claude Code 里保存过：

```json
{
  "hooks": {
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 ${CLAUDE_PROJECT_DIR}/.claude/hooks/check_prompt.py"
          }
        ]
      }
    ]
  }
}
```

脚本从 stdin 读 JSON。密钥写在 `prompt` 里就拦。`attachments` 用 `.get`，旧输入没有这个字段也不会崩。有 `file_path` 才读文件。没有路径，或者读失败，记成未检查，用 `{"decision": "block", "reason": "..."}` 停住，不当成干净。这是我的选择，不是文档规定的退出。`document` 经常没有路径的话，这条会把这类附件都拦住，要等字段核实后再决定收不收紧。图片的 `file_path` 指向保存下来的图片，文字要钩子自己做 OCR。下面按文本读，是因为夹具用 OCR 之后的文本文件代替图片，不代表钩子能直接读懂像素。

```python
#!/usr/bin/env python3
import json
import re
import sys

SECRET = re.compile(r"(?i)(api[_-]?key|password|token)\s*[:=]\s*\S+")


def block(reason: str) -> None:
    json.dump({"decision": "block", "reason": reason}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


def main() -> int:
    raw = json.load(sys.stdin)
    prompt = raw.get("prompt") or ""
    if SECRET.search(prompt):
        block("prompt 文本里有密钥")
        return 0
    # 字段不在：旧版本是预期。2.1.348 上没附件时是空数组还是不出现，未核实。
    # 「不在」不能解释成「这一轮没有附件」。
    for entry in raw.get("attachments") or []:
        path = entry.get("file_path")
        kind = entry.get("type") or "attachment"
        if not path:
            block(f"{kind} 没有 file_path，标为未检查")
            return 0
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                body = f.read()
        except OSError:
            block(f"{kind} 的 file_path 读失败，标为未检查")
            return 0
        # 图片要先 OCR。这里读的是文本，对应夹具里「OCR 之后的文字」。
        if SECRET.search(body):
            block(f"{kind} 的内容里有密钥")
            return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

这份脚本到这里就返回了。`@` 引用它没有打开。从 `prompt` 里把路径字样找出来，是钩子自己的解析，不是文档定义的语法：

```python
AT_REF = re.compile(r"(?<!\S)@(\S+)")


def at_paths(prompt: str) -> list[str]:
    """找出 @ 后面的路径字样。找到字样不等于读到文件。"""
    return AT_REF.findall(prompt)
```

找到 `@shot.txt`，文件内容仍要另读，或者等模型去 Read 时在 `PreToolUse` 上再查。读得到读不到，还要看谁在读。12 月 10 日写过，沙箱命令和 Read 工具不是同一层。钩子进程能不能打开 `attachments` 里的路径，文档没写。未核实。读失败同样要标未检查。

## 先问钩子看得见哪几条路

升到 2.1.348 以后，先看现有的 `UserPromptSubmit` 是不是只读 `prompt`。只读文本的那只，截图和 PDF 仍会放行。

要检查附件内容，就读 `attachments`。没有 `file_path` 的条目标成未检查。`document` 带不带路径还没核实，先别把缺路径当成这份 PDF 是干净的。

`@` 另做。要么解析 `prompt` 里的路径再自己打开，要么在文件读取那一侧加检查。入口闸这一处包不住。

旧版本的输入可能没有 `attachments`。脚本要兼容字段不在。兼容的意思是不崩，不是把「字段不在」理解成「没有附件」。

## 夹具只模拟文档点了名的字段

`python3 demos/userpromptsubmit-attachments/run_demo.py` 在本地走了四格。我在 2026-12-16 跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0`。不联网，不运行 Claude Code。样例输入按文档点名的字段构造，不是从真实会话抓下来的。截图内容用一个文本文件代替，代表图片已经被 OCR 成文字。

| 夹具 | 只看 prompt | 再看附件 |
| --- | --- | --- |
| 密钥写在提示文本里 | `block` | `block` |
| 2.1.347 发了截图 | `allow` | `allow`。输入里没有 `attachments` |
| 2.1.348 发了截图 | `allow` | `block(image content)` |
| 2.1.348 用 `@shot.txt` | `allow` | `allow`。按路径引用的文件不列进数组 |

## 看得见一条路，不等于看得见所有路

入口闸能拦住什么，先取决于它看得见什么。文本在 `prompt` 里。随提示发送的图片和文档，2.1.348 起可以在 `attachments` 里看见一条名单，图片可以带保存路径。`@` 引用的文件不在这份名单里。看见第二条，补上的是一条旁路，不是这一轮交给模型的全部文件。

## 扩展阅读

* [Hooks reference](https://code.claude.com/docs/en/hooks)
* [UserPromptSubmit input](https://code.claude.com/docs/en/hooks#userpromptsubmit-input)
* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.348](https://github.com/anthropics/claude-code/releases/tag/v2.1.348)
* [别把入口闸挂在会话开头](https://cfireworks.github.io/2026/11/08/2026-11-08-userpromptsubmit-vs-sessionstart/)
* [别把 PermissionRequest 当成 PreToolUse](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你的 `UserPromptSubmit` 现在只扫 `prompt`，还是已经读了 `attachments`？没有 `file_path` 的那一项，你标成未检查，还是当成干净放行了？`@` 引用是在入口解析，还是留到 Read 那一侧？我没有跑过 Claude Code。没附件时字段在不在、`document` 带不带路径、钩子能不能读那条路径，都按 2026-12-16 08:30 前后打开的页留在未核实里。
