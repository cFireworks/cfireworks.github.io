---
title: "别把托管 PostToolUse 的改写失败当成悄悄退回原文：工具用不了这份 rewrite，Claude 会收到错误；要留下改写，就交回这个工具自己的输出形状"
date: 2026-12-02 10:00:00
updated: 2026-12-02 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - Hooks
  - PostToolUse
  - updatedToolOutput
  - 控制环
description: "不要把托管设置里的 PostToolUse 改写，当成形状不对就悄悄作废、原文照旧送给模型。2.1.334 起，工具用不了这份 rewrite 时，Claude 会收到一条说明此事的错误；要留下改写，返回值必须是这个工具自己的输出形状。"
draft: false
---

有人按 [11 月 6 日](https://cfireworks.github.io/2026/11/06/2026-11-06-updatedtooloutput-redaction/) 的办法，在托管 `PostToolUse` 里用 `updatedToolOutput` 换掉 Bash 的 stdout。返回值写成了一段 `"[redacted]"` 字符串。按当时的参考页，内置工具会忽略这份替换，原文照旧进入上下文。2.1.334 之后，这条对托管钩子不能再当成默默退回。

不要把托管设置里的 `PostToolUse` 改写，当成形状不对就悄悄作废、原文照旧送给模型。工具用不了这份 rewrite 时，Claude 会收到一条说明此事的错误。要想改写留下，返回值必须是这个工具自己的输出形状。今天的 Hooks reference 仍写「对不上就忽略、原文照旧」。不要据此以为托管钩子也还是静默退回。

我在 2026-12-02 08:28:17–08:28:18（Asia/Shanghai）打开了 [Hooks reference](https://code.claude.com/docs/en/hooks)（`hooks.md`，301809 字节）、[Hooks guide](https://code.claude.com/docs/en/hooks-guide)（`hooks-guide.md`，67396 字节）、[changelog](https://code.claude.com/docs/en/changelog)（`changelog.md`，1522687 字节）、[CLI reference](https://code.claude.com/docs/en/cli-reference)（`cli-reference.md`，53325 字节）、[llms.txt](https://code.claude.com/docs/llms.txt)（53591 字节）和 [managed settings](https://code.claude.com/docs/en/managed-settings)（`managed-settings.md`，66302 字节）。同一轮向 GitHub `releases/latest` 核对，tag 是 [v2.1.334](https://github.com/anthropics/claude-code/releases/tag/v2.1.334)，`published_at` 是 `2026-12-01T22:12:28Z`，北京时间 2026-12-02 06:12:28。不是 draft，也不是 prerelease。tag 端点读到同一组字段。changelog 页首同为 **2.1.334**，日期 December 1, 2026。tag 端点的 `tag_name`、`published_at`、`draft`、`prerelease` 与 latest 相同，正文里有同一句托管 `PostToolUse`。没有跑 Claude Code，没有配真实 hook。夹具是本地模拟。

昨天文章记下的 `hooks.md`、`hooks-guide.md`、`changelog.md`、`cli-reference.md`、`llms.txt` 分别是 301923、67454、1481433、52878、53591 字节。今天前四份变了：参考页少 114，指南少 58，changelog 和 CLI 变长。`llms.txt` 长度相同。昨天没有记 `managed-settings.md`，这篇不拿它和 12-01 比。`### PostToolUse` 到 `### PostToolBatch` 这一节今天是 12674 字节。仓库里没有 12-01 的原始 markdown，这一节相对昨天是不是逐字相同，未核实。下面的句子以这次打开的页为准。CLI 和 `llms.txt` 只核对了字节，没有用它们改写契约。指南全文没有 `updatedToolOutput`。

控制环弧 A 在 11 月 6 日把 `updatedToolOutput` 钉成「形状对得上才换模型看见的结果」。[昨天](https://cfireworks.github.io/2026/12/01/2026-12-01-asyncrewake-wake-cap/)写的是 `asyncRewake` 的叫醒上限，版本号是 2.1.333。今天页首已经是 2.1.334。今天新的是托管钩子改写失败时的可见错误。字段本身更早：changelog **2.1.121**（April 28, 2026）的 Changed 里就有一行，`PostToolUse` 可以经 `hookSpecificOutput.updatedToolOutput` 替换所有工具的输出。2.1.334 这一节里没有 `updatedToolOutput` 这几个字。

<!-- more -->

## 工具跑完，形状再分叉

```mermaid
flowchart TD
  Run["工具已经跑完"] --> Post["PostToolUse 交 updatedToolOutput"]
  Post --> Shape{"输出形状"}
  Shape -->|对得上| Keep["模型看到替换后的结果"]
  Shape -->|对不上| Who{"钩子写在哪"}
  Who -->|参考页，内置工具| Silent["忽略替换，原文照旧"]
  Who -->|托管，changelog 2.1.334| Err["Claude 收到一条改写失败的错误"]
  Silent --> U1["用户 / 项目钩子是否同样报错：未核实"]
  Err --> U2["错误是否替换原文：未核实"]
```

工具已经跑完，钩子才交 `updatedToolOutput`。[11 月 4 日](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)把闸放在动作之前。[11 月 5 日](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)把弹窗闸和每刀闸拆开。改写发生在那之后。文件、命令、网络请求已经生效。

形状对得上，参考页和 changelog 说的是同一件事：模型看到替换后的结果。形状对不上，两条线分开。参考页仍画「忽略、原文照旧」。托管钩子走 changelog 2.1.334：Claude 收到一条说明此事的错误。用户、项目钩子会不会也报错，changelog 没写，图上标未核实。这条错误会不会换掉或附上原始输出，两页都没写，也标未核实。

[PostToolUse](https://code.claude.com/docs/en/hooks#posttooluse) 开头今天是两句。工具成功之后立刻跑。主会话里，来自 managed settings 的 `PostToolUse` 在某些失败调用之后也会跑，写的时候两边都要能处理。2.1.334 的 Changed 没有把第二句列成新行为。我没有 12-01 的原文，不能再证一次它昨天就在页上。不要把它写成今天才开始在失败后开火。失败路径上若要改写，形状同样要对。[11 月 15 日](https://cfireworks.github.io/2026/11/15/2026-11-15-posttoolusefailure/)的 `PostToolUseFailure` 不在这里重写。

## 四列并排

| 维度 | 参考页，内置工具形状错误 | 参考页，MCP | 2.1.334 之后的托管 `PostToolUse` | Cowork 里文档写明会忽略改写的工具 |
| --- | --- | --- | --- | --- |
| 改写能不能留下 | 对不上就留不下 | 不做这层校验。一段字符串也可以留下 | 必须是这个工具自己的输出形状才留下 | 参考页写忽略 `updatedToolOutput` 和 `updatedMCPToolOutput` |
| 模型会看到什么 | 原始输出 | 交回去的那份 | 对得上是替换后的结果。对不上，Claude 收到一条说明此事的错误。错误是否附带或替换原文，未核实 | Claude 读到原始结果。例子是 `AskUserQuestion`、`ExitPlanMode` |
| 是不是静默 | 静默。忽略替换，原文照旧 | 没有这层形状退回 | 对不上时不静默 | 参考页写的是忽略后读原文 |
| 从哪一版开始 | 11 月 6 日已按当时参考页写。首见版本未核实 | 参考页今天仍这样写。首见版本未核实 | **2.1.334**（December 1, 2026） | 参考页今天仍写忽略。这条忽略从哪一版开始，未核实 |
| 今天参考页写全了吗 | 写了忽略和原文照旧。没有收成只约束非托管 | 写了不做校验。没有按托管 / 非托管分开 | 没写这条报错。运行时句子在 changelog | 写了忽略。托管钩子在这些工具上会不会改成报错，未核实 |

第一列是参考页的句子，不是「2.1.334 已经核实用户钩子仍静默退回」。changelog 只点了 managed。把第一列当成用户、项目、本地、插件或 skill 钩子在 2.1.334 之后的运行时，未核实。

MCP 那一列同样只复述参考页。页上没有按托管拆开。不要把托管 Bash 的报错路径抄到 MCP 头上。

Cowork 那一列停在参考页。changelog 的 “can't use a rewrite” 不自动等于 `AskUserQuestion`、`ExitPlanMode` 这条忽略。也不否认托管钩子可能盖过它。未核实。

## 最容易写错的几条缝

`updatedToolOutput` 不是 2.1.334 新字段。2.1.121 已经写过它能替换所有工具的输出。今天新的是托管路径上，改写失败变得可见。

「托管」不是 `~/.claude/settings.json`，也不是项目里的 `.claude/settings.json` 或 `.claude/settings.local.json`。[Hook locations](https://code.claude.com/docs/en/hooks#hook-locations) 把 Managed policy settings 写成组织范围、由管理员控制。managed settings 页的第一段写：这是组织下发到每台机器上的设置，Claude Code 把它放在其它层之上，用户、项目、本地和 `--settings` 盖不过它。另有少数安全相关的例外，较低层更严的值仍然算数。changelog 2.1.334 只改了这一类钩子。这篇不展开例外。

[PostToolUse decision control](https://code.claude.com/docs/en/hooks#posttooluse-decision-control) 今天仍这样写。`updatedToolOutput` 在结果送给 Claude 之前，用提供的值替换工具输出。值必须匹配该工具的输出形状。警告接着写：它只改 Claude 看见的内容。工具已经跑完。遥测在 hook 跑之前记下原始输出。内置工具返回的是结构化对象，不是纯字符串。对不上输出 schema 的值会被忽略，原始输出照旧使用。MCP 工具输出不做这层校验。剥掉 Claude 需要的错误细节，它可能在错误的前提上继续。

changelog **2.1.334** 的 Changed 原文是：

> Changed managed `PostToolUse` hooks so that when a tool can't use a rewrite, Claude gets an error that says so; return the tool's own output shape to keep the rewrite

托管路径以这句为准。参考页的警告还停在「对不上就忽略、原文照旧」，也没有把这句话收成只约束非托管钩子。读参考页时，不要因为警告还写着忽略，就认为托管钩子也还是静默的。

「Claude 会收到错误」停在 changelog 写到的地方。错误原文是什么、出现在模型上下文的哪里、是否同时附上原始输出、是否替代原始输出，今天两页都没写。未核实。不要写成「形状不对就不会再把密钥送进上下文」。那是在猜错误有没有换掉原文。

Bash 不要交一段字符串。官方例子的替换值是对象，字段是 `stdout`、`stderr`、`interrupted`、`isImage`：

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PostToolUse",
    "additionalContext": "Additional information for Claude",
    "updatedToolOutput": {
      "stdout": "[redacted]",
      "stderr": "",
      "interrupted": false,
      "isImage": false
    }
  }
}
```

`stdout` 里的 `[redacted]` 是页上的占位，外面包着对象。把整个 `updatedToolOutput` 写成字符串 `"[redacted]"`，对不上这个形状。要留下改写，就交回这个工具自己的形状。少一个字段会不会被丢掉，11 月 6 日标过未核实。今天的例子仍是这四个字段，没有补一句。继续未核实。

MCP 参考页仍写不做这层校验。一段字符串按这句可以留下。这句没有分成托管和非托管。托管 MCP 改写现在会不会因形状报错，未核实。

失败调用上，输入里写了 `tool_response` 是错误文本字符串。`PostToolUseFailure` 的决策表仍然只有 `additionalContext`。两节没有合成「`updatedToolOutput` 能换掉失败原文」。11 月 15 日标过未核实。今天继续未核实。

`classifierContext` 那一节仍写：笔记若是在描述你正在替换的输出，两个字段要放在同一次响应里。这次改写被拒绝，或另一只 hook 的改写换掉了它，这条笔记会被丢掉。可以记一句：改写被拒绝时笔记会丢。2.1.334 的「工具用不了这份 rewrite」算不算这里的 rejected，两页没有合成。未核实。分类器怎么加权，11 月 6 日没展开，今天也不展开。

同版本还有别的钩子修复：插件 `SessionStart` 被跳过、`CwdChanged` / `FileChanged` 的 `watchPaths`、`TaskCompleted` 拿到旧标题、云会话归档时跳过 `SessionEnd`。点到为止。

## 写托管改写时

写托管 `PostToolUse` 的改写，按该工具的输出形状交 `updatedToolOutput`。Bash 用上面那个对象。不要交纯字符串。

不要再拿 11 月 6 日的「形状不对就静默退回原文」去推测托管钩子的失败路径。2.1.334 之后，Claude 会收到错误。那篇的四列表今天不重做。它只留下来当对照：静默退回不能再描述托管钩子。

读 Hooks reference 时，看到警告还写着「忽略替换」，先看钩子是不是写在 managed policy settings 里。参考页滞后于 changelog。

用户、项目、本地、插件、skill 钩子先仍按参考页理解：内置工具对不上就忽略，原文照旧。同时知道 2.1.334 有没有改它们，未核实。不要把两种来源写成同一条路径。

改写仍然不是回滚，也挡不住已经发生的出站。危险读取继续用 `PreToolUse` 或权限规则去拦。

不要把「报错」当成脱敏已经成功。错误会不会让原始输出离开模型上下文，未核实。

## 夹具走的是文档，不是 Claude

`python3 demos/managed-posttooluse-rewrite-shape/run_demo.py` 在本地把上面这些格子走了一遍。我跑过这条命令，stdout 最后一行是 `result=pass`。同一行之前是 `network=0`、`claude_invoked=0`、`model_invoked=0`、`runtime_version_probe=0`、`exec_calls=0`。没有跑 Claude Code，没有调用模型，没有把脚本放进 settings。没有本地进程。错误说明是夹具自拟的，以 `fixture:` 开头，不是运行时原文。

形状只认官方例子那四个字段。纯字符串直接算对不上。缺字段不编。

```python
def bash_shape(value: object) -> bool:
    """官方 Bash 例子的四个字段。缺字段会不会被丢掉，参考页没写，这里不判。"""
    if not isinstance(value, dict):
        return False
    if set(value) != set(BASH_FIELDS):
        return False
    return (
        isinstance(value["stdout"], str)
        and isinstance(value["stderr"], str)
        and isinstance(value["interrupted"], bool)
        and isinstance(value["isImage"], bool)
    )
```

托管 Bash 走 `managed_bash`。对象留下，`model_view=replacement`。字符串则 `claude_error=1`，`rewrite_kept=0`，`original_in_context=unverified`，`error_replaces_original=unverified`。调度器不把「原文还在」或「原文消失」编进去。

| 夹具 | 断言 |
| --- | --- |
| `bash_managed_object` | `rewrite_kept=1`，`model_view=replacement`，`claude_error=0`，`basis=changelog_2.1.334_and_reference` |
| `bash_managed_string` | `claude_error=1`，`silent_fallback=0`，`error_is_runtime_wording=0`，`model_view=unverified`，`original_in_context=unverified` |
| `bash_reference_string` | 按参考页：`silent_fallback=1`，`model_view=original`，`runtime_after_2_1_334=unverified` |
| `bash_reference_object` | 参考页上形状对得上就留下。`runtime_after_2_1_334=unverified` |
| `mcp_reference_string` | `schema_checked=0`，`rewrite_kept=1`，`managed_split=unverified` |
| `managed_mcp_string` | `simulated=0`。不演示托管 MCP 因形状报错 |
| `cowork_reference_ignore` | 参考页忽略，`model_view=original`，`managed_error=unverified`，`equated_with_cant_use_rewrite=0` |
| `failed_call_managed` | `sentence_new_in_2_1_334=0`，`updated_tool_output_replaces_error=unverified` |
| `classifier_note` | 参考页写拒绝则丢笔记。`managed_shape_error_counts_as_rejected=unverified` |
| `other_sources` | changelog 只点名 `managed`。user、project、local、plugin、skill 都是 `unverified` |
| `missing_field` | `simulated=0`，`missing_field_ignored=unverified` |
| `versions` | 页首 `2.1.334`。字段不在这一节。全工具替换的那行在 `2.1.121`。托管报错从 `2.1.334` 起 |

`bash_reference_string` 用来对照文档滞后。它按参考页模拟内置工具的静默退回，不标成 2.1.334 已核实改了非托管路径。

## 先问钩子是不是托管的

控制环里的改写先要问钩子是不是托管的，再问形状对不对。托管 `PostToolUse` 的失败不再能当成悄悄退回原文。工具用不了这份 rewrite，Claude 会收到一条说明此事的错误。要留下改写，就交回这个工具自己的输出形状。参考页还写着忽略和原文照旧。用户和项目钩子是否也改成报错，未核实。错误会不会把原始输出换掉，未核实。

## 扩展阅读

* [Hooks reference](https://code.claude.com/docs/en/hooks)
* [PostToolUse](https://code.claude.com/docs/en/hooks#posttooluse)
* [PostToolUse decision control](https://code.claude.com/docs/en/hooks#posttooluse-decision-control)
* [Hook locations](https://code.claude.com/docs/en/hooks#hook-locations)
* [managed settings](https://code.claude.com/docs/en/managed-settings)
* [changelog](https://code.claude.com/docs/en/changelog)
* [release v2.1.334](https://github.com/anthropics/claude-code/releases/tag/v2.1.334)
* [别把脱敏交给模型自己做](https://cfireworks.github.io/2026/11/06/2026-11-06-updatedtooloutput-redaction/)
* [别把没跑成当成工具失败](https://cfireworks.github.io/2026/11/15/2026-11-15-posttoolusefailure/)
* [别在事后装闸门](https://cfireworks.github.io/2026/11/04/2026-11-04-pre-vs-post-hooks/)
* [别把 PermissionRequest 当成 PreToolUse](https://cfireworks.github.io/2026/11/05/2026-11-05-permissionrequest-vs-pretooluse/)
* [别把 asyncRewake 的 exit 2 当成无限叫醒](https://cfireworks.github.io/2026/12/01/2026-12-01-asyncrewake-wake-cap/)

## 讨论

你的托管 `PostToolUse` 交回的是这个工具自己的对象，还是一段 `"[redacted]"`？我没有生产环境的 hook 配置。夹具按 2026-12-02 08:28 打开的参考页和 changelog 模拟，不探测本机 Claude Code 版本。
