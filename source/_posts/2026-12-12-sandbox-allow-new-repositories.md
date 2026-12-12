---
title: "别把项目目录能写当成沙箱里能新建仓库：2.1.346 的 sandbox.allowNewRepositories 默认关闭，打开后 macOS 沙箱命令才能在两层以内的新文件夹里 clone 或建仓库，点开头的路径仍然拦住"
date: 2026-12-12 10:00:00
updated: 2026-12-12 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 沙箱
  - 安全
  - Git
  - 控制环
description: "不要把「沙箱命令可以在项目目录里写文件」当成「它可以在项目里 clone 或新建一个 Git 仓库」。Claude Code 2.1.346 起，macOS 上由 sandbox.allowNewRepositories 决定这件事，默认是 false；打开后，沙箱命令可以在工作目录内最多两层的新文件夹里 clone 或创建仓库，例如 lib、vendor/lib，而以点开头的路径（如 .build/lib）仍然被拦。文档明说打开它会削弱沙箱。"
draft: false
---

你在 macOS 上开着沙箱，让 Claude 把一个依赖 `git clone` 到项目里的 `vendor/lib`。工作目录里写普通文件是允许的，这条 clone 却可能停在 `Operation not permitted`。

不要把「沙箱命令可以在项目目录里写文件」当成「它可以在项目里 clone 或新建一个 Git 仓库」。Claude Code 2.1.346 起，macOS 上由 `sandbox.allowNewRepositories` 决定这件事，默认是 `false`。打开之后，沙箱命令可以在工作目录内最多两层的新文件夹里 clone 或创建仓库，例如 `lib`、`vendor/lib`。以点开头的路径，例如 `.build/lib`，仍然被拦。设置页写明，打开这个键会削弱沙箱。

我在 2026-12-12 08:23–08:26（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.346`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（**2.1.346**，December 11, 2026）、[v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)（`published_at` `2026-12-11T19:54:56Z`，北京时间 2026-12-12 03:54:56，不是 draft，也不是 prerelease；前一条 [v2.1.345](https://github.com/anthropics/claude-code/releases/tag/v2.1.345) 是 `2026-12-10T22:04:55Z`）、[Settings reference](https://code.claude.com/docs/en/settings-reference) 和沙箱文档。没有跑过 Claude Code，没有执行 `git clone`。夹具是本地模拟。

控制环弧 A。[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱的文件读边界：常见凭据位置默认对沙箱命令隐藏，而且只约束沙箱里的命令。今天继续沙箱这条线，看写边界里的一种特殊写入：在项目里新建一个 Git 仓库。

<!-- more -->

## 能写项目目录，也不等于能新建仓库

changelog **2.1.346** Added 的原文是：

> Added `sandbox.allowNewRepositories` for macOS: with it on, sandboxed commands can clone or create git repositories inside your project

主语是 sandboxed commands，平台是 macOS，动作是 clone or create git repositories，范围写成 inside your project。这句在 GitHub `CHANGELOG.md`、文档站 changelog 和 [release 正文](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)里是同一句。

[Settings reference](https://code.claude.com/docs/en/settings-reference#sandbox-allownewrepositories) 把范围写得更具体：

> Let sandboxed commands on macOS clone or create a Git repository in a new folder up to two levels inside your working directory, such as `lib` or `vendor/lib`. A path that starts with a dot, such as `.build/lib`, stays blocked. Turning this key on weakens the sandbox. Requires Claude Code v2.1.346 or later.

这一节接着写：

- Scope: `User or managed`
- Type: Boolean
- `true`: sandboxed commands on macOS can clone or create a repository in a new folder
- `false`: on macOS, a sandboxed `git clone` into a new folder in your working directory can fail with `Operation not permitted`
- Default: `false`

设置索引表里的描述更短，没有两层、点开头和 weakens：

> Let sandboxed commands clone or create Git repositories in your working directory on macOS

Scope 一列是 User or managed。`false` 那一行只点了 `git clone`，而且用的是 can fail。`true` 那一行写了 clone or create，没有再重复「两层」和「点开头」。那两个限制写在这一节开头的段落里。`git init` 在键为 `false` 时报什么，页面没写。

```mermaid
flowchart TD
  Cmd["沙箱命令要 clone 或创建仓库"] --> Os{"在 macOS 吗"}
  Os -->|否| NotMac["未核实。changelog 和设置页只写 macOS"]
  Os -->|是| New{"目标是新文件夹吗"}
  New -->|否| NotNew["未核实。句子讲的是 new folder"]
  New -->|是| Dot{"路径以点开头吗"}
  Dot -->|是| Stay["仍然拦住。例子是 .build/lib"]
  Dot -->|否| Key{"allowNewRepositories 为 true 吗"}
  Key -->|否| Fail["git clone 可能 Operation not permitted"]
  Key -->|是| Depth{"新文件夹在两层以内吗"}
  Depth -->|是| Ok["放行。例如 lib、vendor/lib"]
  Depth -->|否| Deep["未核实。只写了 up to two levels"]
```

「以点开头」按设置页的句子理解：A path that starts with a dot。例子只有 `.build/lib`。路径中间某一段以点开头，例如 `vendor/.cache`，页面没有例子。未核实。图里这一支按路径去掉首尾斜杠之后的开头判断，和夹具一致。

作者的判断，不是页上的句子：一个新仓库自带 `.git`。[Git data written inside the sandbox](https://code.claude.com/docs/en/sandbox-reference#git-data) 已经写明，沙箱命令可以写仓库 `.git` 的一部分；若在那里埋下恶意文件，之后你、Claude Code 或 CI 再运行 git，git 可能在沙箱外写文件或运行程序。新建仓库因此是在项目里多放一份将来会在沙箱外被 git 读到的数据。默认 `false`，Scope 又只标了 User or managed，我把它看成把开关留在使用者和组织管理员手里。仓库里的项目设置不在这个 Scope 里。文档只说 Turning this key on weakens the sandbox，没有写削弱的机制。把「多一份沙箱外会生效的 git 数据」当成削弱的理由，是这里的判断。以点开头的路径仍然被拦，我把它理解成隐藏目录不容易被看见。这是推测，文档没写原因。

同版本还有四条和沙箱相邻的改动，各记一笔。macOS 和 Linux 上，沙箱改为让 Claude Code 自己的程序保持只读；项目里如果装了 Claude Code 或 Agent SDK，要在沙箱外跑 `npm ci` 或更新那个包。Linux 上，沙箱命令写到隐藏的 `~/.ssh`、`~/.aws` 或 `~/.okta` 时，多数写入改为报错，不再悄悄丢掉。Linux 上还有一条破坏性变更：沙箱改为启动系统里的 `bwrap` 和 `socat`，即使 `PATH` 上还有别的同名程序；要换路径，用托管设置里的 `sandbox.bwrapPath` 和 `sandbox.socatPath`。另外修了一处：`~/.ssh` 或其文件是符号链接，或者 `allowRead` 里也列了 `~` 时，沙箱里的 Git over SSH 即使对密钥做了 `allowRead` 也会失败。前三条点名了 macOS 或 Linux。Git over SSH 那条没有写平台。四条说的都是别的事。`allowNewRepositories` 仍只出现在 macOS 那句 Added 和设置页里。Linux 和 WSL2 上会不会同样拦住新建仓库，未核实。

## 路径和开关，文档分别怎么说

| 情形 | 文档怎么说 | 夹具 |
| --- | --- | --- |
| macOS，新文件夹 `lib`，键保持默认 `false` | `git clone` 到工作目录里的新文件夹，可能 `Operation not permitted` | `blocked` |
| macOS，键为 `true`，`lib` | 一层新文件夹，例子里就有 `lib` | `allowed` |
| macOS，键为 `true`，`vendor/lib`，Scope 为 managed | 两层，例子里就有 `vendor/lib` | `allowed` |
| macOS，键为 `true`，`.build/lib` | 以点开头的路径仍然被拦 | `blocked` |
| macOS，键为 `true`，`a/b/c` | 只写了 up to two levels，更深没写 | `unverified` |
| Linux，键为 `true`，`lib` | changelog 和设置页都只写 macOS。WSL2 同样没被点名，夹具没有单独一格 | `unverified` |
| macOS，键为 `true`，写在项目设置里，路径 `lib` | Scope 是 User or managed。页面没有写项目设置里会被忽略 | `unverified` |
| 已经存在的文件夹里 clone 或 `git init` | 句子讲的是 new folder | `unverified` |
| 就在工作目录本身 `git init` | 没写 | `unverified` |
| 2.1.346 之前的默认行为 | 只写 Requires v2.1.346 or later | 夹具没有这一格。未核实 |

## 和 git 有关的写入，要分开看

[Configuration files that sandboxed writes can fail on](https://code.claude.com/docs/en/sandbox-reference#protected-paths) 写，沙箱命令写入某些配置文件可能失败，即使文件就在工作目录里。名单包括 `.claude` 设置文件、`.mcp.json`、`.git/hooks`、`.git/config`、`.zshrc`、`.vscode`、`.idea`，以及大部分 `~/.claude`。例子是 `git config user.name` 写 `.git/config`。排错页把 [`could not lock config file .git/config`](https://code.claude.com/docs/en/sandbox-troubleshooting#could-not-lock-config-file) 对到这条受保护路径，并写明 `git config`、`git remote add` 要在 Claude Code 外面的终端里跑。

[Git data written inside the sandbox](https://code.claude.com/docs/en/sandbox-reference#git-data) 写的是另一半：沙箱命令仍可以写仓库 `.git` 的一部分。降低风险的办法，页上列了两条：用 auto mode 配合 regular permissions 沙箱模式，或阻止写入 `.git`。linked worktree 要阻止主仓库的 `.git`。阻止写入之后，`git commit` 这类写操作在沙箱里会失败。这一段写的是 block writes，没有点名某个设置键。

| 写入 | 今天打开的页怎么写 |
| --- | --- |
| 已有仓库的 `.git/config`、`.git/hooks` | 受保护路径。写入可能失败。`git config user.name` 是页上的例子 |
| `.git` 的其他部分 | 沙箱命令可以写一部分。恶意文件可能在之后的 git 里、于沙箱外生效 |
| 新文件夹里的新仓库 | `sandbox.allowNewRepositories`。macOS，默认 `false`。打开后最多两层，点开头仍拦，并且会削弱沙箱 |
| 打开之后，新仓库里的 `.git/hooks`、`.git/config` 是否仍按受保护路径处理 | 两节没有写在一起。未核实 |

排错页另有一节：[HEAD, objects, or refs renamed or deleted](https://code.claude.com/docs/en/sandbox-troubleshooting#when-the-sandbox-deletes-head-objects-or-refs)。沙箱命令结束后，Claude Code 可能改名或删掉新建的 `HEAD`、`objects`、`refs`，也包括新的 `.git` 文件或空的 `.git` 目录。这些条目会让一个文件夹看起来像 bare git repository。这一节没有点名 `allowNewRepositories`，也没有写 `git clone` 到 `vendor/lib` 会不会被清掉。未核实是不是同一条机制。

## 打开它的位置

页首的 Scope 说明：`User` 是 `~/.claude/settings.json`，`Project` 是 `.claude/settings.json`，`Local` 是 `.claude/settings.local.json`，`Managed` 是组织部署的设置。这个键的 Scope 是 User or managed。按这个标注，项目设置和本地项目设置不在范围内。页面没有直接写「写在项目设置里会被忽略」。

下面这份是设置页上的示例，不是我在 Claude Code 里保存过的文件。打开会削弱沙箱，要求 Claude Code v2.1.346 或更高：

```json
{
  "sandbox": {
    "enabled": true,
    "allowNewRepositories": true
  }
}
```

默认是 `false`。不写这个键，就是默认。组织里要不要打开，按 Scope 落在托管设置上，由管理员决定。

## 先核对版本和系统

沙箱里 `git clone` 到新文件夹失败时，先对三件事：版本是不是 2.1.346 或更高，系统是不是 macOS，`sandbox.allowNewRepositories` 是开还是关。设置页把 `Operation not permitted` 写在 `false` 那一行，而且是 can fail。

确实要把依赖 clone 进 `lib` 或 `vendor/lib` 这种两层以内、不以点开头的新文件夹，在用户设置里打开上面那个键，并知道这会削弱沙箱。团队环境让管理员在托管设置里决定。

依赖放在 `.build/lib` 这种以点开头的路径时，设置页写着仍然被拦。打开这个键覆盖不了这个例子。

不想放宽沙箱时，在自己的终端里 clone。那一次 clone 留在沙箱外面，这个键保持默认。

## 夹具只模拟文档里已经写死的句子

`python3 demos/sandbox-allow-new-repositories/run_demo.py` 在本地把这些格子走了一遍。我在 2026-12-12 08:26（Asia/Shanghai）跑过这条命令，stdout 最后一行是 `result=pass`。七行断言都是 `ok`。没有网络，没有启动 Claude Code，没有执行 git。文档没写的格子输出 `unverified`。

脚本里，点开头的路径在看开关之前就返回拦住；超过两层则留下未核实：

```python
if path.strip("/").startswith("."):
    return "blocked"  # dot path stays blocked even when the key is on
if depth_of_new_folder(path) <= 2:
    return "allowed"
return "unverified"  # "up to two levels": deeper paths not stated
```

| 夹具输入 | 断言 |
| --- | --- |
| macOS，`lib`，默认 | `blocked` |
| macOS，`lib`，用户设置里打开 | `allowed` |
| macOS，`vendor/lib`，托管设置里打开 | `allowed` |
| macOS，`.build/lib`，用户设置里打开 | `blocked` |
| macOS，`a/b/c`，用户设置里打开 | `unverified` |
| Linux，`lib`，用户设置里打开 | `unverified` |
| macOS，`lib`，项目设置里打开 | `unverified` |

夹具没有单独走「已有文件夹」和「就在工作目录 `git init`」。`decide` 里只要 `new_folder` 不是真，就返回 `unverified`。默认用例没有传 `new_folder`，函数把它当成新文件夹。这是夹具对设置页那句 new folder 的读法。

## 普通文件能落进去，仓库还要再看这个开关

项目目录能写，只说明普通文件能落进去。要在里面多放一个仓库，macOS 上还要看 `sandbox.allowNewRepositories`。它从 2.1.346 起出现在设置里，默认关闭。打开之后，放行的是两层以内、不以点开头的新文件夹，并且设置页写明这会削弱沙箱。Linux、WSL2、更深的路径、已有文件夹、工作目录上的 `git init`、新仓库里的 `.git/config` 是否仍受保护、2.1.346 之前的行为，都保持未核实。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)
* [sandbox.allowNewRepositories](https://code.claude.com/docs/en/settings-reference#sandbox-allownewrepositories)
* [Configuration files that sandboxed writes can fail on](https://code.claude.com/docs/en/sandbox-reference#protected-paths)
* [Git data written inside the sandbox](https://code.claude.com/docs/en/sandbox-reference#git-data)
* [could not lock config file .git/config](https://code.claude.com/docs/en/sandbox-troubleshooting#could-not-lock-config-file)
* [HEAD, objects, or refs renamed or deleted](https://code.claude.com/docs/en/sandbox-troubleshooting#when-the-sandbox-deletes-head-objects-or-refs)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你在 macOS 的沙箱里，有没有见过 `git clone` 到 `vendor/lib` 报 `Operation not permitted`？我没有在 Claude Code 里见过这次拦截，也没有在本机执行过那条 clone。夹具按 2026-12-12 08:23–08:26（Asia/Shanghai）打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
