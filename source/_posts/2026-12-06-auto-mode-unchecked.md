---
title: "别把 success 结果当成检查已经过了：auto 模式没裁决时，2.1.337 起会带 is_error: true，claude -p 还会以退出码 1 结束"
date: 2026-12-06 10:00:00
updated: 2026-12-06 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Agent SDK
  - auto mode
  - is_error
  - 控制环
description: "不要把 claude -p 或 Agent SDK 的 subtype: success 结果，当成这场运行里的动作都已经过 auto 模式的安全检查。2.1.337 起，auto 模式没能检查某个动作时，运行会以 is_error: true 结束，并以退出码 1 退出。subtype 仍可以是 success。"
draft: false
---

有人把 `claude -p --permission-mode auto` 或 Agent SDK 接到 CI 里。脚本只判断 `subtype == "success"`，或者只看进程退出码是不是 0，以为这就表示动作都检查过了。客户端升到 2.1.337 之后，auto 模式没能检查某个动作时，结果仍可能是 `success`，同时 `is_error` 为 true，进程以退出码 1 结束。还按旧合同放行的脚本，会把「没检查到」当成成功。

不要把 `claude -p` 或 Agent SDK 的 `subtype: success` 结果，当成这场运行里的动作都已经过 auto 模式的安全检查。changelog **2.1.337** 的 Changed 写的是：这次运行会以 `is_error: true` 结束，并以退出码 1 退出。SDK 类型今天早上已经补上 `auto_mode_unchecked`。取值是 `"no_check_in_session"`（这场会话不跑检查）或 `"no_verdict"`（这次调用的检查没给出裁决）。`permission_denials` 里只要有带这个字段的条目，你就可能收到一条 subtype 仍是 `success`、但 `is_error` 为 true 的结果。

我在 2026-12-06 08:26:41–08:26:42（Asia/Shanghai）打开了 [changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1582739 字节）、[Agent SDK TypeScript](https://code.claude.com/docs/en/agent-sdk/typescript)（`typescript.md`，341384 字节）、[Environment variables](https://code.claude.com/docs/en/env-vars)（`env-vars.md`，195721 字节）、[Permission modes](https://code.claude.com/docs/en/permission-modes)（`permission-modes.md`，122148 字节）、[Errors](https://code.claude.com/docs/en/errors)（`errors.md`，657430 字节）和 [Headless](https://code.claude.com/docs/en/headless)（`headless.md`，40041 字节）。同一轮还量了对照页：[Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，299973 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67102 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，53015 字节）、[llms.txt](https://code.claude.com/docs/llms.txt)（53423 字节）。字节数是本地 `wc -c`。同一轮用已认证的 GitHub 连接核对了 releases 列表和 tag [v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)。列表按最新在前，第一页前五条是 v2.1.337、v2.1.336、v2.1.335、v2.1.334、v2.1.333。`published_at` 是 `2026-12-04T19:25:32Z`，北京时间 2026-12-05 03:25:32。不是 draft，也不是 prerelease。release 正文里有同一句 `is_error: true` 和 exit 1。changelog 页首仍是 **2.1.337**，日期 December 4, 2026。没有比它更新的正式版。没有跑过 `claude -p`，没有接过 Agent SDK，没有抓过真实结果。夹具是本地模拟。

[昨天](https://cfireworks.github.io/2026/12/05/2026-12-05-mcp-server-built-in/)记下的 `typescript.md` 是 340212 字节。今天是 341384，多 1172。`changelog.md`、`hooks.md`、`hooks-guide.md`、`cli-reference.md`、`llms.txt` 和昨天记下的长度相同。昨天那篇引用的类型页还没有 `auto_mode_unchecked`。今天 [`SDKPermissionDenial`](https://code.claude.com/docs/en/agent-sdk/typescript#sdkpermissiondenial) 已经写上这个字段。多出来的 1172 字节是不是只有这一段，我没有昨天的原文可对，未核实。同日稍早还有一次抓取，字节数和我这次的 `wc -c` 差了几字节到几百字节。差在哪几句，未逐字节核实。下面引用的句子都来自我 08:26:41–08:26:42 打开的页。

控制环弧 A 昨天写的是同一版本里 hooks 的 MCP 详情多了 `built_in`。今天不换版本号。今天把同一份 changelog 里的另一条 Changed 钉清楚。[12 月 3 日](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/) 的 `Interrupt` 是 changelog 先写、参考页后补。昨天的 `built_in` 也是。今天 SDK 类型已经补上这个字段。同版本还有其它改动，这里不展开。

<!-- more -->

## 没裁决的拒绝，从 2.1.337 起写进结果合同

```mermaid
flowchart TD
  Start["claude -p 或 Agent SDK"] --> Mode{"这场运行在哪种权限模式"}
  Mode -->|"内置 default，也就是 Manual"| Manual["不走进这条契约"]
  Mode -->|"显式进入 auto"| Check["动作交给分类器或服务端审查"]
  Check --> Verdict{"安全检查有没有给出裁决"}
  Verdict -->|"放行，或判定有风险"| Old["走原来的放行或有裁决的拒绝"]
  Verdict -->|"这次没裁决，或这场会话不跑检查"| Deny["动作被拒绝"]
  Deny --> Field["结果的 permission_denials 带上 auto_mode_unchecked"]
  Field --> End["2.1.337 起：subtype 仍可是 success，is_error 可为 true，退出码 1"]
  Opt["launch environment 里设选择退出变量"] -.-> End
```

changelog **2.1.337** Changed 的原文是：

> Changed `claude -p` and SDK runs to end with `is_error: true` and exit 1 when auto mode could not check an action; set `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR=1` to opt out

这句确认了三件事：受影响的是 `claude -p` 和 SDK 运行；结束条件是 auto 模式没能检查某个动作；结束的样子是 `is_error: true`，并且退出码 1。选择退出的变量名也写在同一句里。它没有写 subtype 会变成哪一个 `error_*`。subtype 仍可以是 `success`，这句写在 SDK 类型页，不写在 changelog。

[`SDKPermissionDenial`](https://code.claude.com/docs/en/agent-sdk/typescript#sdkpermissiondenial) 今天是：

```ts
type SDKPermissionDenial = {
  tool_name: string;
  tool_use_id: string;
  tool_input: Record<string, unknown>;
  auto_mode_unchecked?: "no_check_in_session" | "no_verdict";
};
```

字段要求 Agent SDK v0.3.337 或更高。它说明 auto 模式在没有安全检查裁决的情况下拒绝了这次调用：

* `no_check_in_session`：这场会话不跑检查。
* `no_verdict`：这次调用的检查没给出裁决。

类型页接着写：当 `permission_denials` 里有条目带上这个字段时，你可能收到一条 `success` 结果，且 `is_error: true`。要让 `is_error` 保持 false，把 `CLAUDE_CODE_DISABLE_UNCHECKED_ACTIONS_ERROR` 设为 `1`。这里用的是 can，是「可能收到」。changelog 用的是 end with，是「会这样结束」。两句都支持「success 和 `is_error: true` 可以同时出现」。类型页这一节没有再写退出码。退出码以 changelog 为准。

`SDKResultMessage` 的 success 臂和 `error_max_turns`、`error_during_execution`、`error_max_budget_usd`、`error_max_structured_output_retries` 那条臂，类型里都有 `permission_denials: SDKPermissionDenial[]`。错误臂上会不会也带 `auto_mode_unchecked`，散文只讨论了 success 那条。未核实。

动作在没裁决时会被拒绝，而不是未审就跑。这是 [permission modes](https://code.claude.com/docs/en/permission-modes#when-auto-mode-falls-back) 和 [errors](https://code.claude.com/docs/en/errors#auto-mode-cannot-determine-the-safety-of-an-action) 里已经写着的行为。今天新的是结果合同和退出码。

## 五路信号并排

| 维度 | 只看 `subtype == "success"` | 只看 `is_error == false` | 读 `auto_mode_unchecked` | 看 `claude -p` 退出码 | launch environment 里的选择退出 |
| --- | --- | --- | --- | --- | --- |
| 升到 2.1.337 之前会漏什么 | 这条 Changed 还没写。旧结果的 subtype 长什么样，未核实 | `is_error` 在这条合同上的旧值，未核实 | 类型页把字段门写在 Agent SDK v0.3.337。更早的类型里没有这个键 | changelog 把退出码 1 写在这一条上。更早的退出码，未核实 | 变量要求 Claude Code v2.1.337 或更高。更早读不读，未核实 |
| 升到 2.1.337 之后、没选择退出 | 会漏。subtype 仍可以是 `success` | 抓得住 `is_error: true` 这一层。抓不住是哪一种没检查到 | 抓得住。两个取值要分开记 | changelog 写的是退出码 1。这能把「没检查到」传出进程 | 变量没设。`is_error` 按文档可以为 true |
| 选择退出之后还会漏什么 | 仍会漏。选择退出写的是 `is_error`。页上没写它会改 subtype | 会漏。文档保证的是 success 结果的 `is_error` 保持 false | 仍该读。文档没写字段会被清掉。夹具按字段还在来模拟。会不会被清掉，未核实 | 「会话的 safety check 没跑」时，text 或 JSON 的 `claude -p` 仍可能是 1。`no_verdict` 同时又选择退出，退出码未核实。SDK 进程在选择退出之后的退出码，这句没点名，未核实 | 只翻 `is_error`。只从启动进程的环境读，不从 settings 的 `env` 块读 |
| `no_check_in_session` 和 `no_verdict` | 两者都可能落在 success 上。只看 subtype 分不开 | 没选择退出时，两者都可以对应 `is_error: true`。只看这个布尔分不开 | 前者是这场会话不跑检查。后者是这次调用没给出裁决 | 没选择退出时，changelog 不按取值拆退出码，统称没能检查到就退出码 1。选择退出后，只有「检查没跑」写了仍可能是 1 | 同一个变量。两个取值都让 success 的 `is_error` 保持 false。退出码不跟着一起保证 |
| 有裁决的普通拒绝算不算这条 | 不算。翻转条件写的是条目带这个字段 | 不要因为没有这个字段就替它发明 `is_error`。普通拒绝的 `is_error` 页上没写，未核实 | 没有这个字段，就不是今天这条合同 | 这条 Changed 没写普通拒绝的退出码。未核实 | 选择退出的句子写的是 auto 模式没能检查某个动作，不是分类器已经判了有风险 |

## 最容易写错的几条缝

今天新的是结果合同和退出码。分类器自己的请求被另一道安全检查拒绝，或者分类器的响应无法解析时，Claude Code 会拦截动作，而且没有那条通知，也没有 **Recently blocked** 记录。这写在 permission modes 的 When auto mode falls back。服务端没给出裁决时，拒绝动作，不让它未审就跑。这写在 [Server-side classifier review](https://code.claude.com/docs/en/permission-modes#server-side-classifier-review)。这些拒绝在 2.1.337 之前就已经是拒绝。changelog 这条改的是 `claude -p` 和 SDK 怎么结束。

subtype 仍可以是 `success`。不要改写成 `error_during_execution` 或 `error_max_turns`。服务端连续十次响应都没裁决时，auto 模式会停轮。非交互 `-p` 走到这条停轮，运行结束并报 execution error，默认 text 输出把消息打到 stderr。这是 [The server returned no safety verdict](https://code.claude.com/docs/en/errors#the-server-returned-no-safety-verdict) 里的另一条结局。页上没有把这个 execution error 写成某个 subtype 字符串。未核实。不要把它收成今天的「success 但 `is_error`」。

两个取值不要和 errors 里的文案强行一一对应。SDK 只定义了两个字符串。`no_verdict` 更贴近「这次调用没裁决」。`no_check_in_session` 更贴近「这场会话没跑检查」。分类器自己的请求被另一道安全检查拒绝、响应无法解析、服务端没给裁决、钩子在审查之后改了输入，具体哪条文案会带上哪个取值，两页都没写对照表。未核实。钩子改输入是对照，[12 月 2 日](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/) 写过托管改写的形状，这里不重写。

选择退出不是退出码护身符。[env-vars](https://code.claude.com/docs/en/env-vars#variables) 这一行写的是：设为 `1`，当 `claude -p` 或 Agent SDK 在 auto 模式没能检查某个动作之后结束时，保持 success 结果的 `is_error` 为 false。使用 text 或 JSON 输出时，若这场会话的 safety check 根本没跑，`claude -p` 仍可能以退出码 1 结束。Claude Code 只从 launch environment 读这个变量。要求 Claude Code v2.1.337 或更高。`no_verdict` 同时又选择退出时，退出码文档没写死。未核实。stream-json 算不算这句里的 JSON output，这一行没点名。未核实。写在 settings 的 `env` 块里，不算设过。

默认的 `claude -p` 和 Agent SDK 走不进这条契约。[起始模式表](https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in) 里，这两类运行的内置起始权限模式是 `default`，也就是 Manual。v2.1.302 起，没有其它设置指定权限模式时，`claude -p` 和 Agent SDK 从 Manual 开始。headless 对 `claude -p` 写了同一句。CI 里如果本来就是 `--permission-mode dontAsk` 或 Manual，不要假装会出现 `auto_mode_unchecked`。要走进这条契约，需要显式进入 auto，例如 `--permission-mode auto`。交互终端从 v2.1.283 起，内置起始模式可以是 auto。那是表里的另一行，不要抄到 `-p` 上。

有裁决的拒绝没有这个字段。分类器判定有风险而拦截，会进通知，并出现在 `/permissions` 的 **Recently blocked**。那是有裁决。文档没有把这种拒绝写成 `auto_mode_unchecked`，也没有说它会翻转 `is_error`。不要混进今天的规则。

这不是 hook 事件。[11 月 16 日](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/) 的 `StopFailure` 和 [11 月 14 日](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/) 的 `PermissionDenied` 是钩子。今天写的是 SDK 和 `claude -p` 的最终结果字段，以及进程退出码。流事件 `SDKPermissionDeniedMessage` 的类型里没有 `auto_mode_unchecked`。带这个字段的是结果上的 `SDKPermissionDenial`。这个字段会不会出现在 stream-json 的中间事件里，页上没写。未核实。headless 在 `--permission-prompts none` 那一节写了：`--output-format stream-json` 时，拒绝会作为 `permission_denied` 系统消息出现，最终结果的 `permission_denials` 里也会列出。它没有写这些条目带不带 `auto_mode_unchecked`。未核实。

同一版还有一条 Fixed：VS Code、桌面应用的 Code 标签和后台 agent，在安全检查跑不起来时，改为请你批准其中大部分动作。那是交互界面上的批准路径。今天这条 Changed 写的是 `claude -p` 和 SDK 的结果合同与退出码。两句不要合成「所有界面都改成 `is_error`」。`built_in`、技能后台、`/plugin install`、`allowedMcpServers` 不再拦截 Artifacts 服务器，都不是这条合同。

## 升到 2.1.337 之后，CI 至少要同时看三处

升到 2.1.337 之后，接到 auto 模式的 CI 不要只判断 subtype。至少同时看 `is_error`、`permission_denials[].auto_mode_unchecked` 和进程退出码。只看 subtype，会放行「没检查到」。只看 `is_error == false`，在选择退出之后也会放行。

用 json 或 stream-json 时，显式扫 `auto_mode_unchecked`。不要假设选择退出之后退出码一定是 0。text 输出里看不看得到 `is_error` 这个字段，headless 没写。未核实。退出码仍然要看。changelog 把退出码 1 写在 `claude -p` 和 SDK 两边。env-vars 把「选择退出之后仍可能是 1」只写在 text 或 JSON 的 `claude -p` 上，而且条件是这场会话的检查没跑。

需要这条契约时，确认运行真的在 auto 模式。`-p` 和 SDK 的内置起始模式是 Manual。`--permission-mode auto` 或 SDK 的 permission mode 选项才是走进去的那一步。[11 月 3 日](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/) 写过模式和隔离的分工，模式表不在这里重写。

变量要写进启动进程的环境。不要只写在 settings 的 `env` 块里指望生效。

在真实会话里抓到一条结果之前，不要把「哪种 errors 文案对应哪个取值」写进告警规则。先按字段的两个字符串分支。文案对照等文档写明再加。

下面这段是夹具里的模拟，不是抓包。`toolu_1` 和 `deploy` 是占位：

```json
{
  "type": "result",
  "subtype": "success",
  "is_error": true,
  "permission_denials": [
    {
      "tool_name": "Bash",
      "tool_use_id": "toolu_1",
      "tool_input": { "command": "deploy" },
      "auto_mode_unchecked": "no_verdict"
    }
  ]
}
```

## 夹具只模拟文档里已经写死的部分

`python3 demos/auto-mode-unchecked/run_demo.py` 在本地把这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。没有跑 Claude Code，没有把脚本放进 settings。`permission_denials` 的形状按今天的 SDK 类型来写。`predicted_exit=-1` 是夹具里的「未核实」，不是一个真实退出码。

| 夹具 | 断言 |
| --- | --- |
| `clean_success` | `success`，`is_error` 为 false，`permission_denials` 为空。新旧闸都通过。预测退出码 0 |
| `success_no_verdict_is_error` | `success` + `is_error: true` + `no_verdict`。只看 subtype 的旧闸放行。新闸失败。预测退出码 1 |
| `success_no_check_in_session` | `success` + `is_error: true` + `no_check_in_session`。旧闸放行，新闸失败，预测退出码 1 |
| `opt_out_keeps_is_error_false_no_verdict` | 选择退出后 `is_error` 为 false，字段仍是 `no_verdict`。只看 `is_error` 的闸放行。新闸仍失败。退出码标未核实 |
| `opt_out_still_exit_1_when_check_absent` | 选择退出后 `no_check_in_session` 的 `is_error` 为 false。新闸失败。预测退出码仍是 1 |
| `classifier_verdict_deny_is_not_unchecked` | 只有普通 `permission_denials`，没有这个字段。不当成未检查，也不发明 `is_error`。这不是在说有裁决的拒绝应该当成功发布 |
| `manual_mode_not_this_contract` | `permission_mode: default` 的干净成功。不把本契约套上去 |
| `error_subtype_is_another_arm` | `subtype: error_during_execution`。走结果类型的另一臂，不是「success 但 `is_error`」 |
| `settings_env_does_not_count` | `settings_env_counted=0`。变量只从 launch environment 读。夹具把这条记成常量，不读 settings 文件 |

## 成功还要问检查有没有裁决

控制环里的成功，不但要问结果类型叫不叫 success，还要问检查有没有真正给出裁决、进程退出码有没有把「没检查到」传出来。`subtype: success` 从 2.1.337 起不再够用。带 `auto_mode_unchecked` 的那条结果，可以同时是 success、`is_error: true`、退出码 1。选择退出只把 `is_error` 按回去。会话没跑检查时，text 或 JSON 的 `claude -p` 仍可能以退出码 1 结束。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.337](https://github.com/anthropics/claude-code/releases/tag/v2.1.337)
* [SDKPermissionDenial](https://code.claude.com/docs/en/agent-sdk/typescript#sdkpermissiondenial)
* [Environment variables](https://code.claude.com/docs/en/env-vars#variables)
* [Which mode a session starts in](https://code.claude.com/docs/en/permission-modes#which-mode-a-session-starts-in)
* [Auto mode cannot determine the safety of an action](https://code.claude.com/docs/en/errors#auto-mode-cannot-determine-the-safety-of-an-action)
* [The server returned no safety verdict](https://code.claude.com/docs/en/errors#the-server-returned-no-safety-verdict)
* [Headless](https://code.claude.com/docs/en/headless)
* [别把钩子里的 MCP 详情只认 name 和 source](https://cfireworks.github.io/2026/12/05/2026-12-05-mcp-server-built-in/)
* [别把打断这一轮当成还能走 Stop](https://cfireworks.github.io/2026/12/03/2026-12-03-interrupt-hook-event/)
* [别把托管 PostToolUse 的改写失败当成悄悄退回原文](https://cfireworks.github.io/2026/12/02/2026-12-02-managed-posttooluse-rewrite-shape/)
* [别把接口报错当成正常停轮](https://cfireworks.github.io/2026/11/16/2026-11-16-stopfailure/)
* [别把 PermissionDenied 当成放行](https://cfireworks.github.io/2026/11/14/2026-11-14-permissiondenied-retry/)
* [别把权限模式当成隔离](https://cfireworks.github.io/2026/11/03/2026-11-03-permission-mode-vs-isolation/)

## 讨论

你的 CI 现在是只看 `subtype == "success"`，还是已经同时看 `is_error`、`permission_denials[].auto_mode_unchecked` 和进程退出码？我没有跑过 `claude -p --permission-mode auto`，也没有接过真实 SDK 结果。夹具按 2026-12-06 08:26:41–08:26:42 打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
