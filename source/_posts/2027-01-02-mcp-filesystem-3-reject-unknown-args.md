---
title: "别把写错的参数当成会被忽略：MCP Filesystem 3.0 开始拒绝未声明参数"
date: 2027-01-02 09:00:00
updated: 2027-01-02 09:00:00
categories:
  - AI Agent
tags:
  - MCP
  - 沙箱
  - 安全
  - 工程实践
description: "静默忽略未知参数或未知选项，会让「我以为开了 dry run / 只读」和实际行为相反。MCP Filesystem 3.0 把这类配置错误改成失败关闭：宁可拒绝调用或不启动，也不要带着错误假设继续写文件。升级时先核对参数名和启动参数。"
draft: false
---

团队规则写着：改文件前先 `edit_file`，带上 `dry_run: true`，把 diff 给人看。模型照做了，回复里也是一份预览 diff。你点开文件，内容已经从 `hello` 变成了 `bye`。另一边，启动命令里把只读开关写成了 `--readonly`，客户端照常连上，`write_file` 也照常成功。两边都以为自己开了保护，实际都在写盘。

别把写错的参数当成会被忽略。`@modelcontextprotocol/server-filesystem` 3.0.0 起，每个工具拒绝它没有声明的参数；服务器遇到不认识的启动选项也不再启动。静默丢掉未知键、跳过拼错的开关，会让「我以为开了 dry run / 只读」和真实行为正好相反。3.0 把这类配置错误改成失败关闭：宁可拒绝调用或不启动，也不要带着错误假设继续写文件。

我在 2027-01-02（Asia/Shanghai）核对了 [MCP Servers v2.11.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.11.0)。GitHub API 给出的 `published_at` 是 `2027-01-01T21:21:39Z`，即北京时间 2027-01-02 05:21:39，`draft` 与 `prerelease` 都是 false。同一轮打开了 [#6045](https://github.com/modelcontextprotocol/servers/issues/6045)、[PR #6058](https://github.com/modelcontextprotocol/servers/pull/6058)、[#6068](https://github.com/modelcontextprotocol/servers/issues/6068)、[PR #6069](https://github.com/modelcontextprotocol/servers/pull/6069)，以及 tag `v2.11.0` 上的 [filesystem README](https://raw.githubusercontent.com/modelcontextprotocol/servers/v2.11.0/src/filesystem/README.md)。npm 页显示 `@modelcontextprotocol/server-filesystem` 当前版本是 `3.0.0`，发布时间 `2027-01-01T21:25:05.244Z`。没有在本机安装或启动这个 server，也没有对真实 MCP 会话发过 `edit_file`。下文按已核对原文整理；夹具只在本地模拟「丢掉未知键」和「严格拒绝未知键」两种校验，没有连到 Filesystem Server。

[12 月 26 日](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)写过 MCP Servers 2.10.0：工具报错也能漏 Token，Filesystem 还要扛住权限沙箱、符号链接和 4 MiB 读取上限。今天不重讲那四条。今天看的是另一层：参数名和启动开关写错时，服务器是假装没看见，还是当场停下来。

<!-- more -->

## 预览开关一旦被丢掉，安全步骤就变成了写文件

[#6045](https://github.com/modelcontextprotocol/servers/issues/6045) 把现场写得很具体。`edit_file` 认的是 `dryRun`。调用若写成 `dry_run: true`，到 2.6.0 为止，这个键会被丢掉，`dryRun` 落到默认值 `false`，文件被真的改掉。更麻烦的是回复：issue 记录里，正确预览和这次误写返回的是同一份 diff。审批的人看见 diff，会以为文件还没动。

根因也不绕。issue 指向当时的 `src/filesystem/server.ts`：18 个工具的输入 schema 用 `z.object()` 构建，Zod 会丢掉它不认识的键。`dryRun` 没到处理函数，默认值接手。当时公开的 `edit_file` schema 也没有 `additionalProperties: false`，客户端按 schema 检查参数时，同样拦不住这个错名。

作者的判断：这不是「模型偶尔拼错一个字段」这么轻。README 把 dry run 写成最佳实践：`Always use dryRun first to preview changes before applying them`。安全步骤依赖一个布尔开关。开关名写错之后，步骤还在走，保护已经没了。提示词、客户端封装、别的语言习惯里的 `dry_run`，都会把这条路走通。issue 还记了一笔：把错误拼写写进提示后，有的模型会原样抄过去。

同一类失败也会落到别的工具上。issue 写明，其他工具同样丢掉未声明参数。`write_file` 若带上 `dryRun: true`，文件照写。调用方以为自己加了一道预览，服务器根本没有这个参数。

## 两条破坏性变更，改的是同一种失败方式

[v2.11.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.11.0) 把 Filesystem 升到 `3.0.0`，破坏性变更就两条。

第一条来自 [PR #6058](https://github.com/modelcontextprotocol/servers/pull/6058)，关闭 [#6045](https://github.com/modelcontextprotocol/servers/issues/6045)。每个工具在读写之前，拒绝它没有声明的参数。错误会点名这个参数，并列出该工具接受的名字，例如 `Unrecognized argument "dry_run" (accepted: path, edits, dryRun)`。拼错的名字不会被猜成正确名字。`edits` 数组里的每一项同样严格，错误会指出是第几条 edit，例如 `edits.1: Unrecognized argument "replaceAll" (accepted: oldText, newText)`。`tools/list` 里，每个输入 schema 以及 `edits` 的条目 schema 都带上 `additionalProperties: false`。输出 schema 没改。

PR 还补了一处和主线相关的结果标记。`edit_file` 的返回现在先有一行，说明文件改了没有：`Applied: …` 或 `Dry run: …`。以前预览和真改返回同一段 diff，只看结果分不清。调用方若不传 `dryRun`，这一点仍然成立，所以这行标记是给「名字写对了」之后用的。

第二条来自 [PR #6069](https://github.com/modelcontextprotocol/servers/pull/6069)，关闭 [#6068](https://github.com/modelcontextprotocol/servers/issues/6068)。服务器把不认识、又以短横线开头的参数，当成允许目录。目录不存在时，旧行为是往 stderr 打一行警告并跳过，然后照常启动。MCP 客户端通常不把这行警告给人看。于是 `--readonly`、`--read-only=true` 这类写法，会让本该只读的进程以可写方式起来。[#6068](https://github.com/modelcontextprotocol/servers/issues/6068) 的对照表写得很清楚：`--read-only /ws` 会按文档拒绝写入；`--readonly /ws` 会把文件覆盖掉。

3.0 的处理是：不认识的选项直接让服务器起不来，错误里点名这个选项。单短横线（`-read-only`）和文字处理软件替换出来的长破折号，也按同样方式拒绝。`--read-only-dir=<path>` 现在可用，和原本就接受的 `--transport=<name>` 对齐。目录名若以短横线开头，要放在 `--` 之后，或写成 `./--name` 这样的路径。tag 上的 README 把这件事写进了启动说明。

```mermaid
flowchart TD
  Start["启动 Filesystem Server"] --> Opt{"启动参数是否都是已声明选项或目录"}
  Opt -->|否| RefuseStart["拒绝启动，点名未知选项"]
  Opt -->|是| Serve["按 --read-only / --read-only-dir 提供工具"]
  Serve --> Call["客户端调用某个工具"]
  Call --> Args{"参数名是否都在该工具 schema 里"}
  Args -->|否| RefuseCall["拒绝调用，列出接受的名字，文件不动"]
  Args -->|是| Run["按声明参数执行"]
  Run --> Dry{"edit_file 且 dryRun 为 true"}
  Dry -->|是| Preview["返回 Dry run 与 diff，文件不动"]
  Dry -->|否| Write["按工具语义读写"]
```

图按 2027-01-02 核对的发布说明、两条 PR 和 `v2.11.0` README 画。左边是启动闸，右边是调用闸。两道闸都改成失败关闭：未知输入不再被翻译成「当没看见，继续干活」。

## 升级前静默忽略，3.0 改成拒绝

下面这张表只比较已核对文档和 PR 里写明的行为。没有对 2.6.0 和 3.0.0 做过对照实测。

| 场景 | 到 2.6.0 为止 | 3.0.0 起 | 升级时要核对什么 |
| --- | --- | --- | --- |
| `edit_file` 写成 `dry_run: true` | 未知键被丢掉，`dryRun` 取默认 `false`，文件被改；回复仍是一份 diff | 调用被拒绝，错误列出 `path, edits, dryRun`；文件保持原样 | 提示词、封装代码、客户端示例里的预览字段必须写成 `dryRun` |
| 其他工具带上未声明参数，例如 `write_file` 带 `dryRun` | 多余参数被忽略，写入照常发生 | 调用被拒绝，并列出该工具接受的名字 | 旧客户端若习惯塞额外字段，先停掉这些字段 |
| `edits` 里某一项多了未声明键 | 该项里的未知键同样可能被丢掉 | 拒绝，并指出是第几条 edit | 生成 `edits` 的代码不要自造 `replaceAll` 一类字段 |
| 启动写成 `--readonly` | 警告后跳过，服务器以可写方式启动 | 服务器不启动，错误点名 `--readonly` | 只读开关的文档写法是 `--read-only` |
| 启动写成 `--read-only=true` | issue 记录为文件仍可被覆盖 | 按未知选项处理，不启动 | 布尔开关不要自行加 `=true` |
| 目录名以短横线开头 | 容易被当成选项 | 放到 `--` 之后，或写成 `./--name` | 启动脚本里给这类目录换写法 |
| 正确的 `dryRun: true` | 预览，文件不动；回复与误写时的 diff 难以区分 | 预览仍可用；结果先标明 `Dry run: …` | 审批步骤改看这行标记，不要只看有没有 diff |

作者的判断：旧行为把「多出来的输入」理解成噪声。对日志字段、实验性扩展，这种宽容有时说得通。对 `dryRun` 和 `--read-only` 这种改变副作用的开关，宽容会把保护关掉。失败关闭的代价是旧调用会突然报错。这个报错比一份看起来像预览的真 diff 便宜。

## 错误里列出接受的名字，是为了挡住第二次误调用

[PR #6058](https://github.com/modelcontextprotocol/servers/pull/6058) 写了一条容易被忽略的细节：错误若只说 `dry_run` 不对，模型常常会去掉这个字段再试一次，于是真的改文件。所以错误要列出接受的名字。issue 里也记了同一件事：只报错名时，后续重试仍可能变成无预览写入；列出名字后，重试会改用 `dryRun`。

作者的判断：拒绝未知参数，只完成了第一下刹车。模型看见 `isError` 之后怎么重试，决定文件还在不在。Harness 若把工具错误摘要成「调用失败，请重试」，等于把刚立住的闸又拆了。正确的重试是改参数名，再走一遍预览，然后等人批准。

`_meta` 和 progress token 放在 `arguments` 旁边时，PR 写明它们不会被当成工具参数。校验发生在 SDK 按输入 schema 检查 `arguments` 的阶段，处理函数还没开始读文件。有一个例外：名为 `__proto__` 的参数会被 SDK 在校验前拿掉，服务器看不见它。这条例外写在 PR 里，我没有在本机复现。

## 同版本还有几处收口，服务的是同一条主线

Filesystem 3.0 还修了别的行为，这里只在它们能说明「输入必须按声明理解」时提一句。[PR #6036](https://github.com/modelcontextprotocol/servers/pull/6036) 给 `read_media_file` 加上 3.5 MiB 上限，给 `file://` 资源加上 7 MiB 上限，避免超大结果把 stdio 会话撑断。[PR #6057](https://github.com/modelcontextprotocol/servers/pull/6057) 让不含 `*` 的 `excludePatterns` 按字面名字匹配，`[id]` 不再被当成字符组。[PR #6063](https://github.com/modelcontextprotocol/servers/pull/6063) 让 `search_files` 里以 `#` 或 `!` 开头的 pattern 按文件名匹配。这些改动会让一部分旧写法得到不同结果，但主线仍是：调用方写下的名字，必须就是服务器执行的名字。

同一次发布里，`mcp-server-git` 升到 `2027.1.1`。[GHSA-767g-jfjh-q6cm](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-767g-jfjh-q6cm) 补的是 12 月 26 日写过的那条错误脱敏：Git 自己拼出来的 remote-helper 地址里若还有凭据，失败输出仍可能把它送回模型。`mcp-server-fetch` 也升到 `2027.1.1`。[GHSA-787h-3pcj-2q7j](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-787h-3pcj-2q7j) 处理 Windows 路径写法绕过 `robots.txt`；[PR #6054](https://github.com/modelcontextprotocol/servers/pull/6054) 让非 `http` / `https` 的 URL 提前拒绝。PyPI 上这两个包的 `2027.1.1` 页面都能打开。它们和今天的参数闸不是同一件事，升级时分开验收即可。

## 先在本地把「丢掉未知键」和「拒绝未知键」分开

下面这段不启动 MCP Server，也不依赖 `@modelcontextprotocol/server-filesystem`。它只模拟两种输入校验：旧的「丢掉未声明键，缺省当 false」，以及 3.0 的「未声明键直接失败，并列出接受的名字」。把它存成 `filesystem_arg_gate.py` 后执行 `python3 filesystem_arg_gate.py`。只依赖 Python 3 标准库。

```python
from __future__ import annotations

EDIT_FILE_ARGS = ("path", "edits", "dryRun")
EDIT_ITEM_ARGS = ("oldText", "newText")


def drop_unknown(payload: dict, accepted: tuple[str, ...]) -> dict:
    """模拟到 2.6.0 为止的行为：未声明键被丢掉。"""
    return {key: payload[key] for key in accepted if key in payload}


def refuse_unknown(payload: dict, accepted: tuple[str, ...], where: str) -> dict:
    """模拟 3.0：未声明键直接失败，并列出接受的名字。"""
    unknown = [key for key in payload if key not in accepted]
    if unknown:
        names = ", ".join(unknown)
        allowed = ", ".join(accepted) if accepted else "none"
        raise ValueError(
            f'{where}: Unrecognized argument "{names}" (accepted: {allowed})'
        )
    missing = [key for key in accepted if key not in payload and key != "dryRun"]
    if missing:
        raise ValueError(f"{where}: missing {', '.join(missing)}")
    result = dict(payload)
    result.setdefault("dryRun", False)
    return result


def preview_or_write(args: dict, content: str) -> tuple[str, str]:
    dry_run = bool(args.get("dryRun", False))
    edit = args["edits"][0]
    updated = content.replace(edit["oldText"], edit["newText"], 1)
    if dry_run:
        return content, "Dry run: the file was not changed."
    return updated, "Applied: the file was changed."


def main() -> None:
    misspelled = {
        "path": "note.txt",
        "edits": [{"oldText": "hello", "newText": "bye"}],
        "dry_run": True,
    }

    old_args = drop_unknown(misspelled, EDIT_FILE_ARGS)
    old_file, old_mark = preview_or_write(old_args, "hello")
    assert old_file == "bye"
    assert old_mark.startswith("Applied:")

    try:
        refuse_unknown(misspelled, EDIT_FILE_ARGS, "edit_file")
        raise AssertionError("3.0 应当拒绝 dry_run")
    except ValueError as exc:
        assert 'Unrecognized argument "dry_run"' in str(exc)
        assert "dryRun" in str(exc)

    good = {
        "path": "note.txt",
        "edits": [{"oldText": "hello", "newText": "bye"}],
        "dryRun": True,
    }
    checked = refuse_unknown(good, EDIT_FILE_ARGS, "edit_file")
    for index, item in enumerate(checked["edits"]):
        refuse_unknown(item, EDIT_ITEM_ARGS, f"edits.{index}")
    new_file, new_mark = preview_or_write(checked, "hello")
    assert new_file == "hello"
    assert new_mark.startswith("Dry run:")

    print({"old_file": old_file, "new_file": new_file, "error_lists_dryRun": True})
    print("result=pass")


if __name__ == "__main__":
    main()
```

我在 2027-01-02（Asia/Shanghai）连跑两次这份夹具，最后一行都是 `result=pass`。它说明的是校验策略本身：丢掉 `dry_run` 之后，`dryRun` 缺省为 false，文件会被改写；严格拒绝之后，同一次调用停在错误上。真实 server 的错误文本、schema 广告和文件锁，要以 3.0.0 为准。

客户端配置可以按 README 写成下面这样。版本号钉死，只读开关用文档里的名字。没有在本机加载这份配置。

```json
{
  "mcpServers": {
    "filesystem": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem@3.0.0",
        "--read-only",
        "/path/to/allowed"
      ]
    }
  }
}
```

若目录需要可写，又希望先预览再落盘，调用形状应当是：

```json
{
  "name": "edit_file",
  "arguments": {
    "path": "/path/to/allowed/note.txt",
    "edits": [{ "oldText": "hello", "newText": "bye" }],
    "dryRun": true
  }
}
```

启动时若工作区里真有一个名叫 `--notes` 的目录，README 要求写成：

```bash
mcp-server-filesystem /path/to/workspace -- --notes
mcp-server-filesystem /path/to/workspace ./--notes
```

`--readonly`、`--read-only=true`、`-read-only` 都不要再出现在启动参数里。

## 升级 3.0 时先核对名字，再接受新的报错

开发者可以按这张清单过一遍：

1. 把 `@modelcontextprotocol/server-filesystem` 从 `2.6.0` 或更早版本升到 `3.0.0`，并确认进程里跑的就是这个版本。
2. 搜索提示词、工具封装和示例请求里的 `dry_run`、`dry-run`、`preview`。`edit_file` 只认 `dryRun`。
3. 搜索启动配置里的 `--readonly`、`--read_only`、`--read-only=true`、`-read-only`。只读模式的文档写法是 `--read-only`；部分目录只读用 `--read-only-dir`。
4. 若允许目录的名字以短横线开头，改到 `--` 之后，或写成 `./--name`。
5. 旧客户端若会给工具附加追踪字段、实验字段，先拿掉。3.0 会把这些字段当成未声明参数拒绝。
6. 审批步骤改看 `edit_file` 结果的第一行。`Dry run:` 才表示文件没改；只有一份 diff，不够。
7. 工具返回未知参数错误时，让模型按错误里列出的名字重试，并且继续带上 `dryRun: true`。不要把错误理解成「去掉这个字段再调用」。

维护者还可以加三条验收，且都应在副本目录里做：

- 对一份内容为 `hello` 的文件调用带 `dry_run: true` 的 `edit_file`，确认拿到未知参数错误，文件仍是 `hello`。
- 用正确的 `dryRun: true` 再调一次，确认结果以 `Dry run:` 开头，文件仍是 `hello`。
- 用 `--readonly` 启动，确认进程起不来；再用 `--read-only` 启动，确认 `write_file` 不可用或被拒绝。

作者的判断：3.0 让旧客户端从「悄悄生效或悄悄被忽略」变成直接报错。报错会打断现有流水线，这是升级成本。它换来的是：写错的保护开关不再假装生效。先改名字，再升级，比先升级再从被改掉的文件里找回内容稳妥。

## 写错的保护开关，应当让操作停下来

回到开头那次预览。模型写下 `dry_run: true`，人看见一份 diff，文件却已经改了。启动命令写下 `--readonly`，进程却以可写方式起来。两件事共用同一种旧设计：不认识的输入被当成噪声丢掉，剩下的默认值继续执行。Filesystem 3.0 把默认值从「继续写」改成「停下来」。调用侧拒绝未声明参数，启动侧拒绝未知选项，预览结果再用一行字标明文件动没动。

升级之后，先把参数名和启动参数核对一遍。旧请求若开始报错，先看它是不是还在发送服务器没有声明的名字。

## 扩展阅读

* [modelcontextprotocol/servers v2.11.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.11.0)
* [filesystem README @ v2.11.0](https://raw.githubusercontent.com/modelcontextprotocol/servers/v2.11.0/src/filesystem/README.md)
* [#6045：dryRun 拼错时 dry run 会真的改文件](https://github.com/modelcontextprotocol/servers/issues/6045)
* [PR #6058：拒绝工具未声明的参数](https://github.com/modelcontextprotocol/servers/pull/6058)
* [#6068：拼错的只读选项会让服务器以可写方式启动](https://github.com/modelcontextprotocol/servers/issues/6068)
* [PR #6069：遇到未知选项拒绝启动](https://github.com/modelcontextprotocol/servers/pull/6069)
* [PR #6036：限制 read_media_file 与 file 资源体积](https://github.com/modelcontextprotocol/servers/pull/6036)
* [PR #6057：excludePatterns 按字面名字匹配](https://github.com/modelcontextprotocol/servers/pull/6057)
* [PR #6063：search_files 把开头的 # 或 ! 当名字](https://github.com/modelcontextprotocol/servers/pull/6063)
* [GHSA-767g-jfjh-q6cm](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-767g-jfjh-q6cm)
* [GHSA-787h-3pcj-2q7j](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-787h-3pcj-2q7j)
* [PR #6054：fetch 提前拒绝非 http/https URL](https://github.com/modelcontextprotocol/servers/pull/6054)
* [@modelcontextprotocol/server-filesystem on npm](https://www.npmjs.com/package/@modelcontextprotocol/server-filesystem)
* [工具报错也能漏 Token？拆解 MCP Servers 2.10.0 四条硬边界](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)

## 讨论

你现在的 `edit_file` 预览，提示词里写的是 `dryRun` 还是 `dry_run`？启动 Filesystem Server 时，只读开关有没有按文档写成 `--read-only`？升级到 3.0 之后，若旧客户端开始报未知参数，你会先改调用方，还是先退回 2.6.0？我没有在本机启动 `@modelcontextprotocol/server-filesystem`。上文按 2027-01-02 核对的发布说明、相关 issue / PR、README 和 npm 版本页整理。
