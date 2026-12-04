# 企业控制台 hooks / statusLine 的本地对照

本地脚本。按 2026-12-04 08:31:13–08:31:14（Asia/Shanghai）打开的 [changelog](https://code.claude.com/docs/en/changelog) 页首 **2.1.336**、[Enterprise Admin Console 指南](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code) 和 [参考页](https://claude.com/docs/third-party/claude-desktop/admin-console-claude-code-reference) ，把「控制台里已经存下的 hooks / statusLine 会不会进运行时」在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不调用模型，不读密钥，不装依赖，不把脚本写进 settings。

这是按官方页和 2.1.336 changelog 做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。不演示 claude.ai server-managed settings 的审批对话框，也不把它标成控制台路径的行为。

```bash
python3 demos/admin-console-hooks-statusline/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 model_invoked=0 runtime_version_probe=0 exec_calls=0`。

## 夹具在断言什么

`2.1.335`、已登录、控制台 JSON 里已有 hooks 和 statusLine：两项都不应用，`console_connection=1`。依据是参考页：更早版本忽略这两项，并仍使用 connection。30 天锁在这个旧版本上也不把 connection 改成不可用。那句「JSON 含 hooks 就不用 connection」写在 2.1.336 才应用这两项的那一节。

`2.1.336` 与 `2.1.337`、已登录、电脑接受该组织命令：两项作为托管设置应用，`asked_developer=0`，`server_managed_dialog_simulated=0`。开发者自己的 status line 被换掉。

开发者 `disableAllHooks: true`：控制台 hooks 和 statusLine 仍应用，开发者自己的关掉。

登出：控制台设置不应用，两项都是 0，connection 也是 0。

`claude --bare`：控制台 hooks 不应用。statusLine、connection、开发者自己的 hooks，那句只点了 hooks，值是 `unverified`。

30 天内跑过另一个组织的命令，且 `forceLoginOrgUUID` 没点名：两项都不应用。JSON 含 hooks 时 `console_connection=0`。只有 statusLine、没有 hooks 时，connection 是 `unverified`。`allowedAdminConsoleOrgUUIDs` 不改变是否接受命令，`allowed_admin_changed_accept=0`。

电脑已有托管设置、又没在 `forceLoginOrgUUID` 或 `allowedAdminConsoleOrgUUIDs` 里点名：整份控制台被忽略。电脑自己的 hooks 仍记成会跑。电脑自己的 status line 在这个分支是 `unverified`。

`forceLoginOrgUUID` 点名该组织：即使 30 天锁还在，也接受命令。电脑 hooks 和控制台 hooks 都跑。电脑 status line 不生效，控制台的生效。

组策略 `disableAllHooks: true`：控制台和开发者的 hooks、status line 关掉，电脑 hooks 仍跑，电脑 status line 不生效。

组策略里的 hooks 加到组织级上：`console_hooks_scheduled=2`。

一个读不了的 `PreToolUse`：控制台 hooks 一个都不加载，`settings_error=1`，`/status` 仍点名 hooks，开发者可以继续。电脑 hooks 会不会一起掉，`unverified`。控制台 statusLine 仍应用。

`policyHelper`：即使两个组织键都写了，控制台仍被忽略。`Gateway-managed Claude Code` 在约定条件下，两项和 connection 都不从控制台来。

`allowManagedHooksOnly`：开发者 hooks 不跑，控制台 hooks 仍跑。

控制台 JSON 里的 `permissions.allow`、`sandbox.enabled`、`requiredMinimumVersion` 一律不应用。挡住旧客户端的版本号只认电脑上的托管设置。

hook 回答 `allow`、又没有 deny 或 ask 规则匹配：不询问就执行。JSON 打不开 sandbox。没有别的设置打开 sandbox 时，Bash 在 sandbox 外。Allowed egress hosts（没有 `*`）打开之后在 sandbox 内。原生 Windows 或 sandbox 起不来，仍在外面。deny 或 ask 已经匹配时，静默放行不发生，之后怎么处置是 `unverified`。
