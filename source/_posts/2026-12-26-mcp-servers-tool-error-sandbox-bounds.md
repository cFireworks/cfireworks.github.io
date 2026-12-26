---
title: "工具报错也能漏 Token？拆解 MCP Servers 2.10.0 四条硬边界"
date: 2026-12-26 10:00:00
updated: 2026-12-26 10:00:00
categories:
  - AI Agent
tags:
  - MCP
  - Agent Harness
  - 安全
  - 沙箱
  - 工程实践
description: "把正常返回值脱敏、把目录白名单配好，并不等于工具侧已经安全。MCP Servers v2.10.0 补上四条硬边界：错误路径同样脱敏、git_checkout 切开 ref 与 path、Filesystem 扛住 Node 权限沙箱/符号链接/4 MiB 读取上限，以及 Python 3.10 升级会静默留在旧版。"
draft: false
---

团队把 `mcp-server-git` 接到 Agent 上。`git_remote` 列出的 remote URL 已把 token 打成 `<redacted>`，看起来凭据不会进模型上下文。随后仓库是一次 partial clone，缺失对象拉取失败，Git 报错把带 token 的 remote URL 原样写进 `isError` 文本。同一天，`git_checkout` 碰上一个叫 `<sha>-dirty` 的已跟踪文件，未提交修改被暂存副本盖掉，工具却回了切换成功。Filesystem 那边，目录白名单配好了，进程却跑在 `node --permission` 里，第一次读文件和每一次 `create_directory` 都失败。

把正常返回值脱敏、把目录白名单配好，并不等于安全。MCP Servers `v2.10.0` 用四类具体改动，补齐 Agent 工具侧最容易漏防的硬边界：错误路径同样会泄露凭据；CLI 包装不能让 ref 与 path 混用；文件系统工具要扛住进程级权限沙箱、符号链接和大文件双倍拷贝；升级时 Python 3.10 会静默留在旧版漏洞里。

我在 2026-12-26（Asia/Shanghai）核对了 [v2.10.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.10.0)（`published_at` `2026-12-25T23:44:00Z`，北京时间 2026-12-26 07:44:00，`draft` 为 false，`prerelease` 为 false）。同一轮打开了 [GHSA-wmqp-mjqx-wrvr](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-wmqp-mjqx-wrvr)、[PR #6027](https://github.com/modelcontextprotocol/servers/pull/6027)、[#6033](https://github.com/modelcontextprotocol/servers/pull/6033)、[#6005](https://github.com/modelcontextprotocol/servers/pull/6005)、[#6001](https://github.com/modelcontextprotocol/servers/pull/6001)、[#6002](https://github.com/modelcontextprotocol/servers/pull/6002)、[#6000](https://github.com/modelcontextprotocol/servers/pull/6000)、[#5997](https://github.com/modelcontextprotocol/servers/pull/5997)、[#6006](https://github.com/modelcontextprotocol/servers/pull/6006)、[#5995](https://github.com/modelcontextprotocol/servers/pull/5995)，以及 tag 上的 [git README](https://github.com/modelcontextprotocol/servers/blob/v2.10.0/src/git/README.md)、[filesystem README](https://github.com/modelcontextprotocol/servers/blob/v2.10.0/src/filesystem/README.md) 和 [`server.py`](https://github.com/modelcontextprotocol/servers/blob/v2.10.0/src/git/src/mcp_server_git/server.py)。PyPI 上 `mcp-server-git` 当前版本是 `2026.12.25`，`requires_python` 为 `>=3.11`。没有对真实 MCP Server 发过工具调用，也没有在 Node 权限模型里启动过 Filesystem Server。下文夹具是按已核对规则做的本地模拟。

[12 月 25 日](https://cfireworks.github.io/2026/12/25/2026-12-25-mcp-python-sdk-wire-logging-bounds/)写过 MCP Python SDK `v2.4.1` 的线层校验与日志截断。今天不重讲协议入口。今天看具体工具服务端：Git 与 Filesystem 在运行时还要自己守住什么。

<!-- more -->

## 2.10.0 补的是工具运行时，不是协议线层

[v2.10.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.10.0) 发布说明把安全修复写得很直白：`mcp-server-git` 升到 `2026.12.25`。受影响版本到 `2026.12.18`。同一版还发布了 `@modelcontextprotocol/server-filesystem` `2.6.0`。Git 这边的行为修复包括 `git_checkout`、`git_create_branch`、`git_reset`，以及错误消息脱敏。Filesystem 这边包括 Node 权限模型、`move_file` 拒绝符号链接源、全文件读取 4 MiB 上限，以及可选的 `--compact-tree`。

作者的判断：昨天的 SDK 补丁回答的是请求刚进进程时，解析和日志会不会先把自己做死。今天这四条边界回答的是工具已经跑起来之后，成功路径以外的出口、参数语义、进程沙箱和升级通道，会不会把凭据、工作区和补丁本身漏出去。白名单和成功返回值的脱敏，只覆盖了模型最常看到的那一面。

## 报错路径同样是数据出口

[GHSA-wmqp-mjqx-wrvr](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-wmqp-mjqx-wrvr) 把问题标成 High，CWE-200。受影响版本 `<= 2026.12.18`，修复版本 `2026.12.25`。公告写：`git_remote` 会对返回的 URL 调用 `redact_url()`，但 `_git_stderr()` 和 `reported_to_model()` 以前把 Git / GitPython 的错误原文直接交给调用方。仓库若是 partial clone，惰性拉取缺失对象失败时，报错可能引用 `remote.*.url`。token 若在 username、query 或 fragment 里，就会进入模型上下文。

发布说明补了一句取舍：所有错误消息现在按 `git_remote` 同样标准脱敏。URL 若含 query 或 fragment，其后的错误文本也会一并扣留，所以有些报错不再展示 Git 给出的原因。宁可少看报错原因，也不能漏 token。

[PR #6027](https://github.com/modelcontextprotocol/servers/pull/6027) 与 [PR #6033](https://github.com/modelcontextprotocol/servers/pull/6033) 分两段落上这条修复。tag `v2.10.0` 上，`reported_to_model()` 已经改成：

```python
@contextmanager
def reported_to_model() -> Iterator[None]:
    """Turn an anticipated failure into a ToolError with the same message,
    any credential in it redacted (redact_error)."""
    try:
        yield
    except ANTICIPATED_ERRORS as e:
        raise ToolError(redact_error(str(e))) from e
```

`redact_urls_in()` 的注释写明：Git 引用 URL 时不做转义，所以从 URL 起点一直取到文本末尾，整段交给 `redact_url()`。凭据只在 userinfo 里时，后面的说明还能留下。从 query 或 fragment 起，后面全部扣留。git README 现在写：工具或 prompt 返回的错误里，每一个被引用的 URL，都按 `git_remote` 同样规则脱敏。

作者的判断：成功路径的脱敏清单挡不住失败路径。模型同样会读 `isError` 文本。错误出口和成功出口必须共用同一套脱敏函数。

## CLI 包装必须切开 ref 与 path

[PR #6005](https://github.com/modelcontextprotocol/servers/pull/6005) 修的是 `git_checkout`。以前它用 GitPython 的 `rev_parse` 解析 `branch_name`。GitPython 会把 `<sha>-dirty` 当成提交 `<sha>`，Git 自己不认这个名字。仓库若跟踪了一个就叫这个名字的文件，checkout 会把该文件的未提交修改覆盖成暂存副本，`HEAD` 不动，工具却回报切换成功。

修复做了两件事。先改用 `git rev-parse --verify` 让 Git 自己解析名字。再在 checkout 的修订参数末尾加上 `--`，明确结束修订列表。未知名字仍报 `Ref '<name>' did not resolve to an object`。tag 上这段现在是：

```python
    repo.git.rev_parse("--verify", "--quiet", branch_name)
    repo.git.checkout("--quiet", branch_name, "--")
```

同期还有两处同类收口。[PR #6001](https://github.com/modelcontextprotocol/servers/pull/6001) 让 `git_create_branch` 先跑 `git check-ref-format --branch`，拒绝 Git 自己会拒绝的名字，例如 `HEAD`。以前 GitPython 会写下 `refs/heads/HEAD`，随后 checkout 会切到这条影子分支。[PR #6002](https://github.com/modelcontextprotocol/servers/pull/6002) 让 `git_reset` 改跑真正的 `git reset`，清掉进行中的 merge、cherry-pick、revert。以前 GitPython 只改索引，下一次 `git_commit` 却可能记下一笔双亲合并。

作者的判断：参数名叫 `branch_name`，并不保证底层命令把它当 ref。Git 的 checkout 在名字解析失败时会回退成 path。包装层必须先让 Git 验证修订，再用 `--` 把 path 通道关上。

## Filesystem 的三道运行时防线

`@modelcontextprotocol/server-filesystem` `2.6.0` 这一侧，目录白名单早就在。这次补的是白名单之外的三道运行时约束。

[PR #6000](https://github.com/modelcontextprotocol/servers/pull/6000) 处理 Node.js 进程级权限模型。在 `node --permission` 只授予允许目录时，`pinned-directory.ts` 以前会先锚定到文件系统根，再向上找目录。权限模型拒绝进入根目录，于是每一次 `create_directory` 都失败；第一次读写做完后，回程也报错。修复后直接走到最深的已存在目录；若权限模型拒绝回到根，进程留在最后一次锚定的目录，调用结果保留。filesystem README 写：要用 `node` 启动，不要用 `npx`。`--read-only-dir` 在这种窄授权下仍会拒绝启动。

[PR #5997](https://github.com/modelcontextprotocol/servers/pull/5997) 处理 `move_file`。以前路径校验先解析 symlink，再对解析结果做 rename。真实目标被移走，链接变成坏链，调用方却被告知链接已移动。现在 `validatePath` 新增 `"move-source"` 模式，源路径本身是 symlink 就拒绝：`Cannot move: <source> is a symbolic link. Neither the link nor its target was moved`。链接指向哪里，消息里不写。更高一层若是链接目录，下面的普通文件仍按原样移动。

[PR #6006](https://github.com/modelcontextprotocol/servers/pull/6006) 给全文件读取加上 4 MiB 硬上限。不带 `head` / `tail` 的 `read_text_file`、废弃别名 `read_file`，以及 `read_multiple_files`，以前不限大小，而且内容同时塞进 text block 和 `structuredContent`。现在超过 4 MiB 直接返回 tool error，告知文件大小与上限，并引导改用 `head` / `tail`，不做静默截断。`read_multiple_files` 一次调用共享这 4 MiB。上限按文件字节计，不是按响应字节计。PR 说明写：TypeScript SDK 的 stdio 传输默认在单条消息超过 10 MiB 时关闭连接，而结果要把文本带两份，所以全文件读取收到 4 MiB。

顺带一句 [PR #5995](https://github.com/modelcontextprotocol/servers/pull/5995)：`--compact-tree` 让 `directory_tree` 返回无缩进 JSON。默认仍是两空格缩进。这是省 token 的格式取舍，不改变目录白名单。

## 升级暗坑：Python 3.10 会静默留在旧版

发布说明的 Known issue 指向 [#5989](https://github.com/modelcontextprotocol/servers/issues/5989)：`mcp-server-git` 与 `mcp-server-time` 因依赖 MCP Python SDK 2.4，最低 Python 版本升至 3.11。在 Python 3.10 环境下执行 `pip` 安装或升级，会静默停留在不含本次安全补丁的旧版本。工程落地要么升到 Python 3.11+，要么改用 `uvx`，让它自己拉取合适的解释器。git README 现在写：Requires Python 3.11 or newer。`uvx` fetches a suitable interpreter on its own; with pip, install into an environment on 3.11 or later.

作者的判断：流水线如果还在 3.10 上跑 `pip install -U mcp-server-git`，安装日志可以是成功的，进程里跑的仍是旧包。升级验收要核对解释器版本和实际装上的包版本，不能只看命令退出码。

## 成功脱敏挡不住失败出口，四道闸要一起看

```mermaid
flowchart TD
  Call["模型发起 Git 工具调用"] --> Split{"成功返回还是失败报错"}
  Split -->|成功| Ok["成功输出：git_remote 按 redact_url 脱敏"]
  Split -->|失败| Err["失败报错：以前直接透传 Git 原文"]
  Err --> Gate1["闸 1：错误消息同样脱敏<br/>query 或 fragment 之后整段扣留"]
  Ok --> Gate2["闸 2：git_checkout 切开 ref 与 path<br/>rev-parse --verify 后再加 --"]
  Gate1 --> Gate2
  Gate2 --> Gate3["闸 3：Filesystem 运行时<br/>权限沙箱、拒绝移动 symlink、4 MiB 上限"]
  Gate3 --> Gate4["闸 4：升级通道<br/>Python 3.11+ 或 uvx，避免 3.10 静默留旧版"]
```

图按 2026-12-26 打开的发布说明、GHSA、上述 PR 和两份 README 画。上半部分对比成功输出脱敏和错误路径泄漏。闸 1 画在错误回到模型之前。闸 2 到闸 4 是另外三条工具侧边界：checkout 参数语义、Filesystem 运行时约束，以及升级通道。它们不是同一次调用的流水线步骤，发布前要分开验收。

## 四条边界改动前后差在哪

下面这张表按 2026-12-26 核对的发布说明、GHSA、PR 和 README 整理。没有对真实 MCP Server 做过对照实验。

| 边界 | 修复前风险行为 | v2.10.0 边界约束 | 给自研 Agent Tool / Harness 的落地建议 |
| --- | --- | --- | --- |
| Git 错误出口 | `git_remote` 成功输出已脱敏。其他工具或 prompt 失败时，Git 原生报错原样进入模型。partial clone 惰性拉取失败时，username、query 或 fragment 里的 token 会跟着 URL 出去 | 所有错误消息按 `git_remote` 同样标准脱敏。URL 含 query 或 fragment 时，其后文本一并扣留 | 成功返回和 `isError` / prompt 错误共用同一套脱敏。URL 切分不安全时整段扣留，不要为了保留报错原因而放过 query |
| `git_checkout` 参数语义 | GitPython `rev_parse` 接受 `<sha>-dirty`。名字解析失败后，Git 可能把参数当 path，覆盖已跟踪文件的未提交修改 | 先 `git rev-parse --verify`，再 `git checkout <name> --`。名字只能是修订 | 包装任何「看起来像名字」的 CLI 参数时，先让底层工具自己验证类型，再用 `--` 或等价分隔符关掉 path 回退 |
| Filesystem 运行时 | 白名单已配置。`node --permission` 下锚定根目录失败；`move_file` 跟随 symlink 移走真实目标；全文件读取不限大小，且 text 与 `structuredContent` 各带一份 | 权限模型下可完成首次读写和 `create_directory`；symlink 源直接拒绝；全文件读取超过 4 MiB 报错并引导 `head` / `tail` | 应用层白名单之外再加进程权限。移动和删除先看路径本身是不是链接。大文件读取设硬上限，超限报错，不要静默截断后假装读完 |
| Python 升级通道 | `mcp-server-git` / `mcp-server-time` 需要 3.11。3.10 上 `pip` 继续安装不含本次补丁的旧版本 | 包元数据 `requires-python >= 3.11`。文档建议 3.11+，或改用 `uvx` | 升级脚本先断言解释器版本，再核对实际安装版本。CI 镜像停在 3.10 时，不要把 `pip install -U` 的退出码当成补丁已生效 |

## 未升级或自研包装时，先在本地把四道闸补上

下面这段 Python 不连接 MCP Server，也不依赖 `mcp` 包。它做四件事：把错误文本里的 URL 按「userinfo 脱敏、query / fragment 之后整段扣留」处理；演示 `rev-parse --verify` 与 `checkout --` 的参数形状；把超过 4 MiB 的全文件读取收成明确错误；检查当前解释器是否达到 3.11。

把它存成 `mcp_tool_bounds_guard.py` 后执行 `python3 mcp_tool_bounds_guard.py`。只依赖 Python 3 标准库。这是按 2026-12-26 核对的规则做的本地模拟。生产路径以 `v2.10.0` 源码为准。

```python
from __future__ import annotations

import sys
from urllib.parse import urlsplit, urlunsplit

MAX_READ_BYTES = 4 * 1024 * 1024
REDACTED = "<redacted>"


def redact_error(message: str) -> str:
    """简化版：找到第一个 URL 后按 v2.10.0 的取舍处理。"""
    start = message.find("://")
    if start < 0:
        return message
    scheme_start = start
    while scheme_start > 0 and (message[scheme_start - 1].isalnum() or message[scheme_start - 1] in "+.-"):
        scheme_start -= 1
    before, url = message[:scheme_start], message[scheme_start:]
    parts = urlsplit(url)
    host = parts.hostname or ""
    netloc = f"{REDACTED}@{host}" if parts.username or parts.password else parts.netloc
    if parts.query or parts.fragment:
        clipped = urlunsplit((parts.scheme, netloc, parts.path, "", ""))
        mark = "?" if parts.query else "#"
        return before + clipped + mark + REDACTED
    return before + urlunsplit((parts.scheme, netloc, parts.path, parts.query, parts.fragment))


def checkout_args(branch_name: str) -> list[str]:
    if branch_name.startswith("-"):
        raise ValueError("branch name cannot start with '-'")
    return ["git", "checkout", "--quiet", branch_name, "--"]


def verify_args(branch_name: str) -> list[str]:
    return ["git", "rev-parse", "--verify", "--quiet", branch_name]


def refuse_whole_file_read(size: int, limit: int = MAX_READ_BYTES) -> str | None:
    if size <= limit:
        return None
    return (
        f"File too large to read whole: it is {size} bytes, "
        f"and the limit is {limit} bytes. Use head or tail."
    )


def python_floor_ok(version: tuple[int, int] = sys.version_info[:2]) -> bool:
    return version >= (3, 11)


def main() -> None:
    leaked = "fatal: unable to access 'https://TOKEN@example.com/r.git?private_token=SECRET'"
    redacted = redact_error(leaked)
    assert "TOKEN" not in redacted and "SECRET" not in redacted
    assert redacted.endswith("?" + REDACTED)

    userinfo_only = redact_error("fatal: could not read Password for 'https://TOKEN@example.com/r.git'")
    assert "TOKEN" not in userinfo_only

    assert verify_args("feature")[:3] == ["git", "rev-parse", "--verify"]
    assert checkout_args("feature")[-1] == "--"

    assert refuse_whole_file_read(MAX_READ_BYTES) is None
    too_big = refuse_whole_file_read(MAX_READ_BYTES + 1)
    assert too_big is not None and "head or tail" in too_big

    print(
        {
            "query_withheld": redacted,
            "checkout_ends_with_dashdash": True,
            "over_limit_rejected": True,
            "python_floor_ok": python_floor_ok(),
            "python": ".".join(map(str, sys.version_info[:3])),
        }
    )
    print("result=pass")


if __name__ == "__main__":
    main()
```

包装 Git 命令时，最小形状可以写成：

```bash
git rev-parse --verify --quiet "$branch_name"
git checkout --quiet "$branch_name" --
```

Filesystem 若要叠 Node 权限模型，README 要求用 `node` 而不是 `npx`，并分别授予已安装包和允许目录的读权限、允许目录的写权限。形状类似：

```bash
node --permission \
  --allow-fs-read="/path/to/packages" \
  --allow-fs-read="/path/to/allowed" \
  --allow-fs-read="/path/to/allowed/*" \
  --allow-fs-write="/path/to/allowed/*" \
  /path/to/packages/@modelcontextprotocol/server-filesystem/dist/index.js \
  /path/to/allowed
```

具体入口文件以你安装的包布局为准。`--read-only-dir` 不要和这种窄授权一起用。

升级 `mcp-server-git` 时，先看解释器和实际版本：

```bash
python3 -c 'import sys; print(sys.version)'
python3 -m pip show mcp-server-git
uvx mcp-server-git --help
```

3.10 上 `pip show` 若仍显示 `2026.12.18` 或更早，说明 Known issue 已经发生：命令可能成功返回，补丁却没装上。

我在 2026-12-26（Asia/Shanghai）连跑两次夹具，最后一行都是 `result=pass`。没有执行上述 `node --permission` 与 `uvx` 命令，也没有对真实 Git 仓库跑 `git_checkout`。

## 发布前按四层把清单过一遍

自研 Agent Tool 或 Harness 时，不管包装的是 Git、文件系统还是别的 CLI，都可以按下面四层做发布前检查。

1. **错误出口与成功出口共用脱敏。** 凡是可能引用 URL、连接串、环境变量的失败文本，都走同一套 redaction。切分不安全时整段扣留。
2. **名字参数先验证类型，再关闭 path 回退。** checkout、reset、diff 这类命令，修订和路径必须能从参数形状上分开。底层工具自己的校验优先于包装库的解析器。
3. **白名单之外还要有进程级约束。** 目录允许列表、symlink 本身是否可被移动或删除、单次读取上限，分开验收。超限要报错并给出下一步，不要静默截断。
4. **升级验收看解释器和实际包版本。** 元数据提高了 `requires-python` 之后，旧解释器上的 `pip` 可能安静地留下旧包。3.11+ 或 `uvx` 二选一，并在发布检查里打印版本。

维护者还可以对一下这几条：

- `mcp-server-git` 升到 `2026.12.25` 之后，故意让一次会引用 remote URL 的 Git 命令失败，确认 `isError` 文本里没有 token。
- 用一个与已跟踪文件同名、且 Git 不认作修订的 `branch_name` 调用 `git_checkout`，确认未提交修改还在。
- Filesystem 在 `node --permission` 下跑通首次 `read_text_file` 和嵌套 `create_directory`，并确认允许目录外的路径仍被拒绝。
- 对超过 4 MiB 的文本文件调用不带 `head` / `tail` 的 `read_text_file`，确认拿到的是带大小和上限的错误，而不是半截内容。
- CI 镜像若仍是 Python 3.10，先改镜像或改启动命令，再谈「已经升级 MCP Server」。

作者的判断：目录白名单和成功返回值脱敏，回答的是「模型按正常路径看世界时，能看见什么」。2.10.0 这四条边界回答的是「失败、歧义参数、更窄的进程权限、以及升级命令本身，会不会把同一份秘密或同一份工作区再漏一次」。两套问题要分开验收。

## 白名单生效，只说明允许目录这一层还在

团队把 remote URL 脱敏规则和 Filesystem 允许目录都配好之后，健康检查仍然是绿的。这可以和一次失败的 partial clone 把 token 写进模型上下文同时成立，也可以和一次被当成 path 的 checkout 盖掉未提交修改同时成立，还可以和 `pip` 显示升级成功、进程却仍跑着旧版同时成立。白名单生效，只说明允许目录这一层还在。凭据会不会从报错里出去，名字会不会被当成路径，进程沙箱能不能真正跑起来，补丁有没有装进当前解释器，要看错误出口、参数分隔、运行时上限和升级通道有没有各自设闸。

## 扩展阅读

* [modelcontextprotocol/servers v2.10.0](https://github.com/modelcontextprotocol/servers/releases/tag/v2.10.0)
* [GHSA-wmqp-mjqx-wrvr](https://github.com/modelcontextprotocol/servers/security/advisories/GHSA-wmqp-mjqx-wrvr)
* [PR #6027 fix(git): GHSA-wmqp-mjqx-wrvr](https://github.com/modelcontextprotocol/servers/pull/6027)
* [PR #6033 fix(git): GHSA-wmqp-mjqx-wrvr](https://github.com/modelcontextprotocol/servers/pull/6033)
* [PR #6005 git_checkout never takes the name as a path](https://github.com/modelcontextprotocol/servers/pull/6005)
* [PR #6001 refuse branch names git refuses in git_create_branch](https://github.com/modelcontextprotocol/servers/pull/6001)
* [PR #6002 end a merge, cherry-pick or revert in progress in git_reset](https://github.com/modelcontextprotocol/servers/pull/6002)
* [PR #6000 work under Node's permission model](https://github.com/modelcontextprotocol/servers/pull/6000)
* [PR #5997 refuse a move_file source that is itself a symlink](https://github.com/modelcontextprotocol/servers/pull/5997)
* [PR #6006 bound whole-file text reads at 4 MiB](https://github.com/modelcontextprotocol/servers/pull/6006)
* [PR #5995 add --compact-tree](https://github.com/modelcontextprotocol/servers/pull/5995)
* [Known issue #5989](https://github.com/modelcontextprotocol/servers/issues/5989)
* [git README @ v2.10.0](https://github.com/modelcontextprotocol/servers/blob/v2.10.0/src/git/README.md)
* [filesystem README @ v2.10.0](https://github.com/modelcontextprotocol/servers/blob/v2.10.0/src/filesystem/README.md)
* [别把校验和日志当免费防线](https://cfireworks.github.io/2026/12/25/2026-12-25-mcp-python-sdk-wire-logging-bounds/)

## 讨论

你的 Git MCP 包装在工具失败时，错误文本有没有走和成功返回同一套 URL 脱敏？`checkout` 一类命令有没有在修订参数后面加上 `--`？Filesystem 若准备跑在 `node --permission` 里，第一次读文件和 `create_directory` 有没有单独验收过？升级脚本在 Python 3.10 上，有没有打印实际装上的 `mcp-server-git` 版本？我没有对真实 MCP Server 发过工具调用。夹具按 2026-12-26 打开的发布说明、GHSA 和上述 PR 做本地模拟。
