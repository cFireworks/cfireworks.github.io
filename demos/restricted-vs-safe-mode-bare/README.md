# `--restricted`、`--safe-mode`、`--bare` 的本地对照

本地脚本。按 2026-11-29 08:37（Asia/Shanghai）打开的 [CLI reference](https://code.claude.com/docs/en/cli-reference) 里 `--restricted`、`--safe-mode`、`--bare`，[headless](https://code.claude.com/docs/en/headless#start-faster-with-bare-mode) 的 bare mode，[环境变量](https://code.claude.com/docs/en/env-vars) 里 `CLAUDE_CODE_RESTRICTED` 与 `CLAUDE_CODE_SAFE_MODE`，[权限模式](https://code.claude.com/docs/en/permission-modes#restricted-mode-refuses-bypasspermissions)，[错误页](https://code.claude.com/docs/en/errors#cloud-sessions-cannot-be-created-from-a-restricted-session)，以及 [hooks](https://code.claude.com/docs/en/hooks#permission-update-entries) 里 `setMode` 那句，在本地走一遍。

不调用 API，不访问网络，不启动 Claude Code，不读密钥，不装依赖，不把脚本写进 settings。

这是按官方页做的本地模拟，不是 Claude Code 运行时。`runtime_version_probe=0`。`--restricted` 写在 changelog 的 **2.1.248**（August 27, 2026）。写作时 GitHub 最新正式版仍是 **v2.1.332**。版本不做成运行时分支。

```bash
python3 demos/restricted-vs-safe-mode-bare/run_demo.py
```

stdout 最后一行是 `result=pass`。上一行是 `network=0 claude_invoked=0 runtime_version_probe=0`。

## 夹具在断言什么

`--restricted` 或进程环境 `CLAUDE_CODE_RESTRICTED=1`：`restricted=1`。同一变量出现在 settings 的 `env` 块里时 `settings_env_applied=0`，单独写在那里打不开模式。进程环境已经是 `1` 时，settings 里写成 `0` 也不改结果。

加载源：`managed=1`，带了 `--settings` 则 `settings_flag=1`，`user=0`，`project=0`，`local=0`。

工具：`command_or_code=0`，`webfetch=0`，`read=1`，`write=1`。页上没有被拆命令工具的名单，`member_list=not_on_page`。`--tools` 里单独写上 `WebFetch` 之后 `webfetch=1`，桶仍然是 0。只写 `Read,Write` 不会把 `WebFetch` 带回来。`--tools` 是不是一份排他名单，`tools_allowlist_exclusive=not_simulated`。

`Read` / `Write`：工作目录内 `allowed=1`。目录外 `allowed=0`，`reason=outside_working_directory`。`/work/repo-extra` 不算在 `/work/repo` 里面。`some of Claude Code's own files` 没有路径名单，看起来像 Claude 配置目录的路径也不放行，`own_files=not_simulated`。

`bypassPermissions`：`entered=0`，文案是 `Error: bypassPermissions not supported in restricted mode`。`--dangerously-skip-permissions` 走同一句。`setMode` 到这个模式 `applied=0`。

新建 cloud session：`created=0`，`contacted_server=0`，文案含 `they would not enforce it`。

旗标传入的 hook、plugin、MCP：各跑一次本地 `printf 1`，`command_ran=1`，同时 `command_or_code=0`。三次之外不再执行。user 设置里的 hook 不加载，`command_ran=0`。managed settings 会加载，其中 hooks 的命令能力 `managed_hook_commands=not_simulated`。

分类器：restricted 下 `classifier_approves=0`，`memory_exception_listed=0`。没有这面旗标时，例外仍列在页上，`memory_exception_listed=1`，分类器会不会放行 `not_simulated`。

`--safe-mode`：十五项定制 `custom_off=1`。`builtin_tools=normal`，`command_or_code_stripped=0`。托管政策的 hooks、status line、file-suggestion 记为 `apply`，不替它们编一条命令，`policy_payload=not_simulated`。managed plugins、managed skills、managed CLAUDE.md、policy MCP 为 0。旗标传入在这一面 `flag_passed=not_simulated`。`bypass` 与 `cloud` 为 `not_read`。直接子进程看到 `CLAUDE_CODE_SAFE_MODE=1`。

`--bare`：`--settings` 或插件旗标里的 hook、`sdk_callback`、user settings 里的 hook，都是 `hook_ran=0`、`command_ran=0`，`bash=1`。设置文件仍读。项目 `.mcp.json` 的 MCP 不跑。命令行传入的 MCP 只记 `mcp_cmdline_connects=1`，夹具不拉起进程。`--add-dir` 的技能仍加载，commands 与 agents 不加载。

`2.1.247` 记为 `unknown-option`。`2.1.248` 与 `2.1.332` 都接受旗标，`introduced=2.1.248`，`is_332_feature=0`。没有探测本机安装的 Claude Code。
