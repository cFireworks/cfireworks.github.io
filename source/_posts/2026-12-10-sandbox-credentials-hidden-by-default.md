---
title: "别把沙箱打开当成命令已经读不到保存的登录：2.1.341 起沙箱命令默认读不到 ~/.ssh、~/.aws，但 Read 工具、沙箱外进程和 npm、gh 的凭据不在这层里"
date: 2026-12-10 10:00:00
updated: 2026-12-10 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 沙箱
  - 安全
  - 权限模式
  - 控制环
description: "不要把「沙箱已经打开」当成「Claude 跑的命令已经读不到本机保存的 SSH、云登录」。Claude Code 2.1.341 起，macOS、Linux、WSL2 上沙箱里的命令默认读不到 ~/.ssh（部分公钥等除外）、~/.aws、~/.config/gcloud 等常见凭据位置；但这层只管沙箱里的 shell 命令。"
draft: false
---

你在 `/sandbox` 里打开沙箱，接着让 Claude 跑一条会去读 `~/.aws/credentials` 的命令，容易觉得笼子已经关上。写的默认值确实窄：工作目录、每人一个临时目录，以及你另外加进去的目录。读不是。changelog 2.1.341 用 no longer 写这次变化：沙箱命令默认不再读取保存的 SSH、云登录和同类登录。

不要把「沙箱已经打开」当成「Claude 跑的命令已经读不到本机保存的 SSH、云登录」。Claude Code 2.1.341 起，macOS、Linux、WSL2 上，沙箱里的命令默认读不到 `~/.ssh`（`known_hosts`、`allowed_signers` 和最多 100 个 `*.pub` 除外）、`~/.aws`、`~/.config/gcloud` 这些常见位置。这层按执行者划，不按文件划。同一个 `~/.aws`，沙箱里的 Bash 读不到，Read 工具仍可能读到。判断凭据会不会到 agent 手里，先问谁在读，再问沙箱开没开。

我在 2026-12-10 08:25–08:29（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.341`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 9, 2026）、[v2.1.341](https://github.com/anthropics/claude-code/releases/tag/v2.1.341)（`published_at` `2026-12-09T20:25:55Z`，北京时间 2026-12-10 04:25:55，不是 draft，也不是 prerelease；前一条 v2.1.340 是 `2026-12-08T22:05:51Z`，中间没有 v2.1.338）和沙箱文档。没有跑过 Claude Code，没有启动真实沙箱。夹具是本地模拟。

控制环弧 A 前几周写的是权限规则、钩子和 auto 模式这些决策闸。[昨天](https://cfireworks.github.io/2026/12/09/2026-12-09-auto-mode-mcp-browser-simulator/)写的是 allow 规则命中，也不等于来自 MCP 服务器的浏览器动作能跑。今天不重写那道闸。今天转到运行时的另一道边界：沙箱的文件读。

<!-- more -->

## 开了沙箱，也不等于这张名单在生效

changelog **2.1.341** Changed 的原文是：

> Changed sandboxed commands to no longer read saved SSH, cloud and similar logins by default; allow one with `sandbox.filesystem.allowRead`, or all with `sandbox.credentials.preset` set to `"none"`

主语是 sandboxed commands。变化是默认不再读保存的 SSH、云和同类登录。放开一个位置用 `sandbox.filesystem.allowRead`，整张名单用 `sandbox.credentials.preset` 设为 `"none"`。

[Configure the sandboxed Bash tool](https://code.claude.com/docs/en/sandboxing) 把沙箱写成两层：

> The sandbox has two independent layers: filesystem isolation controls which paths sandboxed commands can read and write, and network isolation controls which domains they can reach.

文件系统这一层今天写着，默认读是整台机器，除去一些被拒绝的目录；常见凭据位置默认隐藏。摘要表把默认读写成 Most of the machine, except common credential locations。沙箱默认关闭。要打开，在会话里跑 `/sandbox`，或把 `sandbox.enabled` 设为 `true`。没开沙箱，这条变化不适用。沙箱只管 shell 命令，以及这些命令再拉起来的进程。原生 Windows 上，Claude Code 跑的命令不进沙箱；要在 Windows 机器上用沙箱，文档写的是进 WSL2。

作者的判断，不是页上的句子：很多人把「开了沙箱」理解成命令已经被关进笼子。读的默认值一直很宽，收紧的是写。2.1.341 是把常见登录位置从默认可读里拿掉。changelog 的 no longer 只说明方向，更早那张读表这两页没有贴出来。未核实旧表。边界按执行者划，不按文件划。

```mermaid
flowchart TD
  Req["一次读取 ~/.aws"] --> Who{"谁在读"}
  Who -->|"Read 工具、hook、本地 MCP、用户输入的 ! 命令、沙箱外重试"| Out["不受这张名单约束"]
  Who -->|"沙箱里的命令"| Sand{"沙箱开着吗"}
  Sand -->|否| Off["这条变化不适用。沙箱默认关闭"]
  Sand -->|是| Ver{"版本至少 2.1.341 吗"}
  Ver -->|否| Old["文档要求 v2.1.341 或更高。更早的读表未核实"]
  Ver -->|是| Plat{"平台是 macOS、Linux 或 WSL2 吗"}
  Plat -->|否| Win["名单那一节没点名这个平台"]
  Plat -->|是| Layer{"文件系统隔离关了，或在该位置里启动，或授予了写"}
  Layer -->|是| Open["这个位置对沙箱命令可读"]
  Layer -->|否| Preset{"preset 为 none，或 allowRead 了精确路径，且来自 user、managed 或 --settings"}
  Preset -->|是| Open
  Preset -->|否| Hide["默认隐藏"]
```

## 默认藏起来的是这些位置

[Credentials hidden by default](https://code.claude.com/docs/en/sandboxing#credentials-hidden-by-default) 写：On macOS, Linux, and WSL2, the sandbox hides these credential locations from sandboxed commands by default。也包括 self-hosted runners 上的沙箱命令。要求 Claude Code v2.1.341 或更高。部分 Claude Desktop 会话仍让这些位置可读。

| 凭据 | 默认隐藏的位置 |
| --- | --- |
| SSH | `~/.ssh`，除外的是 `known_hosts`、`allowed_signers`，以及最多 100 个 `*.pub` |
| AWS | `~/.aws` |
| Google Cloud | `~/.config/gcloud` |
| Azure | `~/.azure` |
| Okta | `~/.okta` |
| Vault | `~/.vault-token` |
| Terraform | `~/.terraform.d/credentials.tfrc.json` 和 `~/.terraformrc` |
| GnuPG | `~/.gnupg` |
| Claude Code | 它的登录令牌文件 |

同一节的警告是：

> The list applies only to sandboxed commands. Claude's Read tool, unsandboxed retries, and other things that run outside the sandbox can still read these locations. To block the Read tool, add a deny rule such as `Read(~/.aws/**)`.

仍然可读的，是 npm、GitHub CLI、Git over HTTPS、Docker、Kubernetes 的凭据，因为日常命令要用它们。环境变量、macOS 钥匙串、写在 `~/.claude.json` 里的 API key，以及其他位置，不在这张名单里。WSL2 上，Windows 用户目录里的凭据也不在。要挡住名单以外的文件或环境变量，得自己加 `sandbox.credentials` 条目。登录令牌文件和 `~/.claude.json` 里的 API key，页上是两句，不要并成同一个路径。

## 同一个位置，谁在读

后几行是 [What runs outside the sandbox](https://code.claude.com/docs/en/sandboxing#what-runs-outside-the-sandbox) 点名的执行者。结论来自那一节和上面的警告。

| 谁在读 `~/.aws` | 这张默认隐藏名单 | 今天打开的页怎么写 |
| --- | --- | --- |
| 沙箱里的 Bash，2.1.341 及以上，macOS / Linux / WSL2，默认 `preset` | 隐藏 | 名单的主语是 sandboxed commands |
| Read、Edit、Write、WebFetch、WebSearch | 不受约束 | 内置文件和网页工具走权限规则。`denyRead` 挡不住 Read 工具 |
| command hooks、本地 MCP、插件 monitor、LSP、status line、`apiKeyHelper` | 不受约束 | 这些进程以你的完整权限跑 |
| Mods | 不受约束 | mod 自己的文件访问、网络，以及 `$.process` 拉起的程序，不在沙箱里 |
| 你在 `!` 提示符里输入的命令 | 多数会话不受约束 | 严格沙箱那一节另写两种会进沙箱的会话：后台会话，以及设了 `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` 的 Linux 会话 |
| `excludedCommands` 匹配到的命令 | 不受约束 | 匹配到的命令不进沙箱 |
| 沙箱外重试 | 不受约束 | 命令在沙箱里失败后，Claude 通常可以请求到沙箱外再跑一次 |

Read 工具要另挡。沙箱页给的例子是权限 deny 规则 `Read(~/.aws/**)`。这是权限表上的拒绝，不是 `sandbox.filesystem.denyRead`。两套不要并成一条。

## 放开，或者名单失效

[All settings](https://code.claude.com/docs/en/settings-reference#sandbox-credentials-preset) 写：`"standard"` 隐藏这些位置，`allowRead` 可以再打开其中一个；`"none"` 让它们保持可读；默认是 `"standard"`。部分 Desktop 会话即使设了 `"standard"` 仍可读。

沙箱页写，`preset` 以及针对这些位置的 `allowRead`，只从 user settings、managed settings 和 `--settings` 生效。settings-reference 把 `allowRead` 写成 Any file，但项目或本地 settings 里，指向默认隐藏位置、或落在其内部的条目会被忽略。写进仓库 `.claude/settings.json` 的 `"allowRead": ["~/.aws"]` 打不开这张名单。`preset` 的范围行是 User or managed。托管设置打开 `filesystem.allowManagedReadPathsOnly` 时，`"none"` 只从 managed settings 生效。托管设置把 `preset` 设为 `"standard"` 时，只有托管设置能再设 `filesystem.disabled`。

| 你做了什么 | 沙箱命令还能不能读这些位置 | 出处 |
| --- | --- | --- |
| 默认，`preset` 为 `"standard"` | 不能。名单生效 | settings-reference 的默认值 |
| user、managed 或 `--settings` 里，`allowRead` 一个精确路径 | 这一个位置可以 | 沙箱页的 `~/.aws` 例子 |
| 同样的 `allowRead` 写在项目或本地 settings | 不能。这条会被忽略 | settings-reference 的 `allowRead` |
| user、managed 或 `--settings` 里，`preset` 为 `"none"` | 整张名单不再隐藏 | changelog 和 settings-reference |
| `preset: "none"` 写在项目 settings | 夹具按「只认 user、managed、`--settings`」记为仍隐藏 | 沙箱页那句 only from |
| `sandbox.filesystem.disabled` 为 `true` | 能。名单属于文件系统这一层 | 这一层关掉之后，读和写都不再受它限制 |
| 在该位置里启动 Claude Code，或用 `allowWrite`、`--add-dir` 授予写 | 能 | 沙箱页 |
| Linux / WSL2 上设了 `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` | 名单不适用 | Environment scrub。这个变量从子进程环境里去掉凭据，同时让这张文件名单不再适用 |
| 在被隐藏的目录里 mask 了一个文件 | 目录的其余部分可能变得可读 | Masked files。这是限制，不是一种配法 |
| 命令已经在跑，位置是之后才创建或替换的 | 这条已经在跑的命令能读 | Commands already running |
| Desktop Code 标签页的部分会话 | 即使 `"standard"` 仍可能可读。哪些会话会变，文档写 can change | Hidden credentials in Claude Desktop |

环境变量不在这张文件名单上。`credentials.envVars` 的 `"mode": "deny"` 会在每条沙箱命令之前拿掉该变量；文件上的 deny 随文件系统层关掉而失效，环境变量上的保护还在。`CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` 剥的是所有子进程，不论进不进沙箱。在 Linux 和 WSL2 上设了它，这张默认隐藏名单就不适用。严格沙箱那一节还写，这种 Linux 会话里，连 `!` 输入的命令也进沙箱。

## 最容易写错的几条缝

第一条缝：沙箱默认关闭。`sandbox.enabled` 默认是 `false`。`/sandbox` 里选了模式之后，这个键写到当前项目的 `.claude/settings.local.json`；要每个项目都开，写到 `~/.claude/settings.json`。没开沙箱，这张名单不存在。Linux 和 WSL2 上沙箱起不来时，除非另外设了 `failIfUnavailable`，命令会不进沙箱继续跑。同版本 Improved 写：这时 Claude Code 会说明原因。

第二条缝：名单只覆盖沙箱里的 shell 命令。Read 工具不在其中。要连 Read 一起挡，加的是权限 deny，例如 `Read(~/.aws/**)`，不是再开一次沙箱。

第三条缝：npm、GitHub CLI、Git over HTTPS、Docker、Kubernetes 的凭据仍可读。`~/.npmrc`、`~/.config/gh`、`~/.kube` 不在默认表里。要挡，自己加 `credentials.files` 的 deny。环境变量、macOS 钥匙串、`~/.claude.json` 里的 API key 同样不在表里。这两页没有另给一条把钥匙串收进默认名单的设置。

第四条缝：`preset` 和针对这些位置的 `allowRead`，项目级 settings 不算数。沙箱页的原句是 only from user settings, managed settings, and the `--settings` flag。写在仓库里的那一份，不会把 `~/.aws` 重新打开，也不会把整张名单关掉。

第五条缝：Desktop。changelog 对管理员写了两句：

> Changed for Claude Desktop admins: hiding saved logins is paused in Desktop, except with telemetry off, or on third-party providers where Claude Code's own settings turn on the sandbox

> Changed for Claude Desktop admins: to keep access, set `sandbox.credentials.preset` to `"none"` in managed settings; without `parentSettingsBehavior: "merge"`, any setting there turns the sandbox off

文档另写：Code 标签页的部分会话里，即使 `preset` 是 `"standard"`，沙箱命令仍可能读到这些位置，哪些会话会变。changelog 的两个例外（telemetry 关掉，或第三方 provider 上由 Claude Code 自己的设置打开沙箱）和文档的 some sessions，这次没有逐句对上。未核实是不是同一批会话。

管理员往 managed settings 里加设置之前，先看最高优先级的托管来源有没有把 `parentSettingsBehavior` 设为 `"merge"`。没设时，Claude Code 可以丢掉 Desktop 传下来的策略；沙箱若只由 Desktop 打开，丢掉之后沙箱会关掉。这个键默认是 `"first-wins"`。设成 `"merge"` 之后，原先被丢掉的 Desktop 策略会开始生效，其中可以包括文件夹限制、网络限制和 allow 规则。changelog 那句 without merge, any setting there turns the sandbox off 和文档这句指向同一件事，措辞并不相同，这里不合成一份新的管理步骤。

第六条缝：原生 Windows。凭据那一节只点名 macOS、Linux、WSL2。同一页开头写：On native Windows, Claude Code runs commands unsandboxed。没有沙箱，就没有这张名单；要在 Windows 上用沙箱，跑在 WSL2 里。WSL2 里，Windows 配置文件中的凭据仍不在覆盖范围。夹具把 `platform=windows` 记为 `unverified`，因为它只看名单点名的三个平台，没有单独建成「原生 Windows 不进沙箱」这一支。页上那句核实过了。

同版本还有一条和凭据相邻的新设置，点到为止。`customHeadersHelper` 是一条命令，给模型请求加上 HTTP 头，给需要短期令牌的网关用。它要求 v2.1.341。它加的是请求头，不是这张文件名单。

## 先问谁在读，再决定放哪一个位置

升级到 2.1.341 之后，沙箱里靠 `git` 或 `ssh` 推送的流程可能受影响。私钥在 `~/.ssh`，不在 `known_hosts`、`allowed_signers` 和最多 100 个 `*.pub` 这几项例外里。这是按名单做的推断，我没有在 Claude Code 里推过仓库。

需要放回一个位置时，用精确路径，不要把整张名单设成 `"none"`。下面这份是沙箱页的形状，写在用户设置里，不是我在 Claude Code 里保存过的文件：

```json
{
  "sandbox": {
    "enabled": true,
    "filesystem": {
      "allowRead": ["~/.aws"]
    }
  }
}
```

整张名单只在沙箱命令仍要读这些登录时才关掉，同样写在用户设置或托管设置里：

```json
{
  "sandbox": {
    "credentials": {
      "preset": "none"
    }
  }
}
```

想连 Read 工具一起挡，加权限 deny，例如 `Read(~/.aws/**)`。这挡的是工具。沙箱里的 Bash 在默认 `preset` 下已经读不到 `~/.aws`。

环境变量里的密钥不在文件名单上。沙箱命令要去掉某一个，用 `credentials.envVars`：

```json
{
  "sandbox": {
    "enabled": true,
    "credentials": {
      "envVars": [
        { "name": "GITHUB_TOKEN", "mode": "deny" }
      ]
    }
  }
}
```

`deny` 会在每条沙箱命令之前拿掉这个变量。它不覆盖 Read 工具，也不覆盖沙箱外的进程。macOS 钥匙串和 `~/.claude.json` 里的 API key，默认名单没有收进去。

## 夹具只模拟文档里已经写死的部分

`python3 demos/sandbox-credentials-hidden/run_demo.py` 在本地把这些格子走了一遍。我在 2026-12-10 跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 sandbox_invoked=0 credential_files_read=0`。没有网络，没有密钥，没有启动 Claude Code，没有读任何真实凭据文件。

README 里写了夹具不断言的事：原生 Windows 和 Desktop Code 标签页都是 `unverified`，版本比较是字符串比较。Linux / WSL2 那三条限制没有进夹具。下面两行是脚本里的返回：

```python
return {"sandboxed_access": "hidden", "reason": "default preset standard from 2.1.341"}
return {"sandboxed_access": "readable", "reason": "runs outside the sandbox; use a Read deny rule to block the Read tool"}
```

| 夹具 | 断言 |
| --- | --- |
| `default_sandboxed_aws` | 沙箱开着，命令读 AWS。`hidden` |
| `sandbox_off` | 沙箱关着。`not_this_change` |
| `read_tool_aws` | Read 工具。`readable` |
| `hook_ssh` | hook 读 SSH。`readable` |
| `npm_token` | npm。`readable` |
| `env_secret` | 环境变量。`readable` |
| `preset_none_user` | 用户设置里 `preset` 为 `none`。`readable` |
| `preset_none_project` | 同样的 `preset` 写在项目设置。`hidden` |
| `allowread_aws_user` | 用户设置里 `allowRead` 了精确路径。`readable` |
| `filesystem_disabled` | 文件系统隔离关掉。`readable` |
| `write_granted_to_location` | 在该位置启动，或授予了写。`readable` |
| `desktop_code_tab` | `unverified` |
| `native_windows` | `unverified` |

## 先问谁在读，再问读的是哪一类

沙箱的边界要问两件事：谁在读，读的是哪一类凭据。2.1.341 把常见登录位置从沙箱命令的默认可读里拿掉。Read 工具、钩子、本地 MCP、沙箱外的重试，以及 npm、gh、Git over HTTPS、Docker、Kubernetes 的凭据，环境变量和钥匙串，都不在这张名单里。开了沙箱，只说明沙箱里的命令碰上了新的默认读边界。整台机器的凭据并没有因此被关起来。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.341](https://github.com/anthropics/claude-code/releases/tag/v2.1.341)
* [Configure the sandboxed Bash tool](https://code.claude.com/docs/en/sandboxing)
* [Credentials hidden by default](https://code.claude.com/docs/en/sandboxing#credentials-hidden-by-default)
* [What runs outside the sandbox](https://code.claude.com/docs/en/sandboxing#what-runs-outside-the-sandbox)
* [sandbox.credentials.preset](https://code.claude.com/docs/en/settings-reference#sandbox-credentials-preset)
* [sandbox.filesystem.allowRead](https://code.claude.com/docs/en/settings-reference#sandbox-filesystem-allowread)
* [别把 allow 规则当成 auto 模式会放过 MCP 浏览器动作](https://cfireworks.github.io/2026/12/09/2026-12-09-auto-mode-mcp-browser-simulator/)

## 讨论

你升到 2.1.341 之后，沙箱里的 `git` 或 `ssh` 还有没有在读 `~/.ssh`？我没有在 Claude Code 里见过这次隐藏，也没有读过本机的登录文件。夹具按 2026-12-10 08:25–08:29（Asia/Shanghai）打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
