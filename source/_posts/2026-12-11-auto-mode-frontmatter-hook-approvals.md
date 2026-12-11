---
title: "别把技能里的钩子批准当成 auto 模式会认：2.1.345 起 auto 忽略 skills、commands、agents 钩子的批准，settings 和 plugins 里的钩子仍能批准"
date: 2026-12-11 10:00:00
updated: 2026-12-11 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - auto mode
  - hooks
  - 权限模式
  - 控制环
description: "不要把技能、自定义命令或 agent 的 frontmatter 钩子返回了 allow，当成 auto 模式里这次调用已经被放行。Claude Code 2.1.345 起，auto 模式忽略来自 skills、commands、agents 的钩子批准；写在 settings 和 plugins 里的钩子仍然可以批准。"
draft: false
---

你写了一个技能，frontmatter 里放了个 PreToolUse 钩子，对某类命令返回 `permissionDecision: "allow"`，指望 auto 模式里少些阻碍。升到 2.1.345 之后，这个 allow 不再算数。

不要把「技能、自定义命令或 agent 的 frontmatter 钩子返回了 allow」当成「auto 模式里这次调用已经被放行」。Claude Code 2.1.345 起，auto 模式忽略来自 skills、commands、agents 的钩子批准；写在 settings 和 plugins 里的钩子仍然可以批准。判断一个钩子的批准算不算数，先看它写在哪里，再看当前是不是 auto 模式。

我在 2026-12-11 08:32（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.345`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（**2.1.345**，December 10, 2026）、[v2.1.345](https://github.com/anthropics/claude-code/releases/tag/v2.1.345)（`published_at` `2026-12-10T22:04:55Z`，北京时间 2026-12-11 06:04:55，不是 draft，也不是 prerelease；前一条 [v2.1.341](https://github.com/anthropics/claude-code/releases/tag/v2.1.341) 是 `2026-12-09T20:25:55Z`，中间没有 v2.1.342–344）以及 Hooks、Skills、Subagents、Settings、Permissions、Permission modes。没有跑过 Claude Code。夹具是本地模拟。

控制环弧 A。[昨天](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱的文件读边界：谁在读，读的是哪一类。今天回到决策闸：auto 模式里，谁的批准算数。

<!-- more -->

## 返回了 allow，也不等于这次已经被放行

changelog **2.1.345** Changed 的原文是：

> Changed auto mode to ignore approvals from hooks of skills, commands and agents; hooks in your settings and plugins can still approve

主语是 auto mode。被忽略的是 approvals，来源是 hooks of skills, commands and agents。仍能批准的是 hooks in your settings and plugins。

这句今天只出现在 changelog 和 [release 正文](https://github.com/anthropics/claude-code/releases/tag/v2.1.345)里。我打开的 [Hooks reference](https://code.claude.com/docs/en/hooks)、[Permissions](https://code.claude.com/docs/en/permissions)、[Permission modes](https://code.claude.com/docs/en/permission-modes) 里没有对应说明。参考页目前没有这一条，以 changelog 为准。

作者的判断，不是页上的句子：技能、命令、agent 是最容易被分享和复制的东西。从仓库拉下来、从别人的配置拷过来、让 Claude 自己写一个，frontmatter 可以带着钩子，钩子可以返回 allow。auto 模式若认这种批准，一个被调用的技能就能替分类器放行。2.1.345 按「钩子写在哪里」区分信任。settings 是你自己或项目写的配置，plugins 经过安装，frontmatter 钩子跟着内容走。[Permission modes](https://code.claude.com/docs/en/permission-modes) 写，Claude Code v2.1.283 起，auto mode 是交互式终端和 VS Code 的内置起始权限模式。所以这条变化落在默认体验上。changelog 没有写「为什么」，上面是判断。

```mermaid
flowchart TD
  Call["一次工具调用"] --> Hook{"某个钩子返回了 allow"}
  Hook -->|否| Other["不是这句的对象"]
  Hook -->|是| Mode{"当前是 auto 模式吗"}
  Mode -->|否| NotNamed["这次变化未点名"]
  Mode -->|是| Where{"钩子写在哪"}
  Where -->|"skill、command、agent 的 frontmatter"| Ignore["批准被忽略"]
  Where -->|"settings 或 plugin"| Still["仍可批准"]
```

「接下来怎么走」没有画进去。changelog 只写 ignore approvals，没有写被忽略之后是交给分类器、弹出提示，还是直接拒绝。那一步标未核实。settings 和 plugin 上的批准，仍要过文档里已经写明的 deny、ask 规则，以及「任何模式都不会自动放行」的那几类动作。这是既有规则，不是 2.1.345 新写的句子。

同版本还有两道相邻的闸，点到为止。一条是 auto 模式把沙箱里的 Bash 命令也按普通命令检查：`sandbox.autoAllowBashIfSandboxed` 不再批准它们，对全部 `Bash` 的 ask 规则同样会问。另一条是 tool、permission、Stop 钩子的输入多了 `model` 和 `context_window.context_window_size`。两句都和「谁的批准算数」无关，这里不展开。

## 先看钩子写在哪

[Hook locations](https://code.claude.com/docs/en/hooks#hook-locations) 用位置决定范围。下表左边是那张表，右边是 2.1.345 在 auto 模式下怎么对待这个位置的批准。右边凡是 changelog 没点名的，都标未核实。

| 钩子写在哪 | 文档里的范围 | auto 模式下，它的批准 |
| --- | --- | --- |
| `~/.claude/settings.json` | 你所有项目 | changelog 说 settings 里的钩子仍能批准 |
| `.claude/settings.json` | 单个项目，可以提交 | 同上，属于 settings |
| `.claude/settings.local.json` | 单个项目，Claude Code 保存设置时会 gitignore | 同上，属于 settings |
| Managed policy settings | 组织范围，管理员控制 | 句子写的是 settings，没有把 managed 单独分出来。未核实 |
| 插件 `hooks/hooks.json` | 插件启用时 | changelog 说 plugins 里的钩子仍能批准 |
| Skill frontmatter | 技能被调用之前不运行；退出会话，或 `/clear`、`/resume` 时移除 | changelog 点名 skills。批准被忽略 |
| Subagent frontmatter | 只在该 subagent 运行期间有效；这里的 `Stop` 会转成 `SubagentStop` | changelog 点名 agents。批准被忽略 |
| 自定义命令的 frontmatter | Hook locations 没有单独一行。Skills 页写 `.claude/commands/` 接受同一套 frontmatter，除了 `name` 和 `paths` | changelog 点名 commands。批准被忽略。commands 是否就指这些文件，句子没有再定义，见下一节 |
| 插件里的 skill，frontmatter 自带 hooks | 在 `strictPluginOnlyCustomization` 锁住 hooks 时，插件 skill 仍可以保留自己的 frontmatter 钩子 | 算 skills 还是 plugins，changelog 没写。未核实 |
| mod 的 `tool.check` | 这不是 Hook locations 里的钩子 | changelog 没点名。未核实 |

[Settings reference](https://code.claude.com/docs/en/settings-reference#strictpluginonlycustomization-hooks) 的 `strictPluginOnlyCustomization.hooks` 已经把三类东西分开列：user、project、local 的 settings 钩子会停；skills、custom commands、agents 的 frontmatter 钩子会停；managed settings 和插件钩子继续跑。changelog 的 skills, commands and agents 对上了这页的 frontmatter 那一组，settings 和 plugins 对上了仍能批准的那一侧。这是两页的对照。changelog 用的词是 commands，这页用的是 custom commands。我没有把两个词合成一个新定义。

技能钩子还有一条已经写明的时间窗。[Hooks in skills and agents](https://code.claude.com/docs/en/hooks#hooks-in-skills-and-agents) 写，技能钩子在你或 Claude 调用该技能之前不运行。所以即使在 2.1.345 之前，技能 frontmatter 里的 allow 也只在技能被调用之后才存在。2.1.345 改变的是：调用之后，auto 模式也不再把这份批准算进去。

## allow、deny、ask，句子只讲了批准

钩子返回「放行」至少有两种已经写在参考页上的形状。changelog 的 approvals 指哪一种，或者两种都指，页上没写。未核实。

PreToolUse 的 `permissionDecision: "allow"`：[Hooks reference](https://code.claude.com/docs/en/hooks#pretooluse-decision-control) 写，它跳过权限提示，例外包括任何模式都不会自动放行的动作，以及网络路径上的读取。deny 规则和 ask 规则仍会评估，不看钩子返回什么。

PermissionRequest 的 `decision.behavior: "allow"`：同一页写，`"allow"` 授予这次权限。钩子不能批准一条 deny 规则已经拒绝的调用，除非 mod 在文档写明的那种设置下覆盖了规则。

| 决定 | 写在 skill、command、agent 的 frontmatter 里 | changelog 2.1.345 怎么说 |
| --- | --- | --- |
| allow，不论是上面哪一种字段 | 这是 approvals 最直接的读法 | auto 模式忽略。被忽略之后怎么走，未核实 |
| deny | 句子只讲 approvals | 没写。按「只忽略批准」推断，deny 仍生效。这是推断 |
| ask | 同上 | 没写。同样只是推断 |
| 非 auto 模式里的 allow | 句子只点名 auto mode | 未核实 |

settings 和 plugins 里的 allow，changelog 写仍能批准。既有的例外没有被这句撤掉。Permissions 的 [Precedence among rules, hooks, and mods](https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods) 写，PreToolUse 的决定不绕过权限规则：匹配的 deny 拦住，匹配的 ask 仍提示。这一段点名的覆盖范围是 settings 文件和插件 `hooks/hooks.json`。它没有把 frontmatter 钩子写进去。frontmatter 上的 deny、ask 是否同一套优先级，回到上表，保持为推断。

## 最容易混的几件事

第一件：技能 frontmatter 的 `allowed-tools` 是另一套机制。Skills 页写，技能被调用之后，这个字段让列出的工具暂时不用再问你。它的限制里有一条专门写 auto mode：分类器仍可以拦住 `allowed-tools` 里列出的 Bash 或 PowerShell 命令。这是工具预批准，不是钩子返回的 allow。2.1.345 这句没有提到 `allowed-tools`。两套不要并成一件事。

第二件：插件里的 subagent 没有 hooks 字段可用。[Subagents](https://code.claude.com/docs/en/sub-agents) 写，出于安全，插件 subagent 不支持 `hooks`、`mcpServers`、`permissionMode`，加载时这些字段被忽略。插件作者要把钩子放在插件的 `hooks/hooks.json`，那份钩子在插件启用时生效，不限于这个 subagent 内部。`hooks/hooks.json` 属于 changelog 说仍能批准的 plugins。插件 subagent 的 frontmatter 里则没有一份钩子批准可供忽略。

第三件：deny 和 ask 规则优先于钩子的 allow。这是上一节那条优先级，覆盖 settings 和插件钩子。auto 模式里，settings 钩子返回了 allow，一条匹配的 deny 仍然拦住。changelog 的 can still approve 没有写成「可以压过 deny」。

第四件：按模式限制钩子批准，plan mode 早就有过一次。[Hook approvals in plan mode](https://code.claude.com/docs/en/permissions#hook-approvals-in-plan-mode) 写，plan mode 下，除了 `ExitPlanMode`，PreToolUse 的 `"allow"` 对文件编辑和其他非只读调用没有效果。你得到的提示、拦截或批准，和没有这个钩子时一样；钩子返回的 `updatedInput` 仍会应用。2.1.345 是另一条按模式划的线：对象换成 auto mode，来源收成 skills、commands、agents 的钩子。两句不要合成「所有模式都不认 frontmatter 钩子」。非 auto 模式，changelog 没写。

第五件：`/hooks` 能看来源，但菜单举例没有把技能单独写出来。Hooks reference 写，这个只读列表会标出钩子来自哪里，例子是 user settings、project settings、local settings、插件或当前会话。另有一句写在 ask 提示上：`[settings]` 表示来自任意 settings 文件或 agent frontmatter，`[plugin:<name>]` 表示插件，`[skill]` 表示技能 frontmatter。那是 `"ask"` 的标签，不是 2.1.345 的批准规则。升级后先用 `/hooks` 对一下每条钩子的位置，再决定这份 allow 在 auto 模式里还算不算。

## 升级之后，先问钩子写在哪

升级到 2.1.345 之后，检查那些靠 frontmatter 钩子 allow 放行的技能和 agent。在 auto 模式里，它们可能开始被分类器拦住，或者重新弹出提示。changelog 没写被忽略之后的下一步，所以这里用「可能」。我没有在 Claude Code 里见过这次变化。

确实要让钩子的批准算数，把逻辑移到 settings 或插件的 `hooks/hooks.json`。这一步扩大了作用范围。技能钩子只在技能被调用之后存在，离开会话或 `/clear`、`/resume` 就移除。subagent 的 frontmatter 钩子只在那个 subagent 运行期间有效。写进 settings 之后，同一条 PreToolUse 会在会话里更宽的地方触发。插件钩子则在插件启用时生效，不限于某一个技能。

下面两份都是参考页上的形状，不是我在 Claude Code 里保存过的文件。技能这一份，auto 模式不把它的 allow 当成批准：

```yaml
---
name: ship-it
description: 技能 frontmatter 里的 PreToolUse，形状来自 Hooks reference
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: '"${CLAUDE_PROJECT_DIR}"/scripts/allow-npm-test.sh'
---
```

脚本若要表示批准，按 PreToolUse 的返回形状打印：

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "allow"
  }
}
```

同一条钩子写进用户或项目 settings，changelog 说这份批准仍然算数。deny 和 ask 规则仍会评估：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PROJECT_DIR}\"/scripts/allow-npm-test.sh"
          }
        ]
      }
    ]
  }
}
```

想稳定放行某一类已经写窄的操作，用 `permissions.allow`，并留意 auto 模式会丢掉宽泛规则。决策顺序写，进入 auto mode 时，授予任意代码执行的宽泛 allow 会被丢掉，其中包括整份 `Bash(*)`、`PowerShell(*)`、通配的解释器、只跟一个通配符的包装命令、以通配符开头的 shell 规则、一部分通配路径、包管理器的 run 命令，以及 `Agent` 和 `Monitor` 的 allow。`Bash(npm test)` 这种窄规则继续有效。离开 auto 模式后，丢掉的规则会恢复。权限规则和钩子批准是两套东西。一条窄的 allow 规则留在规则表上，并不等于技能 frontmatter 里的 allow 重新生效。

```json
{
  "permissions": {
    "allow": ["Bash(npm test)"]
  }
}
```

## 夹具只模拟 changelog 里已经写死的那一句

`python3 demos/auto-mode-frontmatter-hook-approvals/run_demo.py` 在本地把这句的格子走了一遍。我在 2026-12-11 跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 hooks_executed=0`。没有网络，没有启动 Claude Code，没有执行任何钩子。

下面两行是脚本里的返回。第一行是 auto 模式里 skill、command、agent 的 allow。第二行是句子没点名的来源，包括 mod：

```python
return {"hook_approval_counts": "no", "outcome": "approval_ignored",
        "note": "what happens next (classifier, prompt, deny) is not stated"}
return {"hook_approval_counts": "unverified", "outcome": "source_not_named", "note": ""}
```

夹具把 managed settings 和 user、project、local、plugin 放在同一组里，因为句子写的是 settings。它没有为 managed 单列一个用例。正文仍把 managed 标为未核实：句子没有把 managed 从 settings 里分出来，也没有写明它一定算在里面。

| 夹具 | 断言 |
| --- | --- |
| `auto_skill_hook_allow` | auto，技能钩子 allow。`approval_ignored` |
| `auto_command_hook_allow` | auto，命令钩子 allow。`approval_ignored` |
| `auto_agent_hook_allow` | auto，agent 钩子 allow。`approval_ignored` |
| `auto_user_settings_hook_allow` | 用户 settings。`hook_can_still_approve` |
| `auto_project_settings_hook_allow` | 项目 settings。`hook_can_still_approve` |
| `auto_plugin_hook_allow` | 插件钩子。`hook_can_still_approve` |
| `auto_skill_hook_deny` | 技能钩子返回 deny。`not_an_approval`。句子只讲批准 |
| `manual_skill_hook_allow` | 模式不是 auto。`not_this_change` |
| `auto_mod_approval` | 来源是 mod。`source_not_named` |

## 批准要问两件事

钩子的批准算不算数，要问两件事：钩子写在哪里，当前是不是 auto 模式。2.1.345 起，skills、commands、agents 的钩子批准在 auto 模式里被忽略；settings 和 plugins 里的钩子仍能批准。技能 frontmatter 里那个 allow，不再替这次调用放行。approvals 具体指哪一种字段、被忽略之后怎么走、frontmatter 的 deny 和 ask 是否照旧、插件 skill 的 frontmatter 算哪一侧、managed settings 算不算 settings，都保持未核实。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.345](https://github.com/anthropics/claude-code/releases/tag/v2.1.345)
* [Hook locations](https://code.claude.com/docs/en/hooks#hook-locations)
* [Hooks in skills and agents](https://code.claude.com/docs/en/hooks#hooks-in-skills-and-agents)
* [PreToolUse decision control](https://code.claude.com/docs/en/hooks#pretooluse-decision-control)
* [PermissionRequest decision control](https://code.claude.com/docs/en/hooks#permissionrequest-decision-control)
* [strictPluginOnlyCustomization.hooks](https://code.claude.com/docs/en/settings-reference#strictpluginonlycustomization-hooks)
* [Pre-approve tools for a skill](https://code.claude.com/docs/en/skills#pre-approve-tools-for-a-skill)
* [Precedence among rules, hooks, and mods](https://code.claude.com/docs/en/permissions#precedence-among-rules-hooks-and-mods)
* [Hook approvals in plan mode](https://code.claude.com/docs/en/permissions#hook-approvals-in-plan-mode)
* [How auto mode evaluates actions](https://code.claude.com/docs/en/permission-modes#how-auto-mode-evaluates-actions)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你的技能或 agent 的 frontmatter 里，有没有一条 PreToolUse 在返回 `"allow"`？升到 2.1.345 之后，auto 模式里它还在不在替那次调用放行？我没有在 Claude Code 里见过这次忽略。夹具按 2026-12-11 08:32（Asia/Shanghai）打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
