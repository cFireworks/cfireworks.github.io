---
title: "别把插件卸载成功当成保存的选项和密钥已经删掉：2.1.346 起卸载可能没删掉时会警告，并告诉你下一步"
date: 2026-12-13 10:00:00
updated: 2026-12-13 10:00:00
categories:
  - AI Agent
tags:
  - Claude Code
  - 插件
  - 安全
  - 密钥
  - 控制环
description: "不要把 claude plugin uninstall 或 /plugin 显示卸载成功，当成这个插件保存的选项和密钥已经从本机删掉。从最后一个安装 scope 卸载时，Claude Code 通常会一并删除插件保存的选项、密钥和数据目录；有几种情况会留下一部分或全部。2.1.346 给「保存的选项或密钥可能没删掉」的情况加了警告，并写出下一步。"
draft: false
---

你卸载了一个要填 API token 的插件。终端里出现 `Successfully uninstalled plugin: formatter (scope: project)`。这句是插件命令参考页给的例子，不是我跑 Claude Code 打出来的。这个 token 还在本机吗？

不要把 `claude plugin uninstall` 或 `/plugin` 显示卸载成功，当成这个插件保存的选项和密钥已经从本机删掉。从最后一个安装 scope 卸载时，Claude Code 通常会一并删除插件保存的选项、密钥和数据目录 `~/.claude/plugins/data/<id>/`。有几种情况会留下一部分或全部。其中一种是：卸掉之后读不回已安装插件列表，卸载仍然算成功，选项、密钥和数据目录都会留下。Claude Code 2.1.346 给「保存的选项或密钥可能没删掉」的情况加了警告，并写出下一步。警告的具体文案，changelog 和命令参考页都没有贴出来。未核实原文。

我在 2026-12-13 08:25–08:26（Asia/Shanghai）核对了 GitHub [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)（页首 `## 2.1.346`）、文档站 [changelog](https://code.claude.com/docs/en/changelog)（**2.1.346**，December 11, 2026，这条在 Added 下）、[v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)（`published_at` `2026-12-11T19:54:56Z`，北京时间 2026-12-12 03:54:56，不是 draft，也不是 prerelease；前一条 v2.1.345 是 `2026-12-10T22:04:55Z`，北京时间 2026-12-11 06:04:55）、[Plugin commands reference](https://code.claude.com/docs/en/plugins/cli-reference)、[Plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference) 和它链到的 [pluginConfigs](https://code.claude.com/docs/en/settings-reference#pluginconfigs)。核对时最新 release 仍是 v2.1.346。没有跑过 Claude Code，没有卸载过插件，没有打开钥匙串，也没有读 `~/.claude/.credentials.json`。夹具是本地模拟。

[12 月 10 日](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/) 写的是运行时怎么挡住沙箱命令去读保存的登录。今天看卸载之后，插件自己保存的配置还在不在。

<!-- more -->

## 成功只说明它从这一份列表里拿掉了

作者的判断，不是页上的句子：卸载表面上是把插件从列表里拿掉，实际上还牵着它留下的状态。非敏感选项在用户 `settings.json` 的 `pluginConfigs` 里，敏感值在凭据存储里，另外还有 `~/.claude/plugins/data/<id>/`。一个成功的退出状态只说明插件被移除了，不说明这些状态都被清掉。判断卸得干不干净，要看输出有没有说留下了什么；脚本里还要看 `--json` 的 `savedKept` 和 `keptData`，不要只看退出码。2.1.282 把「读不回安装列表时删掉选项和密钥」改成「保留并说明」。我把它读成：宁可留下，也不在插件可能还装在别的 scope 时误删。2.1.346 再补一条警告，是让「可能没删掉」被看见。这条警告和 2.1.282 起已有的 “The message lists what stayed and how to delete it” 是不是同一条消息的加强，页上没写。未核实。

[Where values are stored](https://code.claude.com/docs/en/plugins/manifest-reference#where-values-are-stored) 的原文是：

> Non-sensitive values are saved under `pluginConfigs` in the user's `settings.json`. Sensitive values go to Claude Code's credential store instead.

`sensitive` 字段写：If `true`, masks input and stores the value in Claude Code's credential store instead of `settings.json`.

manifest 页只说 credential store。具体落点在它链到的 settings 页。`pluginConfigs` 那一节写：敏感选项存在 macOS Keychain；Keychain 拒绝写入时，落到 `~/.claude/.credentials.json`；没有受支持钥匙串的平台，也写到 `~/.claude/.credentials.json`。非敏感答案按插件 ID 存在 `pluginConfigs`，由 Claude Code 写进用户设置。范围是 User or managed。项目和本地条目会被忽略，因为这些值会代进插件的 hook、MCP 和 LSP 配置，克隆下来的仓库不能自己提供。下面这份是页上的形状，只留了非敏感的 endpoint，不是我在 Claude Code 里保存过的文件：

```json
{
  "pluginConfigs": {
    "deployer@acme-tools": {
      "options": {
        "api_endpoint": "https://api.example.com"
      }
    }
  }
}
```

数据目录是 `~/.claude/plugins/data/<id>/`。`--keep-data` 的说明是保留这个持久数据目录。

还有一类相邻文件。命令参考页写：当 Claude Code 删掉选项和密钥时，也会删掉 v2.1.326 及以后从该插件的 MCP bundle 解压到 `~/.claude/plugins/mcpb/` 的文件；另一个插件用同一个 bundle 时则留下。changelog **2.1.326**（November 16, 2026）的 Changed 是：

> Changed plugin uninstall to also delete the files extracted from the plugin's MCP bundles (`.mcpb`, `.dxt`), unless another plugin uses the same bundle

选项和密钥留下时，这些解压文件还删不删，这句没有另写。未核实。

## 先看设置文件，再看是不是最后一个 scope

```mermaid
flowchart TD
  Start["从一个 scope 卸载"] --> Settings{"设置仍启用，或读不到，无法确认已经关掉？"}
  Settings -->|是| Fail["失败。插件仍在，保存的内容都在"]
  Settings -->|否| Last{"是最后一个安装 scope 吗"}
  Last -->|否| Unknown["选项、密钥、数据目录：未核实"]
  Last -->|是| Records{"卸掉之后还读得回安装列表吗"}
  Records -->|否| Kept["成功，但选项、密钥、数据目录都留下"]
  Records -->|是| Del["删除保存的选项和密钥"]
  Del --> Data{"--keep-data，或与别的已装插件共用目录？"}
  Data -->|是| Stay["数据目录留下"]
  Data -->|否| Gone["数据目录也删除"]
```

设置文件那一支来自命令参考页。失败行如果接着 `"formatter" was not uninstalled:` 并点名一个设置文件，Claude Code 无法确认这个 scope 的设置已经不再打开该插件，于是插件保持安装，它保存的东西都还在。`--json` 带 `failureCode: "settings_still_on"`。这项检查要求 v2.1.282 或更高。changelog 同一版的原句是：

> Fixed plugin uninstall reporting success and deleting the plugin's saved options when its settings file still enabled it or could not be read; it now stops and names the file

文档写 everything it saved。changelog 这句点名的是 saved options。数据目录有没有被失败分支单独再写一次，命令参考页没有。夹具把这一格的数据目录记成 kept，是顺着 everything it saved 读的。

最后一个 scope 的删除，原文是：

> When you uninstall a plugin from the last scope it's installed at, Claude Code also deletes the plugin's stored options and secrets and its data directory, `~/.claude/plugins/data/<id>/`. Some or all of them can stay, such as in these cases:

不是最后一个 scope 时，选项、密钥和数据目录删不删，页面只描述了 last scope。未核实。夹具把这一支的卸载记成 success，那是按「命令是从一个 scope 移除」做的推断，页上没有单独写非最后 scope 的成功文案。

读不回安装列表时，选项、密钥和数据目录都留下，因为插件可能还装在别的 scope。卸载仍然成功。消息会列出留下了什么、怎么删；`--json` 带 `savedKept: "install_records_unreadable"`。changelog **2.1.282** 的另一句是：

> Fixed plugin uninstall deleting a plugin's saved options and secrets when the list of installed plugins could not be read after the removal; they are now kept and the uninstall says so

`savedKept` 要求 v2.1.282 或更高。页上只写了这一个取值。还有没有别的取值，未核实。

## 几种情形，页上各写到哪

| 情形 | 卸载 | 选项和密钥 | 数据目录 | 今天打开的页怎么写 |
| --- | --- | --- | --- | --- |
| 最后一个 scope，读得回列表，没有 `--keep-data`，目录不共用 | 成功 | 删除 | 删除 | 一并删除 stored options and secrets 和 data directory |
| `--keep-data` | 成功 | 未核实 | 留下 | 只写 the data directory stays |
| 另一个已装插件共用同一文件夹，例如 ID 只差大小写 | 成功 | 未核实 | 留下 | 只写 the data directory stays |
| 卸掉之后读不回已安装插件列表 | 成功 | 留下 | 留下 | 全都留下。`savedKept` 为 `"install_records_unreadable"` |
| 设置文件仍启用，或读不到，无法确认已经关掉 | 失败，插件仍安装 | 留下 | 页上写 everything it saved，没有再点名目录 | `failureCode` 为 `"settings_still_on"` |
| 不是最后一个 scope | 页上未单独写 | 未核实 | 未核实 | 删除那一段的主语是 last scope |

`--json` 里 `keptData` 报告数据目录留没留。目录在没有 `--keep-data` 的情况下留下时，这项报告要求 v2.1.281 或更高。`/plugin` 在目录留下时显示 `· data preserved`。`keptData` 的类型和取值，页上没写。未核实。不要自己编一份完整 JSON。

2.1.281（September 23, 2026）的 Changed 是数据目录被保留时要说出来：

> Changed `claude plugin uninstall --json` and the /plugin dialog to say a plugin's data was kept when its folder stays because another installed plugin uses it or install records cannot be read

## 四条版本，各一句

| 版本 | 文档站日期 | 和卸载留下的状态有关的一句 |
| --- | --- | --- |
| 2.1.281 | September 23, 2026 | `--json` 和 `/plugin` 在数据目录因共用或读不回安装记录而留下时，会说明 data was kept |
| 2.1.282 | September 24, 2026 | 读不回安装列表时改为保留选项和密钥并说明；设置文件仍启用或读不到时，不再报成功并删选项，而是停下并指出那个文件 |
| 2.1.326 | November 16, 2026 | 卸载时也删除从 MCP bundle（`.mcpb`、`.dxt`）解压出来的文件，除非另一个插件用同一个 bundle |
| 2.1.346 | December 11, 2026 | 给 `claude plugin uninstall` 和 `/plugin` 加了警告：保存的选项或密钥可能没删掉，并写出下一步 |

2.1.346 的 Added 原文是：

> Added a warning to `claude plugin uninstall` and `/plugin` when a plugin's saved options or secrets may not have been deleted, with what to do next

出现在哪几种情形、警告怎么写、下一步的原句是什么，changelog 和命令参考页都没有展开。未核实。这里不补一句看起来像官方警告的英文。

## 脚本看字段，不看 Successfully

命令参考页写，`--json` 把结果打成 stdout 最后一行的一个 JSON 对象，不能和 `--prune` 一起用，要求 v2.1.268 或更高。用法是：

```bash
claude plugin uninstall <plugin> --json
```

我没有执行这条命令。下面只列页上写了的字段，没有样例对象。

| 字段 | 页上写的含义 | 版本 |
| --- | --- | --- |
| `savedKept` | 读不回安装列表时，取值为 `"install_records_unreadable"` | v2.1.282 或更高 |
| `keptData` | 报告数据目录留没留。没有 `--keep-data` 而目录留下时，才要求这项报告 | 这项报告：v2.1.281 或更高 |
| `failureCode` | 无法确认设置已经关掉插件时，为 `"settings_still_on"` | 这项检查：v2.1.282 或更高 |

卸完之后可以按这四步看：

1. 先读输出里有没有列出留下的内容。只看到 Successfully，说明不了选项和密钥已经删掉。文档里的成功例子是 `Successfully uninstalled plugin: formatter (scope: project)`。
2. 脚本用 `--json`，检查 `savedKept` 和 `keptData`。退出码 0 不能代替这两个字段。
3. 插件保存过密钥，而输出提示可能没删掉时，按提示里的下一步处理。下一步的原文今天没贴出来，不要猜。
4. 团队或 CI 里如果会卸插件，把这一步写进卸载检查。退出码不是清理完成。

## 夹具只模拟文档里已经写死的格子

`python3 demos/plugin-uninstall-saved-secrets/run_demo.py` 在本地把这几格走了一遍。我在 2026-12-13 跑了两次，两次 stdout 最后一行都是 `result=pass`，退出码都是 0。没有网络，没有启动 Claude Code，没有卸载插件。六行结果是：

```text
ok  {last scope, nothing kept} -> {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'deleted'}
ok  {'keep_data': True} -> {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'kept'}
ok  {'folder_shared': True} -> {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'kept'}
ok  {'records_unreadable': True} -> {'uninstall': 'success', 'options_secrets': 'kept', 'data_dir': 'kept'}
ok  {'settings_unconfirmed': True} -> {'uninstall': 'failed', 'options_secrets': 'kept', 'data_dir': 'kept'}
ok  {'last_scope': False} -> {'uninstall': 'success', 'options_secrets': 'unverified', 'data_dir': 'unverified'}
result=pass
```

`--keep-data` 和共用文件夹这两格，夹具把选项和密钥记成 deleted。页上的例外只点名数据目录。选项和密钥会不会一起留下，未核实。这两格是按「例外没写到的仍走删除」做的推断，不是页上的原句。不是最后一个 scope 的那一格，选项、密钥和数据目录是 `unverified`，卸载被记成 success，同样是推断。

## 卸载成功是列表上的结果

卸载成功说明这个插件从你指定的 scope 上被拿掉了，或者在设置文件对不上时根本没拿掉。保存的选项和密钥删没删，要看它另外说了什么：留下了哪些、`--json` 里的 `savedKept` 和 `keptData`，以及 2.1.346 起那条「可能没删掉」的警告。警告原文今天没有。不要用 Successfully 代替清理完成。

## 扩展阅读

* [changelog](https://code.claude.com/docs/en/changelog)
* [CHANGELOG.md](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
* [release v2.1.346](https://github.com/anthropics/claude-code/releases/tag/v2.1.346)
* [Plugin commands reference](https://code.claude.com/docs/en/plugins/cli-reference)
* [What an uninstall deletes and keeps](https://code.claude.com/docs/en/plugins/cli-reference#what-an-uninstall-deletes-and-keeps)
* [Plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
* [Where values are stored](https://code.claude.com/docs/en/plugins/manifest-reference#where-values-are-stored)
* [pluginConfigs](https://code.claude.com/docs/en/settings-reference#pluginconfigs)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你在 2.1.346 上卸过一个保存过 token 的插件吗？输出里有没有列出留下的内容？我没有跑过 `claude plugin uninstall`，也没有看过本机钥匙串。夹具按 2026-12-13 08:25–08:26（Asia/Shanghai）打开的 changelog 和官方页模拟，不探测本机 Claude Code 版本。
