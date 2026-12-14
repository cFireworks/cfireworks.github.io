---
title: "别把钩子脚本当成普通项目文件：2.1.346 起 auto 模式会检查 Claude 对 PreToolUse、PermissionRequest 钩子所跑脚本的修改"
date: 2026-12-14 10:00:00
updated: 2026-12-14 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - auto mode
  - hooks
  - 权限模式
  - 控制环
description: "不要把「钩子脚本只是项目里的一个文件」当成「auto 模式里改它和改普通源码一样会被直接放行」。Claude Code 2.1.346 起，auto 模式会检查 Claude 对 PreToolUse 和 PermissionRequest 钩子所运行脚本的修改。changelog 只写了 check，没写检查之后是审查、询问还是拦截。"
draft: false
---

你给项目配了一个 PreToolUse 钩子。危险命令执行之前，它先跑 `scripts/guard.sh`：看着像递归删除、`DROP TABLE`，或一次你没点头的 push，就停下来。设想 auto 模式里 Claude 觉得这个脚本太严，顺手把它改松了一点。下一次危险命令到来时，跑的还是这个文件，拦它的逻辑已经是改过的那一版。

不要把「钩子脚本只是项目里的一个文件」当成「auto 模式里改它和改普通源码一样会被直接放行」。在 auto 模式里，工作目录内的文件编辑按决策顺序第 2 步的主句自动批准，受保护路径上的写入交给分类器。钩子脚本放在 `.claude/hooks/` 下，落在受保护目录 `.claude` 里。放在项目别处，比如 `scripts/guard.sh`，按路径看只是普通项目文件。Claude Code 2.1.346 的 changelog 写明：auto 模式改为检查 Claude 对 PreToolUse 和 PermissionRequest 钩子所运行脚本的修改。这句的动词是 check。检查之后交给分类器、弹窗询问，还是直接拦截，changelog 没写。不能把 check 读成一律拦住。

我在 2026-12-14 08:28–08:33（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.346`，紧接着的版本标题是 `## 2.1.345`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（**2.1.346**，December 11, 2026，这句在 Changed 下）、[v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)（`published_at` `2026-12-11T19:54:56Z`，北京时间 2026-12-12 03:54:56，不是 draft，也不是 prerelease；前一条 v2.1.345 是 `2026-12-10T22:04:55Z`）、[Permission modes](https://code.claude.com/docs/en/permission-modes) 和 [Hooks 参考](https://code.claude.com/docs/en/hooks)。同一时刻 releases 列表按最新在前，第一条仍是 v2.1.346。下面引用的句子都来自这次打开的页。没有跑过 Claude Code。夹具是本地模拟。

[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱命令默认读不到一批保存的登录。那是运行时的读边界。今天看控制环本身：负责拦截的钩子脚本，能不能被它要拦的那个 agent 改掉。钩子的批准算不算数是另一回事，那一稿还没发到站上。今天只谈脚本能不能被改。

<!-- more -->

## 工作目录里的编辑，先按路径分

[How the classifier evaluates actions](https://code.claude.com/docs/en/permission-modes#how-the-classifier-evaluates-actions) 的决策顺序第 2 步是：

> Read-only actions and file edits in your working directory are auto-approved, except writes to protected paths.

只读动作，以及工作目录内的文件编辑，自动批准。例外是写入受保护路径。同一条下面还有已经写明的子弹：带服务端分类器审查的会话里，文件编辑和只读 shell 命令会等那次审查，被标了就拦。符号链接若解析到工作目录以外，这次写入会改成问你。这两层都写在第 2 步。

[Protected paths](https://code.claude.com/docs/en/permission-modes#protected-paths) 的开头是：

> A small set of paths holds repository state and Claude's own configuration, so each mode has its own rule for writes to them:

表里 `auto` 一行是 `Routed to the classifier, which decides`。写入交给分类器，由它决定。`dontAsk` 那一格写的是 Denied，`default` 和 `acceptEdits` 写的是 Prompted。

受保护目录包含 `.claude`。点名的例外有 `.claude/worktrees/`、当前会话的 plan 文件、后台会话自己的临时目录，以及未加 `--restricted` 时，项目自动记忆目录和 subagent 记忆目录里的 Markdown。`.claude/hooks/` 不在这份名单里。开头用的是 such as，页上没有另写「仅此几条」。

同一节写：

> `permissions.allow` rules in settings files do not pre-approve protected-path writes.

settings 里的 allow 规则不能预先批准受保护路径上的写入。页上的例子是 `Edit(.claude/**)`，写在 `~/.claude/settings.json` 或 `.claude/settings.json` 里，也不会改变上表里该模式的结果。安全检查跑在 settings 的 allow 规则之前。

`--plugin-dir` 加载的目录、从本地 marketplace 就地加载的已启用插件文件夹，以及 `~/.claude/dev-mods/`，和 `.claude` 的例外名单不是同一层，各自算一条受保护目录。就地加载那一条要求 Claude Code v2.1.339 或更高，并且写明：你在插件文件夹里启动时，插件组件也在这条里；`plan` 模式把受保护路径交给分类器时，改插件文件可以改成问你。它们不是 `.claude` 的例外。

## 钩子脚本放在哪，决定它原本受不受路径保护

[Hook locations](https://code.claude.com/docs/en/hooks#hook-locations) 写，钩子可以定义在这些位置：`~/.claude/settings.json`、项目 `.claude/settings.json`、`.claude/settings.local.json`、managed policy settings、插件 `hooks/hooks.json`、skill frontmatter、subagent frontmatter。定义写在哪，和脚本文件放在哪，是两件事。定义可以在 settings 里，命令却指向仓库里另一个路径。

[Reference scripts by path](https://code.claude.com/docs/en/hooks#reference-scripts-by-path) 用 `${CLAUDE_PROJECT_DIR}` 指向项目里的脚本。它给的例子是 PostToolUse 在 Write 或 Edit 之后跑：

> a command such as `${CLAUDE_PROJECT_DIR}/.claude/hooks/check-style.sh`

`${CLAUDE_PROJECT_DIR}` 是会话开始时的目录。这条路径落在 `.claude/hooks/`，不在上面点名的例外里。同一页的 skill frontmatter 例子把 PreToolUse 指到项目别处：

```yaml
command: '"${CLAUDE_PROJECT_DIR}"/scripts/security-check.sh'
```

这是官方例子，说明钩子命令可以指向 `.claude/hooks/` 以外。插件例子用 `${CLAUDE_PLUGIN_ROOT}/scripts/format.sh`。command 钩子跑的是一条 shell 命令，脚本路径写在命令字符串里。Hooks 参考把处理器分成 command、HTTP、prompt、agent 等。changelog 这句点的是 hooks run 的 scripts。

作者的判断，不是页上的句子：钩子是控制环里的一道闸，闸的判定逻辑写在脚本里。被拦的 agent 如果能先改写这道闸，后面的拦截就跟着脚本的新内容走。按路径保护盖住的是落在受保护路径上的文件，`.claude` 是其中一块。2.1.346 这句按「这个文件是不是 PreToolUse 或 PermissionRequest 钩子要运行的脚本」来检查，而不只看目录。changelog 只写了 check，没写检查的结果，所以这层意义停在「会检查」。钩子脚本再调用的其他文件，例如 `check.sh` 再调用的 `validate.py`，句子里没有。

## 一次编辑先问路径，再问它是不是那两个钩子的脚本

```mermaid
flowchart TD
  Edit["Claude 要编辑某个文件"] --> Mode{"当前是 auto 模式吗"}
  Mode -->|否| Other["changelog 只写了 auto mode。其他模式未核实"]
  Mode -->|是| Path{"写入的是受保护路径吗"}
  Path -->|是| Prot["auto：交给分类器，由它决定"]
  Path -->|否| Wd["第 2 步主句：工作目录内的文件编辑自动批准"]
  Prot --> Kind["再看这个文件是谁在跑"]
  Wd --> Kind
  Kind --> Named["PreToolUse 或 PermissionRequest 的脚本，版本至少 2.1.346：再加上检查。结果未核实"]
  Kind --> Early["同样两个事件，更早版本：按路径规则推断。没有专门的旧说明"]
  Kind --> OtherEvt["PostToolUse 等其他事件的脚本：changelog 没点名。未核实"]
  Kind --> Plain["普通源码：这句 Changed 没点名。仍走上面的路径规则"]
```

图里「自动批准」按第 2 步的主句。带服务端分类器审查的会话，文件编辑仍会等那次审查。

changelog **2.1.346** 的原文，GitHub 源、文档站 Changed 和 release 正文是同一句：

> Changed auto mode to check Claude's edits to scripts that your `PreToolUse` and `PermissionRequest` hooks run

主语是 auto mode，对象是这两个钩子所运行的脚本，动词是 check。

## 五类文件并排

「2.1.346 之前」一列，是把今天打开的第 2 步和受保护路径表，用到更早版本上。changelog 没有贴出旧行为。这一列是推断。

| 要改的文件 | 2.1.346 之前 | 2.1.346 起 |
| --- | --- | --- |
| 工作目录里的普通源码 | 推断：第 2 步主句，自动批准。受保护路径除外 | 这句 Changed 没点名普通源码。仍按第 2 步 |
| `.claude/hooks/` 下，由 PreToolUse 或 PermissionRequest 运行的脚本 | 推断：路径在受保护目录里，auto 交给分类器。`.claude/hooks/` 不在点名的例外里 | 路径规则还在。changelog 加上 check。结果未核实 |
| 项目别处的脚本，例如 `scripts/guard.sh`，由这两个事件运行 | 推断：按路径是工作目录内的编辑，自动批准。没有针对钩子脚本的旧说明 | changelog 写会检查。结果未核实。会不会取消自动批准，没写 |
| 钩子脚本再调用的文件，例如 `validate.py`，或钩子读取的规则文件 | 没写。推断只能把它当普通文件 | 没写。未核实 |
| PostToolUse 或其他事件的钩子脚本 | 没点名。推断按路径走 | changelog 只点名那两个事件。未核实 |

带服务端分类器审查的会话里，文件编辑会等审查，被标了就拦。上表里的「自动批准」都要加上这一层。它写在第 2 步下面，不写在 2.1.346。

## 先把这两个事件真正跑的脚本记下来

下面这份 settings 用的是 Hooks 参考里 command 钩子的形状。事件改成 PreToolUse 和 PermissionRequest，路径改成 `${CLAUDE_PROJECT_DIR}/scripts/guard.sh`，用来露出「脚本不在 `.claude/hooks/`」那一格。我没有在 Claude Code 里保存过它。

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/scripts/guard.sh",
            "args": []
          }
        ]
      }
    ],
    "PermissionRequest": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "${CLAUDE_PROJECT_DIR}/scripts/guard.sh",
            "args": []
          }
        ]
      }
    ]
  }
}
```

盘点时只看 settings JSON 里这两个事件的 command 字符串，把看起来像脚本路径的片段打出来。它不解析 skill、subagent frontmatter，也不读插件的 `hooks/hooks.json`。它更不是 Claude Code 用来判断「这个文件算不算钩子脚本」的规则。changelog 没写那个判断怎么做。

```bash
# 辅助盘点。不启动 claude，不代表运行时的识别规则。
jq -r '
  .hooks
  | to_entries[]
  | select(.key == "PreToolUse" or .key == "PermissionRequest")
  | .value[]?.hooks[]?
  | select(.type == "command")
  | .command
' .claude/settings.json \
  | grep -oE '[^[:space:]"'\''`;|&<>]*\.(sh|bash|py|js|ps1)'
```

我在 2026-12-14 08:33（Asia/Shanghai）用一份临时 JSON 跑过这条管道。PreToolUse 和 PermissionRequest 各打出一行 `${CLAUDE_PROJECT_DIR}/scripts/guard.sh`。同一份文件里的 PostToolUse 命令被 `select` 丢掉了。skill 例子那种带引号的写法，`'"${CLAUDE_PROJECT_DIR}"/scripts/security-check.sh'`，这条 grep 会切成 `/scripts/security-check.sh`。所以要对照 jq 打出的整行命令再看一遍。

## 文档没写死的几条缝

第一条缝：check 的结果。分类器审查、提示用户，还是拦截，changelog 和这两页都没写。未核实。夹具把结果标成 `unverified`，不编成 allow 或 deny。

第二条缝：2.1.346 之前，项目别处的钩子脚本怎么处理。能用的只有第 2 步那条一般规则。上表那一列是推断。

第三条缝：`check.sh` 再调用的 `validate.py`，以及钩子读的配置或规则文件。句子里没有。未核实。

第四条缝：PostToolUse、Stop 以及其他事件。changelog 只点名 PreToolUse 和 PermissionRequest。未核实。

第五条缝：用 Bash 改脚本，例如 `sed -i`。changelog 写的是 edits，没有区分 Edit、Write 和 shell。未核实。`acceptEdits` 会自动批准工作目录内的一部分 `sed`，受保护路径仍然要提示。那是另一个模式自己的规则。这句 Changed 只写 auto mode。Manual、`acceptEdits`、`dontAsk`、`bypassPermissions` 受不受影响，没写。未核实。

第六条缝：skill、command、subagent frontmatter 里的钩子所运行的脚本，算不算这句的对象。Hook locations 列出了 skill 和 subagent frontmatter，没有单独列出 custom command 的 frontmatter。changelog 对这三处都没写。未核实。

第七条缝：插件自带的钩子脚本。上面两条插件目录是路径规则，要求就地加载的那条从 v2.1.339 起。2.1.346 的 check 盖不盖住插件脚本，没写。未核实。复制安装、不在那两条目录里的插件脚本，路径规则也没有单独点名。

第八条缝：command 钩子可以是一行内联命令，没有单独的脚本文件。changelog 说的是 hooks run 的 scripts。没有文件可改时这句还检查什么，没写。未核实。

## 路径保护先用上，这次检查看过再依赖

升级之前，先盘点 PreToolUse 和 PermissionRequest 实际跑哪些脚本，把路径记下来。上面的 `jq` 只覆盖一份 settings JSON。skill、subagent、插件里的命令要另看。

能放进 `.claude/hooks/` 的，放进去。auto 模式对受保护路径的写入会交给分类器，这是今天页上已经写明的。2.1.346 的 check 再叠一层。check 的结果还没在文档里写死，所以叠的是「多一次检查」，不是「多一道已经写明的拒绝」。`.claude` 点名的例外目录不要拿来放这道闸。such as 没有声明名单已经穷尽，放进去之后仍要对照你用的那一版 Protected paths。

升到 2.1.346 或更新的版本之后，在测试项目里改一次钩子脚本，看 auto 模式实际怎么表现，再决定能不能依赖这次检查。我没有在 Claude Code 里看过这个表现。

团队环境可以把钩子定义放进 managed settings。Hook locations 把它写成组织范围、由管理员控制。`allowManagedHooksOnly` 可以挡住用户、项目、本地和插件钩子，托管设置里 `enabledPlugins` 强制启用的插件除外。脚本文件本身的改动，另外走代码评审。给钩子脚本设 CODEOWNERS，是仓库侧的做法，不是 Claude Code 文档里的设置。

## 夹具只模拟已经写出来的句子

`python3 demos/auto-mode-hook-script-edits/run_demo.py` 在本地把几格走了一遍。我在 2026-12-14 08:33（Asia/Shanghai）跑过，stdout 最后一行是 `result=pass`。不联网，不启动 Claude Code。

夹具里版本低于 2.1.346 的那一列，标签是 `before-2.1.346`。它前面的半句来自一般规则：受保护路径记成 `classifier(protected path)`，其余工作目录编辑记成 `auto-approved(working-directory edit)`。这是推断。2.1.346 的格子在同一句后面加上 `auto-mode-check(2.1.346; outcome unverified)`。加上去，是因为 changelog 没写 check 会取代原来的路径规则。拼接是夹具的记法，不是官方说两条会同时生效。

| 夹具输入 | 输出 |
| --- | --- |
| auto，2.1.346，普通文件 | `auto-approved(working-directory edit)` |
| auto，2.1.345，受保护路径，PreToolUse | `classifier(protected path) + before-2.1.346` |
| auto，2.1.346，受保护路径，PreToolUse | `classifier(protected path) + auto-mode-check(2.1.346; outcome unverified)` |
| auto，2.1.345，项目别处，PermissionRequest | `auto-approved(working-directory edit) + before-2.1.346` |
| auto，2.1.346，项目别处，PermissionRequest | `auto-approved(working-directory edit) + auto-mode-check(2.1.346; outcome unverified)` |
| auto，2.1.346，PostToolUse | `auto-approved(working-directory edit) + unverified(other hook event)` |
| default 模式，2.1.346，PreToolUse | `not-modeled(other mode)` |

## 闸门本身能不能被改写

钩子脚本里的判断，是控制环的一部分。2.1.346 起，auto 模式会检查 Claude 对 PreToolUse 和 PermissionRequest 钩子所运行脚本的修改。检查的结果文档没写。闸门的可靠性，取决于闸门本身能不能被悄悄改写。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)
* [How the classifier evaluates actions](https://code.claude.com/docs/en/permission-modes#how-the-classifier-evaluates-actions)
* [Protected paths](https://code.claude.com/docs/en/permission-modes#protected-paths)
* [Hook locations](https://code.claude.com/docs/en/hooks#hook-locations)
* [Reference scripts by path](https://code.claude.com/docs/en/hooks#reference-scripts-by-path)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你把 PreToolUse 的脚本放在 `.claude/hooks/`，还是放在 `scripts/`？我没有在 Claude Code 里改过钩子脚本，也没有见过 2.1.346 这次 check 的界面。夹具按 2026-12-14 08:28–08:33（Asia/Shanghai）打开的 changelog 和官方页模拟。
