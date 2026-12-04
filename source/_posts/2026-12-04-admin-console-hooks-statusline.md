---
title: "别把企业控制台里已经存下的 hooks 当成还没进运行时：2.1.336 起它们会当托管设置落地，而且不会先问你"
date: 2026-12-04 10:00:00
updated: 2026-12-04 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - statusLine
  - 企业控制台
  - 控制环
description: "不要把 Anthropic Enterprise Admin Console 里已经保存的 hooks / statusLine，当成只是一份还没进 Claude Code 运行时的 JSON。2.1.336 起，控制台 Claude Code 页 JSON 里的这两项会在开发者登录该组织后当作托管设置应用，包括已经存下的值；更早版本会忽略这两项，但仍可能继续使用 connection。它们落地时不会先问开发者，开发者自己的 disableAllHooks 也关不掉。"
draft: false
---

有人在企业控制台的 Claude Code JSON 里写过一只 `PreToolUse`。matcher 是 `Write|Edit|NotebookEdit`，命令指向一台机器上的审计程序。当时把这份 JSON 当成还停在控制台上的配置，要等 `managed-settings.json` 部署下去，钩子才会进运行时。开发者把客户端升到 2.1.336，重新登录这个组织。已经存下的这只钩子会当作托管设置落地，而且不会先弹窗询问。

不要把 Anthropic Enterprise Admin Console 里已经保存的 `hooks` 和 `statusLine`，当成只是一份还没进 Claude Code 运行时的 JSON。2.1.336 起，控制台 **Claude Code** 页 JSON 里的这两项，会在开发者登录该组织后当作托管设置应用。控制台里已经存下的值也算。更早版本会忽略这两项，但仍可能继续使用 connection。它们以托管设置落地，不会先问开发者。开发者自己的 `disableAllHooks` 关不掉它们。

这跟 claude.ai 上 **Organization settings > Claude Code > Managed settings** 不是同一条投放路径。那条 server-managed settings 的文档里早就写了 hooks，并且有审批对话框。今天新的也不是「托管 hooks 这个类别第一次出现」。电脑上的 `managed-settings.json`、MDM，以及 claude.ai 的 server-managed settings，本来就可以下发 hooks。

我在 2026-12-04 08:31:13–08:31:14（Asia/Shanghai）打开了 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1565805 字节）、[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，299797 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67529 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，53015 字节）、[llms.txt](https://code.claude.com/docs/llms.txt)（53423 字节）、[managed settings](https://code.claude.com/docs/en/managed-settings)（`managed-settings.md`，67659 字节）、[server-managed settings](https://code.claude.com/docs/en/server-managed-settings)（`server-managed-settings.md`，58515 字节）、[settings](https://code.claude.com/docs/en/settings)（`settings.md`，45534 字节）、[settings reference](https://code.claude.com/docs/en/settings-reference)（`settings-reference.md`，472369 字节）、[Enterprise Admin Console 指南](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code)（49708 字节）和 [参考页](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code-reference)（35855 字节）。同一轮用已认证的 GitHub 连接核对了 releases 列表和 tag [v2.1.336](https://github.com/anthropics/claude-code/releases/tag/v2.1.336)。列表按最新在前，第一页第一条就是这个 tag，后面是 v2.1.335、v2.1.334。`published_at` 是 `2026-12-03T20:16:11Z`，北京时间 2026-12-04 04:16:11。不是 draft，也不是 prerelease。tag 端点的正文里有同一句 hooks and a status line。changelog 页首同为 **2.1.336**，日期 December 3, 2026。没有登录企业控制台，没有跑 Claude Code，没有配真实 hook。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/)记下的 `hooks.md`、`hooks-guide.md`、`changelog.md`、`cli-reference.md`、`llms.txt` 分别是 300596、67389、1539925、53063、53423 字节。今天 hooks 参考页少 799，指南多 140，changelog 变长，CLI 少 48，`llms.txt` 长度相同。仓库里没有 12-03 的原始 markdown，少掉的句子是不是只改了别的段落，未核实。我在今天的 `hooks.md`、指南、CLI、`llms.txt` 里搜过 `2.1.336`、`Enterprise Admin Console`、`already saved`。四份都没有。参考页事件表因此不能用来判断控制台 hooks 进没进运行时。

[12 月 2 日](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)记下的 `managed-settings.md` 是 66302 字节，今天是 67659。settings reference 全文没有 `allowedAdminConsoleOrgUUIDs`。这个键以 changelog 和控制台指南为准。

控制环弧 A 在 12 月 2 日写已经在跑的托管 `PostToolUse`。昨天写 2.1.335 的 `Interrupt`。今天是 2.1.336，新的是企业控制台这份来源把 hooks 和 status line 送进运行时。[11 月 30 日](https://cfireworks.github.io/2026/11/30/2026-11-30-hook-types/) 的五种 type、[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/) 的事前事后，控制台 hook 仍走那些事件和 type，这里不展开。

<!-- more -->

## 登录之后，先看这台电脑跟不跟控制台

```mermaid
flowchart TD
  Login["开发者登录该组织"] --> PH{"电脑有 policyHelper?"}
  PH -->|有| Drop["忽略整份控制台"]
  PH -->|没有| Follow{"电脑跟随控制台?"}
  Follow -->|"已有托管设置，且没点名组织"| Drop
  Follow -->|"没有托管设置，或写了组织"| Ver{"版本"}
  Ver -->|"低于 2.1.336"| Old["忽略 hooks 和 statusLine，connection 仍可能可用"]
  Ver -->|"2.1.336 起"| Acc{"接受该组织的命令?"}
  Acc -->|"forceLoginOrgUUID 点名"| Yes["接受"]
  Acc -->|"没点名，30 天内别的组织跑过命令"| No["不接受"]
  Acc -->|"没点名，30 天内没有"| Yes
  No --> Stop["两项都不应用；JSON 含 hooks 则不用 connection"]
  Yes --> Apply["作为托管设置应用，不先询问"]
  Apply --> Mix["电脑 hooks 也跑；组策略可再加"]
  Note["allowedAdminConsoleOrgUUIDs 不改变是否接受命令"] -.-> Acc
  Out["登出或 claude --bare"] -.->|没有控制台 hooks| Apply
```

指南把优先级写成三层，从低到高：开发者自己的设置文件，控制台设置，电脑上的 Claude Code 托管设置。电脑上的托管设置指 `managed-settings.json`、macOS 的 MDM profile，或 Windows 注册表策略。Claude Desktop 的配置描述文件不算。`HKCU` 下的注册表策略也不算，登录会换掉它，只留下 `cleanupPeriodDays`。

没有电脑上的 Claude Code 托管设置时，开发者一登录，控制台设置就应用。已经有了，哪怕只有一项，比如一个代理变量，电脑默认整份忽略控制台。要让这种电脑跟随控制台，得把托管设置挪走，或在里面点名组织：`forceLoginOrgUUID`，需要 API key 时改用 `allowedAdminConsoleOrgUUIDs`。参考页另写一条更硬的：有 `policyHelper` 时，这两个键写了，电脑仍忽略控制台。

跟随控制台，还不等于 hooks 会跑。参考页把 `hooks` 和 `statusLine` 放进「会跑命令的设置」。电脑只在接受该组织命令时应用这两项。没有托管设置，或托管设置没有在 `forceLoginOrgUUID` 里点名这个组织：该用户账户过去 30 天内没有跑过另一个组织的命令，才接受。`allowedAdminConsoleOrgUUIDs` 不改变这条。`forceLoginOrgUUID` 点了名，就接受。不接受时两项都不应用。`/status` 会说 `runs commands only from the organization whose commands ran here first`。JSON 里设了 `hooks` 的话，下次启动也不使用这份 connection；除非开发者或电脑自己设置了 provider，否则 Claude Code 不会启动。

公司把人迁到新组织时，电脑最多 30 天仍接受旧组织的命令。要提前切换，把新组织写进 `forceLoginOrgUUID`，或删掉该用户账户里的 `~/.claude/state/hybrid-organization-lock.json`。下次启动生效。

`settings.md` 的五层优先级全文没有 Enterprise Admin Console 这几个字。今天这条路径的叠加以控制台指南和参考页为准。managed settings 页只在你于 Desktop 3P 配了 provider 或 gateway 时，把人指去指南的优先级小节。

## 五列并排

| 维度 | 电脑上的 `managed-settings.json` / MDM hooks | claude.ai server-managed settings 里的 hooks | 控制台 JSON，2.1.336 之前 | 控制台 JSON，2.1.336 起的 hooks | 控制台 `statusLine` |
| --- | --- | --- | --- | --- | --- |
| 会不会进运行时 | 会。这是电脑上的托管设置 | 会。文档已写 hooks，格式与 `settings.json` 相同 | 不进。更早版本忽略这两项 | 会。登录、电脑跟随控制台、并且接受该组织命令 | 同一道版本门，同一道「接受命令」门 |
| 从哪一版能依赖 | 首见版本这篇不重证 | 首见版本这篇不重证。不是 2.1.336 才写进那份文档 | 2.1.336 之前就忽略 | **2.1.336**（December 3, 2026） | 同左 |
| 是不是托管 | 是 | 是 | 还没落地 | 是。指南写 as managed settings | 是 |
| 会不会先问开发者 | 文件和 MDM 这条，今天这几页没写成先弹审批对话框。未核实 | 会弹对话框的会话里，钩子配置要先批准。一部分会话跳过或显示不了，然后直接应用 | 还没落地 | 不先问 | 不先问 |
| 开发者 `disableAllHooks` | 关不掉托管 hooks | 同样关不掉 | 这两项本来就没在跑 | 关不掉控制台 hooks | 开发者文件里的值把 status line 收窄到托管值，控制台的可以留下。组策略里的 `true` 会关掉控制台的 |
| 登出 / `--bare` | 登出会不会卸掉电脑上的文件，未核实 | 不登录，这条组织不下发。`--bare` 和这条路径，今天这几页没写成一对。未核实 | 这两项本来就被忽略 | 登出后控制台设置不应用。`--bare` 明确没有控制台 hooks | 登出后不应用。`--bare` 对 statusLine，那句只点了 hooks。未核实 |

changelog **2.1.336** 的 Added 原文是：

> Added hooks and a status line to the settings that Claude Code applies from an organization managed in Anthropic's Enterprise Admin Console, including hooks already saved in the console

指南要求开发者使用 Claude Code 2.1.336 或更高，VS Code 扩展同版本。更早版本忽略控制台，或只跟随其中一部分。参考页把这两项写得更死：需要 2.1.336 或更高；更早版本忽略它们，并仍使用 connection。不要把前一句收成「2.1.336 之前整份控制台都不存在」。指南没有在那句里点名，模型列表和拒绝规则从哪一版开始跟随。未核实。今天 changelog 点名新补进运行时的，是 hooks 和 status line，包括控制台里已经存下的 hooks。

## 最容易写错的几条缝

两条控制台不要并成一条。server-managed settings 的入口是 **Organization settings > Claude Code > Managed settings**。若在 claude.ai 的 **Desktop 3P** 配了 provider 或 gateway，那一页让你改看 Enterprise Admin Console 指南。它的 JSON 支持 hooks，格式与 `settings.json` 相同。原文写：Because hooks execute shell commands, users approve them first when Claude Code asks for approval。hook configurations 在需要批准的名单里。v2.1.315 起，一部分能显示对话框的交互会话会跳过它直接应用，条件是 Team 或 Enterprise 的 claude.ai 登录，且机器上的 `forceLoginOrgUUID` 没设或包含该组织。别的交互会话仍会问，拒绝则退出。`claude -p`、Agent SDK、VS Code 面板和桌面 Code 标签显示不了对话框，当次运行直接应用。这条路径因此既不是「永远先问」，也不是控制台那句「不先问」。

控制台这条相反。指南 [Add hooks and a status line as JSON](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code#add-hooks-and-a-status-line-as-json) 写：两项都会在开发者的电脑上跑命令。Claude Code applies them as managed settings and doesn't ask the developer first。参考页「Settings that run commands」把这句话又写了一遍。登录时，交互式终端仍可能为网关地址或 provider 的 base URL 要求选择 **Yes, I trust these settings**。那是地址审批。`claude -p` 和 VS Code 扩展对那些地址不询问、直接使用。不要把地址那一次，当成 hooks 也会先问一声。

「已经存下的值也会生效」是升级本身的一次投放。指南写：为这两项保存的值，只要开发者已经是 2.1.336 或更高，就会生效。要检查组织级 JSON，也要检查每个组策略里的 JSON。组策略在 **Organization settings > People > Permission policies** 的 Claude Code 一节。组织级 hook 在 macOS、Linux、Windows 上同样应用。路径因系统而异时，放到该系统开发者所在的组策略。组策略里的 hooks 加到组织级 hooks 上，不是替换。

开发者自己的 `disableAllHooks` 停不了控制台 hooks。Hooks reference 写：用户、项目、本地里的这个键关不掉托管 hooks。settings reference 写：它放在托管设置以外时，status line 收窄到托管值。控制台 status line 按托管设置应用，所以开发者这份开关留不住自己的状态行，也拿不走控制台那一条。组策略里的 `disableAllHooks: true` 才关掉控制台的 hooks 和 status line，以及开发者自己的。电脑上的 hooks 仍会跑。`allowManagedHooksOnly` 让开发者的 hooks 不跑，控制台的仍跑。

status line 的替换是单向的。控制台的换掉开发者的。电脑的不生效，即使控制台没设 statusLine。它在终端里。VS Code 面板没有。控制台被整份忽略时，那句还没进入叠加，电脑自己的状态行还在不在，未核实。

一个读不了的 `PreToolUse` 会让控制台 hooks 一个都不加载。每次启动显示 settings error，开发者可以在没有这些 hooks 的情况下继续。`/status` 的 **Managed settings (remote)** 行仍会点名 `hooks`；启动时的 settings error 才说明读失败。钩子内部的拼写错误，例如 `onfailure`，或 matcher 拼错，不会警告。要专门测一条应当拦住的改动。这一失败会不会把电脑上的 hooks 一起卸掉，指南只说「your hooks」，未核实。statusLine 没有被写进这句失败，夹具仍让它落地。

hook 回答 `allow` 时，除非已有 deny 或 ask 规则匹配，Claude Code 不询问开发者就执行。JSON 里的 `sandbox.enabled` 不会打开 sandbox。没有别的设置打开时，被放行的 Bash 在 sandbox 外。要打开 sandbox，在 **Allowed egress hosts** 列出主机且没有 `*` 项，或用电脑上的托管设置。原生 Windows，或 sandbox 无法启动时，被放行的 Bash 仍在外面，哪边把 sandbox 打开都一样。开发者自己排除出 sandbox 的命令也在外面。

JSON 与 `managed-settings.json` 格式相同，但只应用一份固定列表，其余键被忽略。除了 `hooks` 和 `statusLine`，没有设置可以跑命令或授予权限。`permissions.allow`、默认权限模式、`forceLoginOrgUUID`、`requiredMinimumVersion`、`cleanupPeriodDays`，以及 `disableWorkflows: false` 这种放宽开关，都不生效，也不能用来登录、选 provider 或选模型。

这不是安全边界。指南和参考页都写了 client-side control, not a security boundary。开发者登出，或用 `claude --bare` 启动，就没有控制台 hooks。`--bare` 会不会同时丢掉 statusLine 和 connection，那句只点了 hooks，未核实。要同时堵住登出和 `--bare`，用电脑上的托管设置强制登录。控制台自己不能强制登录。`forceLoginOrgUUID` 让电脑跟随控制台并拒绝别的组织，它本身不要求已经登录。`enforceAnthropicSignIn` 才要求云 provider 或 gateway 上的会话处于登录状态。

`allowedAdminConsoleOrgUUIDs` 是 2.1.336 的托管键。changelog 写：登录后应用该 Enterprise Admin Console 组织的设置，并且与 `forceLoginOrgUUID` 不同，仍允许 API key 和 token。指南写：它需要 2.1.336 或更高，更早版本忽略它，于是电脑忽略控制台。`forceLoginOrgUUID` 还在时，这个键被忽略。它不能用来让「没在 `forceLoginOrgUUID` 里点名」的电脑接受组织命令。settings reference 今天还没有这个键。

[11 月 10 日](https://cfireworks.github.io/2026/11/10/2026-11-10-configchange-gate/) 写过：server-managed settings 到达或刷新时，`ConfigChange` 不跑。今天的 server-managed settings 页和 `settings.md` 仍是这一句，对象是 claude.ai 控制台和 MDM / 注册表。Enterprise Admin Console 这份设置刷新时开不开火，我打开的控制台专页没写。未核实。不要把 11 月 10 日那句直接抄到这条路径上。

同版本还有别的改动，这里不展开。和今天有关、但不是论点的一句是：托管 hooks、托管 MCP servers 和 credential helpers，不再拿到 Enterprise Admin Console 组织设置的 `ANTHROPIC_BASE_URL`。参考页写，2.1.336 之前这些程序会拿到网关地址。程序需要这个地址时，写进电脑上的托管 `env`。

## 升版本之前先翻已经存下的 JSON

升到 2.1.336 之前，先看组织级 Claude Code JSON，再看每个组策略里已经保存的 `hooks` 和 `statusLine`。升级再登录，就是一次投放。不要等部署新的 `managed-settings.json` 才发现审计脚本已经在跑。

用 `/status` 看实际落地了什么。**Setting sources** 里出现 `Enterprise managed settings (remote)`，那是控制台设置的名字。**Managed settings (remote)** 行会点名从 JSON 里拿下的、会跑命令的设置。它在 hooks 读失败时仍点名 `hooks`。启动时的 settings error 才是失败。不接受组织命令时，行里会给出 `runs commands only from the organization whose commands ran here first`。

要关控制台 hooks，用组策略里的 `disableAllHooks: true`。开发者文件里的同名键关不掉。只留托管 hooks 时用 `allowManagedHooksOnly`。

强制登录写在电脑上的托管设置里。开发者还要用 API key 或 token 时，用 `allowedAdminConsoleOrgUUIDs`。`forceLoginOrgUUID` 会让带 `ANTHROPIC_API_KEY`、`ANTHROPIC_AUTH_TOKEN` 或 `apiKeyHelper` 的会话起不来。挡住旧客户端的 `requiredMinimumVersion` 也写在电脑上，指南的例子是 `"2.1.336"`。写进控制台 JSON 会被忽略。`stable` 大约比 `latest` 晚一周，Homebrew 的 cask 和文档里的 apt、dnf、apk 走 `stable`。频道还没到这一版时，这两项继续被忽略。

hook 用完整路径加 `args`，Claude Code 会直接启动程序，不走 shell。控制台只下发设置，不安装程序。程序缺失且 `onFailure` 为 `block` 时，匹配到的工具调用会被拦住。先在一个组策略里试。专门测应当拦住的那条路径。拼写错误不会警告。

需要 sandbox 时，不要指望 JSON 里的 `sandbox.enabled`。用 **Allowed egress hosts**，或电脑上的托管设置。hook 程序也不要默认能拿到控制台的网关地址。

**Gateway-managed Claude Code** 若打开、使用 Interactive sign-in、且没有 identity provider，开发者在 Claude Code 里跑过 `/login` 之后，走的是网关自己的设置。这两项在任何电脑上都不应用。控制台没显示这个开关时，它是关的。有 identity provider 时，这个开关在终端里不改变什么。

指南里的形状是这样。下面这段是文档里的例子，我没有在组织里下发，也没有跑过这个程序：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit|NotebookEdit",
        "hooks": [
          {
            "type": "command",
            "command": "/usr/local/bin/license-scan",
            "args": ["--stdin"],
            "onFailure": "block"
          }
        ]
      }
    ]
  }
}
```

## 夹具走的是文档，不是控制台

`python3 demos/admin-console-hooks-statusline/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。没有登录企业控制台，没有跑 Claude Code，没有把脚本放进 settings。

版本门是 `version_tuple(spec["version"]) >= (2, 1, 336)`。低于这道门、电脑又在跟随控制台时，两项保持 0，`console_connection=1`。30 天锁在旧版本上也不改 connection：参考页先写更早版本仍使用 connection，再在 2.1.336 的「接受命令」一节里写 JSON 含 hooks 则不用 connection。2.1.336 和 2.1.337 在接受命令时把两项记成托管落地，`asked_developer` 保持 0。审批对话框没有被模拟。

| 夹具 | 断言 |
| --- | --- |
| `old_version_still_connection` | `2.1.335`。两项不应用。`console_connection=1`。`asked_developer=0` |
| `v336_apply_without_asking` | 两项落地。`landed_as_managed=1`。`apply_without_asking=1`。不模拟审批对话框 |
| `developer_disable_all_hooks` | 控制台 hooks 和 statusLine 仍是 1。开发者自己的是 0 |
| `signed_out` | `follow_basis=not_signed_in`。两项和 connection 都是 0 |
| `bare` | 控制台 hooks 是 0。statusLine、connection、开发者 hooks 为 `unverified` |
| `thirty_day_lock` | 两项不应用。JSON 含 hooks，所以 `console_connection=0` |
| `statusline_only_when_rejected` | statusLine 不应用。没有 hooks 键时，connection 惩罚没有被写成事实，值是 `unverified` |
| `force_login_both_hooks` | 点名组织后，30 天锁不再拒绝。电脑 hooks 和控制台 hooks 都跑。电脑 statusLine 是 0，控制台的是 1 |
| `group_policy_disable_all` | 控制台和开发者的 hooks、status line 关掉。电脑 hooks 仍是 1 |
| `group_hooks_add` | 组织级 1 只加组策略 1 只，`console_hooks_scheduled=2` |
| `unreadable_pretooluse` | 控制台 hooks 为 0。`settings_error=1`。`status_names_hooks=1`。`session_continues=1`。电脑 hooks 为 `unverified` |
| `managed_without_naming_ignores_console` | 整份忽略控制台。电脑 hooks 仍是 1。电脑 statusLine 为 `unverified` |
| `allowed_admin_uuid_does_not_accept_commands` | 电脑会跟随控制台，`allowed_admin_changed_accept=0`，命令仍被 30 天锁拒绝，connection 为 0 |
| `policy_helper_ignores_console` | 两个组织键都在，控制台仍被忽略 |
| `gateway_managed_neither_applies` | 两项和 connection 都不从控制台来 |
| `hook_allow_outside_sandbox` | `silent_run=1`，`sandbox_from_json=0`，Bash 在 sandbox 外 |
| `minimum_version_on_computer` | 电脑上的 `2.1.336` 挡住 `2.1.335`。JSON 里的同名键 `applied=0` |
| `not_server_managed_dialog` | `path=enterprise_admin_console`。`copied_approval_dialog_onto_console=0` |

## 先问这只闸是从哪条来源进来的

控制环里的闸门，要同时问事件名和来源。企业控制台里已经存着的 hooks，从 2.1.336 起会在登录、版本门和「接受组织命令」都通过之后，按托管设置落地，而且不会先问。开发者自己的 `disableAllHooks` 关不掉。登出或 `claude --bare` 可以让控制台 hooks 不在。指南把这叫做客户端控制，不是安全边界。电脑上的托管 hooks，以及 claude.ai 那条带审批对话框的 server-managed settings，都不是今天这条 changelog 才开始存在的。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.336](https://github.com/anthropics/claude-code/releases/tag/v2.1.336)
* [Manage Claude Code in the terminal from the Enterprise Admin Console](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code)
* [Add hooks and a status line as JSON](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code#add-hooks-and-a-status-line-as-json)
* [How Claude Code in the terminal applies your console settings](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code-reference)
* [Settings that run commands](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code-reference#settings-that-run-commands)
* [Server-managed settings](https://code.claude.com/docs/en/server-managed-settings)
* [Security approval dialogs](https://code.claude.com/docs/en/server-managed-settings#security-approval-dialogs)
* [Disable or remove hooks](https://code.claude.com/docs/en/hooks#disable-or-remove-hooks)
* [别把打断这一轮当成还能走 Stop](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)
* [别把改 settings 当成已经生效](https://cfireworks.github.io/2026/11/10/2026-11-10-configchange-gate/)

## 讨论

你的企业控制台 JSON 里，是不是已经存着一只还没当运行时看的 `PreToolUse`？我没有登录过企业控制台。夹具按 2026-12-04 08:31:13–08:31:14 打开的 changelog 和控制台专页模拟，不探测本机 Claude Code 版本。
