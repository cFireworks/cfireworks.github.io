---
title: "别把写进 settings 的 MCP 参数规则当成已经生效：2.1.352 起可以按参数写 deny 和 ask，但权限页仍说带括号的 mcp__ 规则会被跳过"
date: 2026-12-18 10:00:00
updated: 2026-12-18 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - MCP
  - 权限模式
  - 控制环
  - 安全
description: "不要把写进 settings 的 MCP 参数规则当成已经生效。changelog 说 2.1.352 起可以对 MCP 工具的某一个参数写 deny 和 ask；2026-12-18 上午核对时，Permissions 页仍写加载 settings 会跳过带括号的 mcp__ 规则。写进去之后，要确认它被加载，并且真的命中。"
draft: false
---

团队允许 Claude 用 GitHub MCP 建 PR，同时希望它别往 `acme` 开头的仓库建。你在 settings 的 deny 里写下 `mcp__github__create_pull_request(repo:acme*)`，保存，把这条边界当成已经立住。

不要把写进 settings 的 MCP 参数规则当成已经生效。Claude Code 2.1.352 的 changelog 说，settings 文件现在支持对 MCP 工具的某一个参数写 deny 和 ask，例子就是上面这一条。2026-12-18 上午核对 [Permissions](https://code.claude.com/docs/en/permissions) 时，同一页仍写：加载 settings 文件会跳过任何带括号的 `mcp__` 规则；要按参数拒绝一次 MCP 调用，得用 `--disallowedTools` 传入 deny 规则。两处说法对不上。参数规则还有自己的匹配限制：只看顶层字段，省略的参数永不匹配，比较的是字面值，而且 MCP 的 allow 规则不能带参数。写进去，只说明你有这个意愿。升级之后要确认规则被加载，再用实际调用看它命中什么、放掉什么。

我在 2026-12-18 08:29（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.352`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（这一版标 December 17, 2026）、[v2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352)（`published_at` `2026-12-17T18:35:15Z`，北京时间 2026-12-18 02:35:15，`draft` 为 false，`prerelease` 为 false）和前一条 [v2.1.351](https://github.com/anthropics/claude-code/releases/tag/v2.1.351)（`published_at` `2026-12-16T23:15:14Z`，文档站标 December 16, 2026，正文只有 Bug fixes and reliability improvements）。同一轮打开了 Permissions 的 [Match by input parameter](https://code.claude.com/docs/en/permissions#match-by-input-parameter)、[MCP](https://code.claude.com/docs/en/permissions#mcp) 和 [Manage permissions](https://code.claude.com/docs/en/permissions#manage-permissions)。changelog 那句 Added，在 GitHub `CHANGELOG.md`、文档站和 release 正文里是同一句。Permissions 页没有标出版本号。没有跑过 Claude Code。夹具是本地模拟。

[12 月 15 日](https://cfireworks.github.io/2026/12/15/2026-12-15-bash-allow-xargs/)写过：`Bash(rm *)` 这种 allow 规则不再覆盖 `xargs` 调起的命令。规则以为对上了，其实对的是另一种写法。今天把粒度收到 MCP 工具的一个参数上。

<!-- more -->

## 参数规则只看顶层的一个字段

[Match by input parameter](https://code.claude.com/docs/en/permissions#match-by-input-parameter) 开头是：

> Deny and ask rules can match a top-level input parameter on any built-in tool with `Tool(param:value)`.

下一句把 MCP 分开写，放到后面两处说法里。先把匹配本身说清楚。同一节写，参数规则在 Claude 把这个参数设成这个值时命中：

> A parameter rule matches when Claude calls the tool with that parameter set to that exact value.

allow 不走这条。原文是：

> An allow rule for one parameter value wouldn't establish that the call is safe overall, so allow rules continue to use each tool's own specifier syntax.

这适用于工具接受的任何标量参数。同节接着列了这些限制：

- 参数名必须是输入的直接字段。对象或数组里面的字段不可匹配。
- 一条规则只写一个参数。要同时卡住 `model` 和 `isolation`，就写成两条，而不是塞进同一对括号。
- 值里的 `*` 匹配任意字符序列。没有 `*` 时精确匹配。`Agent(isolation:*)` 对得上任何显式写出的 isolation。
- 模型省略的参数永不匹配。`Agent(model:*)` 对不上一次没填 `model` 的调用。
- 比较的是 Claude 发出的字面输入，在任何规范化之前。`Agent(model:opus)` 对得上别名 `opus`，对不上完整的模型 ID。
- 冒号两边的空白会被忽略。

还有一条写在 Skill 上，不写在 MCP 上：`Skill(skill:<name>)` 这种 deny 会按技能的任意名字匹配，包括别名和显示名。MCP 的 `repo` 没有这条例外。页上还写，工具的主内容字段不能用这种参数规则去匹配，例如 Bash 的 `command`、Read 的 `file_path`。那是内建工具的旁注。MCP 的 `repo` 不在那张名单里。

[MCP](https://code.claude.com/docs/en/permissions#mcp) 小节要求 allow 不带 specifier：

> Write allow rules for MCP tools without a specifier, which a permission update calls `ruleContent`. If you add one to allow only some of a tool's calls, the rule doesn't match any call. To block some calls instead, see Match by input parameter.

作者的判断，不是页上的句子：参数级规则是收窄，不是授权。它只能 deny 或 ask。某个参数值看起来安全，不代表整次调用安全。想用 `mcp__github__create_pull_request(repo:other*)` 只放行一部分调用，按上面那句，这条 allow 对不上任何调用。

## 两处官方说法没有对上

changelog **2.1.352** Added 的原文是：

> Added support in settings files for deny and ask rules on one parameter of an MCP tool, such as `mcp__github__create_pull_request(repo:acme*)`

Permissions 页同一节接着写的是：

> To match a parameter on an MCP tool, pass a deny rule with `--disallowedTools`. When Claude Code loads a settings file, it skips any `mcp__` rule that has parentheses. Claude Code lists the skipped rule in the invalid-settings dialog when an interactive session starts, and in `claude doctor` output.

changelog 的主语是 settings files，种类是 deny and ask。权限页核对时的主语也是 settings file，动作是 skips any `mcp__` rule that has parentheses，并给出另一条路：用 `--disallowedTools` 传一条 deny。页上这句只写了 deny。ask 参数规则以前能不能经命令行传入，这次打开的页没有写。未核实。

文档页没有版本号。2.1.352 实际运行时，settings 里的 `mcp__github__create_pull_request(repo:acme*)` 是生效，还是仍被跳过，我没有在 Claude Code 里见过。未核实。哪一处描述的是这个版本的实际行为，也未核实。如果规则仍被跳过，页上写它会出现在交互会话启动时的 invalid-settings 对话框里，也会出现在 `claude doctor` 里。如果 2.1.352 已经把它加载进来，它就不该再被列为跳过。启动提示和 `claude doctor` 在这个版本上怎么列它，未核实。

另外几处，这次打开的页没有分开写：

- managed settings、用 `--settings` 传入的文件，是否与项目设置、用户设置同样处理带括号的 `mcp__` 规则。页上写的是 a settings file。未核实。
- 参数值是数字或布尔时怎么比。页上的内建例子是 `Bash(run_in_background:true)`，并写 any scalar parameter。MCP 上数字和布尔的字面比较，未核实。
- auto 模式里，参数 deny、ask 和分类器怎么叠。页上把规则顺序和 auto 模式的分类器分开写，没有把 MCP 参数规则点进分类器。未核实。
- 插件提供的 MCP 服务器，工具名是 `mcp__plugin_...`。命名方式页上有。带括号的参数规则是否同样支持，未核实。

作者的判断，不是页上的句子：两处对不上时，不要替官方选边。以本机实际加载结果为准。升级到 2.1.352 之后，先看启动时有没有把这条规则列为跳过，再看 `claude doctor`。被列进去，就还没立住。没有被列进去，再做一次命中、一次不命中的调用。

求值顺序仍是 Manage permissions 那一句：

> Rules are evaluated in order: deny, then ask, then allow. The first match in that order determines the outcome, and rule specificity doesn't change the order.

页首还有一句，管的是一条规则都没对上的时候：

> An action that no rule matches can still run, depending on settings such as your permission mode.

作者的判断：参数规则的漏口在没命中这一侧。参数被省略、参数是嵌套对象、值的写法不同，规则都不命中。调用落到后面的规则，或落到当前权限模式。如果旁边还有一条 `mcp__github__*` 这样的 allow，没命中 deny 的调用就被这条 allow 接住。deny 命中时，更宽的 allow 改不了顺序。这是把求值顺序和 MCP allow 通配拼在一起，不是我在会话里见过的放行。

```mermaid
flowchart TD
  Call["一次 MCP 工具调用"] --> Load{"这条带括号的 mcp__ 规则被加载了吗"}
  Load -->|"changelog 2.1.352：settings 里的 deny 和 ask"| Field{"参数在输入里，而且是顶层标量吗"}
  Load -->|"权限页核对时：settings 跳过带括号的 mcp__"| Skip["列为跳过。调用落到后面的规则或权限模式"]
  Load -->|"权限页：deny 经 --disallowedTools 传入"| Field
  Field -->|"否：省略，或在对象、数组里面"| Miss["参数规则不命中"]
  Field -->|是| Val{"字面值匹配吗。有星号则通配，否则精确"}
  Val -->|否| Miss
  Val -->|是| Hit{"规则种类"}
  Hit --> Deny["deny"]
  Hit --> Ask["ask。命令行能不能传 ask 参数规则，未核实"]
  Miss --> Rest["后面的规则，例如 mcp__github__* 这条 allow，或当前权限模式"]
```

图上两条加载路径是两种说法，不是同一次运行里测到的分叉。ask 经命令行传入这一格留在未核实。

## 四种调用，两种算法

下面这张表按文档推演，没有在 Claude Code 里跑过。settings 里是一条 deny `mcp__github__create_pull_request(repo:acme*)`，加上一条 allow `mcp__github__*`。「参数规则生效」按 changelog 对 settings 的那句算。「参数规则被跳过」按权限页对 settings 的那句算：带括号的 `mcp__` 规则不参与匹配，调用落到 `mcp__github__*`。

| 这次调用 | 参数规则生效 | 参数规则被跳过 |
| --- | --- | --- |
| `repo` 为 `acme-web` | deny | allow。跳过之后由 `mcp__github__*` 接住 |
| `repo` 为 `other/web` | allow。deny 的值对不上 | allow |
| 输入里没有 `repo` | allow。省略的参数不匹配 | allow |
| `repo` 是 `{"name":"acme-web"}` | allow。嵌套字段不可匹配 | allow |

`repo` 这个字段名来自 changelog 的例子。Claude 实际发出的字段叫不叫 `repo`、值是不是 `acme-web` 这种字面，要看那一次 `tool_use` 的 `input`。对不上，就落在表里「不命中」那几行。

ask 可以按同一套限制再推一格。规则是 `mcp__github__merge_pull_request(repo:acme-prod)`，没有 `*`，所以要精确等于 `acme-prod`。`repo` 正好是 `acme-prod` 时，生效的算法给出 ask，被跳过的算法给出 allow。`repo` 是 `acme-prod-2` 时，两种算法都给出 allow。这仍是推演。

## 宽 allow 会接住没命中的 deny

下面这份是 Permissions 页那种形状，换成 changelog 的例子，加上一条服务器级 allow。我没有在 Claude Code 里保存过它：

```json
{
  "permissions": {
    "deny": [
      "mcp__github__create_pull_request(repo:acme*)"
    ],
    "allow": [
      "mcp__github__*"
    ]
  }
}
```

两条要一起看。deny 被加载并且值对上时，顺序是 deny 先于 allow，这次调用被拒绝。deny 被跳过，或者 `repo` 省略、嵌套、字面值对不上时，`mcp__github__*` 仍匹配这个工具，调用按 allow 走。没有这条宽 allow、也没有任何规则命中时，页首那句生效：能不能跑，看权限模式。

不要写成参数 allow。下面这一条按 MCP 小节，对不上任何调用：

```json
{
  "permissions": {
    "allow": [
      "mcp__github__create_pull_request(repo:other*)"
    ]
  }
}
```

要看 Claude 实际发出的参数名和值，用页上 [Check the parameters Claude sends](https://code.claude.com/docs/en/permissions#check-the-parameters-claude-sends) 的同一组旗标。文档的例子是让它起一个跑在 Opus 上的子代理：

```bash
claude -p "Use a subagent on Opus to list the test files" --output-format stream-json --verbose
```

换成会去调 GitHub MCP 的提示，在输出里找 `name` 为 `mcp__github__create_pull_request` 的 `tool_use`，读它的 `input`。规则里的参数名和值，要对上这里的字面。我没有跑过这条命令。

需要在 settings 之外按参数拒绝时，权限页核对时给出的办法是把同一条 deny 放进 `--disallowedTools`。那是页上的句子，不是我跑出来的结果。

## 升级之后先看它有没有被加载

- 升到 2.1.352 之后，先看启动提示和 `claude doctor`。参数规则被列为跳过，这条边界还没立住。
- 在非关键仓库上实际触发一次命中、一次不命中。命中看 `repo` 以 `acme` 开头的调用。不命中看另一个仓库名、一次省略 `repo` 的调用，或者值的另一种写法。
- 检查有没有更宽的 MCP allow，例如 `mcp__github__*`。它会接住没命中 deny 的调用。
- 不要用参数 allow 去只放行一部分调用。页上写这种规则不匹配任何调用。
- settings 里的写法还对不上文档时，按核对时的说法，用 `--disallowedTools` 传 deny。

## 夹具把两种说法各算一遍

`python3 demos/mcp-param-rules/run_demo.py` 在本地把同一组调用算了两遍。我在 2026-12-18 08:30（Asia/Shanghai）跑过这条命令。九行都是 `ok`，stdout 最后一行是 `result=pass`。没有网络，没有启动 Claude Code。

夹具按文档描述写匹配：顶层字段、一条规则一个参数、`*` 通配、省略不匹配、字面比较、顺序 deny 然后 ask 然后 allow。`changelog_2_1_352` 按 settings 里的参数规则生效算。`permissions_page_as_read` 按 settings 跳过带括号的 `mcp__` 规则算。它不判断真实 Claude Code 走哪一种。样例调用是按文档构造的，不是真实会话抓取的。跳过发生在匹配之前，只动 deny 和 ask：

```python
if source == "settings_permissions_page":
    for kind in ("deny", "ask"):
        kept = []
        for rule in active[kind]:
            _, param, _ = parse(rule)
            if rule.startswith("mcp__") and param is not None:
                skipped.append(rule)
            else:
                kept.append(rule)
        active[kind] = kept
```

| 夹具输入 | `changelog_2_1_352` | `permissions_page_as_read` |
| --- | --- | --- |
| `create_pull_request`，`repo` 为 `acme-web` | deny | allow，规则被跳过 |
| `repo` 为 `other/web` | allow | allow |
| 省略 `repo` | allow | allow |
| `merge_pull_request`，`repo` 为 `acme-prod` | ask | allow，规则被跳过 |
| `repo` 为 `acme-prod-2` | allow | allow |
| `repo` 是 `{"name":"acme-web"}` | allow | allow |

同一条 deny 再按 `--disallowedTools` 的路径算一次，夹具给出 deny。MCP allow 带上 `repo:other*` 时，夹具给出 `default`，对应「不匹配任何调用」。参数 deny 和整工具 allow 同时命中时，夹具给出 deny，对应「具体程度不改变顺序」。数字和布尔的比较不在这组样例里。页上没有写明 MCP 上怎么比，夹具也不替它下结论。

## 写在文件里的是意愿

规则写在 settings 里，只说明你想立这条边界。它有没有被加载，命中的是哪一种参数值，没命中之后谁来接，是三件不同的事。2.1.352 的 changelog 和核对时的权限页还没有说成同一句。先看启动提示和 `claude doctor`，再在非关键仓库上做一次命中和一次不命中。边界要看它被加载、并且命中。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.352](https://github.com/anthropics/claude-code/releases/tag/v2.1.352)
* [Permissions](https://code.claude.com/docs/en/permissions)
* [Match by input parameter](https://code.claude.com/docs/en/permissions#match-by-input-parameter)
* [别把 Bash allow 规则当成 xargs 调它也会放行](https://cfireworks.github.io/2026/12/15/2026-12-15-bash-allow-xargs/)

## 讨论

你的 settings 里，那条 `mcp__github__create_pull_request(repo:acme*)` 在启动提示和 `claude doctor` 里是被加载，还是被列为跳过？旁边有没有一条 `mcp__github__*`？我没有跑过 Claude Code。夹具按 2026-12-18 08:29（Asia/Shanghai）打开的 changelog 和 Permissions 页，把两种说法各算了一遍。
