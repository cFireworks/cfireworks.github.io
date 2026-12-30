---
title: "把多 Agent 团队装进 Skill：微软 Agensh 1.6 通用 Harness 拆解"
date: 2026-12-30 09:00:00
updated: 2026-12-30 09:00:00
categories:
  - AI Agent
tags:
  - AI Agent
  - Agent Harness
  - Skills
  - Multi-Agent
  - 工程实践
description: "微软 Agensh 1.6 把多 Agent 团队收成可安装的 Agent Skill：无需 Docker、无需 root，用 Gitea、Mattermost 和共享看板做去中心化协作。本文拆解 Skill 安装、三件套底座、僵局检测，以及同用户进程模型下的信任边界。"
draft: false
---

你在 Claude Code 里丢下一句：「用三个 Agent 写一份 2026 年 AI 进展报告。」过去要先拉起 Docker Compose、给每个 worker 配容器、再把编排脚本接到自己的仓库上。演示环境能跑，笔记本上往往卡在 root、镜像和端口。第二天任务改成「给 API 加限流并补测试」，同一套容器编排又得重来一遍。

把多 Agent 团队装进 Skill。微软开源项目 [microsoft/Agensh](https://github.com/microsoft/Agensh) 在北京时间 2026-12-29 22:29:41 发布 [v1.6](https://github.com/microsoft/Agensh/releases/tag/v1.6)（`published_at` `2026-12-29T14:29:41Z`）。这一版把原先面向软件工程 benchmark 的 Docker Compose 多容器框架，改成可安装的通用多 Agent Harness：无需 Docker、无需 root，Claude Code、Codex、Copilot 用一条 Skill 就能在本机拉起一支去中心化团队。

我在 2026-12-30（Asia/Shanghai）核对了 [v1.6 Release](https://github.com/microsoft/Agensh/releases/tag/v1.6)，以及 tag `v1.6` 下的 [`agensh/README.md`](https://github.com/microsoft/Agensh/blob/v1.6/agensh/README.md)、[`SKILL.md`](https://github.com/microsoft/Agensh/blob/v1.6/agensh/skill/SKILL.md)、看板源码、[`install.sh`](https://github.com/microsoft/Agensh/blob/v1.6/install.sh)、benchmark 指南，还有 [Issue #54](https://github.com/microsoft/Agensh/issues/54)、[Issue #63](https://github.com/microsoft/Agensh/issues/63)、[PR #55](https://github.com/microsoft/Agensh/pull/55)、[PR #66](https://github.com/microsoft/Agensh/pull/66) 和论文 [arXiv:2612.34628](https://arxiv.org/abs/2612.34628)。没有在本机执行 `./install.sh`，也没有真正拉起过一支团队。下文命令按已核对文档整理。

[12 月 29 日](https://cfireworks.github.io/2026/12/29/2026-12-29-openai-agents-a2a-four-boundaries/)写过 Agent 之间怎么交接任务。[12 月 23 日](https://cfireworks.github.io/2026/12/23/2026-12-23-opus-5-6-harness-breaking-changes/)写过单 Agent Harness 的破坏性变更。今天看另一层：一支没有中央 Orchestrator 的团队，怎样被收成一条可安装的 Skill。

<!-- more -->

## 从「每 worker 一容器」走到本机 Skill

Agensh 1.0 / 1.5 的公开结果主要落在 ProgramBench、DeepSWE 这类软件工程任务上。1.5 的复现指南仍绑在 Docker Compose 栈上。v1.6 的 Release Note 写得很直接：现在可以把计划、报告、数据分析、评审或代码交给一支团队；安装一次之后，Claude Code、Codex 或 Copilot 就能用你自己的登录在本机拉起团队。Docker Compose 栈和 1.5 脚本已经去掉。要复现已发表的 1.5 结果，官方要求改用 [`v1.5`](https://github.com/microsoft/Agensh/tree/v1.5) tag。

作者的判断：Skill 化解决的是入口。团队能不能自己干活，取决于没有中央调度器的协作底座，以及本机进程模型的信任边界。

根 README 的 Quick start 给了一个非代码例子：三个 Agent 用 27 分钟写出演示报告。这是项目自己给出的记录，我没有复跑。

## 安装一次，三个 Harness 共用同一套运行时

`./install.sh` 只支持 Linux（x86_64 或 aarch64，glibc 2.28+，Git 2.32+）。依赖全部落到 `~/.agensh`。`opt/` 里用 SHA-256 校验的固定版本包括：Gitea 28.5.0、Mattermost 10.6.6、PostgreSQL 17.12、Node 24.24、Gitea MCP 1.4.0，以及 `uv` 和 Skill 自带的 Python 3.12。Mattermost MCP 0.5.1 从 PyPI 按版本号安装；文档写明，PyPI / npm 依赖及其传递依赖没有在这一层做哈希钉死。

安装器同时给三个 Harness 写入 `SKILL.md`：

- Claude Code：`~/.claude/skills/agensh/SKILL.md`，调用方式是 `/agensh <task>`
- Copilot：`~/.copilot/skills/agensh/SKILL.md`，同样是 `/agensh <task>`
- Codex：`~/.codex/skills/agensh/SKILL.md`，调用方式是 `$agensh <task>`

Codex 这一处值得单独记。文档写明：在 Codex 0.180 上试过，slash 命令是它自己的列表，Skill、插件、prompt 文件和 MCP server 都加不进去。输入 `/agensh` 会被拒绝并留在 prompt 里，把 `/` 改成 `$` 即可。`$agensh` 在 `codex exec` 里也能用。

更新走原子切换。新版本先放到 `versions/` 旁边，程序也各自就位，全部能跑之后再改 `opt/` 与 `app` 的符号链接。正在跑的团队继续用启动时的版本；之后新启动的团队才切到新版本。Gitea 是长驻进程，只有在没有团队运行时才会立刻换成新版本。

```bash
git clone https://github.com/microsoft/Agensh && cd Agensh
./install.sh
~/.agensh/bin/agensh doctor
```

从仓库里的某个 Git 项目启动时，可以这样拉起一支默认 4 人的团队：

```bash
# 先把任务写进文件。worker 看不到发起方的对话。
agensh start --task api-limits --request-file request.md --workers 4 --hours 4
agensh wait api-limits --timeout 540
agensh result api-limits
```

`start` 在团队开工后就返回。发起方 Agent 的会话可以结束，之后用 `agensh wait` 或 `agensh result` 接上。Skill 把发起方定义成 launcher，它自己不当 worker。

## 没有 Orchestrator 的三件套

`core/README.md` 把一次 run 画成：supervisor 拉起长驻 Gitea、本次 run 专用的 Mattermost + PostgreSQL、看板、身份服务，以及每个 worker 自己的 bridge、Harness 和 `mini-router`。服务默认只听本机。worker 之间靠共享仓库、聊天和看板对齐进度，彼此认领子任务、合并结果。

```mermaid
flowchart TB
  User["用户：/agensh 或 $agensh"] --> Skill["Launcher Skill"]
  Skill --> Start["agensh start"]
  Start --> Services["本机服务：长驻 Gitea / 本次 Mattermost / 共享看板"]
  Start --> Workers["多名 worker：bridge + Harness"]
  Services --> Router["每人一个 mini-router"]
  Router --> Workers
  Workers --> Services
  Skill --> Steer["watch / tell / add / remove"]
  Steer --> Workers
```

图按 2026-12-30 打开的 v1.6 `core/README.md` 与 `agensh/README.md` 画。每个 worker 有自己的 router，把 Gitea、Mattermost 和看板上的事件收成 ACP prompt。worker 把认领、PR 和笔记写回这些服务。团队里没有一个负责派活的中心 Agent。

### 长驻 Gitea：任务仓库和回写边界

Gitea 在第一个任务需要时启动，之后一直留着。每个任务有自己的私有组织和仓库。从本地 Git 仓库启动时，团队仓库从该仓库的 `HEAD` 复制历史；未提交改动不会带进去。结束时，结果写成原仓库里的分支 `agensh/<task>`，工作区保持原样。若这个分支正被 checkout，或上面有你自己的、团队 `main` 没有的提交，结果会改放到 `refs/agensh-team/<task>`。

`agensh start --task <name> --continue` 续跑同一任务：worker 拿到上次留下的仓库、PR、Issue 和看板笔记；Mattermost 每次都是新的。带 Git LFS 的仓库默认拒绝，因为团队 Gitea 不存 LFS 对象，worker 的 Git 也没有 LFS filter。显式加上 `--lfs-pointers` 才会启动，此时 worker 拿到的是 pointer 文件。

### 单次运行 Mattermost，加上每人一个 mini-router

每次 run 启动一套新的 Mattermost 和 PostgreSQL，结束即拆除。kickoff 是发给每个 worker 的私信。`agensh tell` 以管理员身份往团队频道广播，并打断每个 worker 的当前轮次。每个 worker 旁边有一个 TypeScript `mini-router`：听 Gitea 事件流和 Mattermost，把未读看板上下文塞进下一轮 prompt，失败则按退避重试。路由和重试是基础设施的事，选哪块活仍由 worker 自己决定。

### 共享看板：让过时笔记能被改掉

看板是 FastAPI 服务，数据落在任务自己的 SQLite 里，跨 run 保留。v1.6 允许任意 worker 修改或删除已经过时或写错的笔记。Release Note 写明，这是对张等人 2026 年论文 *Self-Managing Agent Teams Achieve Collective Intelligence* 中「共同维护共享上下文」想法的独立复现。Skill 包默认打开 `board_edits`，worker 因此多了 `board_edit` 和 `board_delete`。系统自己写的 `ONBOARD` / `RETIRE`、以及作者仍占着槽位的 `CLAIM`，不能被别人改。

同一版还处理了两处会污染共享记忆的旧逻辑。v1.6 源码里，笔记只在「类型相同、正文逐字相同、且没有 detail」时折叠；共享文件名或符号名不再被当成同一条发现。这对应 [Issue #63](https://github.com/microsoft/Agensh/issues/63) 描述的「矛盾笔记被合成一条共识」。`UPDATE_SUMMARY` 的渲染状态只剩作者自己后续 `FAIL` 带来的 `invalidated` / `local_failures`；[`verifier.py`](https://github.com/microsoft/Agensh/blob/v1.6/core/board-service/verifier.py) 只检查 evidence 字段是否缺失或是 `tbd`、`unverified` 这类占位词，不再根据 evidence 里出现 `pass`、`verified` 就打已验证标记。这对应 [Issue #54](https://github.com/microsoft/Agensh/issues/54)。Release Note 把这两处修复记在 [PR #66](https://github.com/microsoft/Agensh/pull/66) 和 [PR #55](https://github.com/microsoft/Agensh/pull/55) 名下。我在 2026-12-30 打开这两个 PR 页面时，它们仍显示为 open；行为变化以 v1.6 tag 源码为准。

另外两处语义也改了：原来的 `PATCH_SUMMARY` 更名为 `UPDATE_SUMMARY`；claim 不再一小时后消失，会一直显示到作者换领任务、退出、被移除，或本次 run 结束。需要旧的过期行为时，文档给出 `BOARD_CLAIM_TTL_SECONDS`。

## 中央编排和 Agensh 1.6 差在哪

| 维度 | 中央 Orchestrator 团队 | Agensh 1.6 Skill Harness |
| --- | --- | --- |
| 谁派活 | 一个主 Agent 拆任务、收结果 | worker 自己认领、合并、再领下一件 |
| 入口 | 通常要单独起服务或容器栈 | 安装成 Skill 后，在现有 Harness 里调用 |
| 进度真相 | 主 Agent 的上下文和汇总 | Gitea 的 `main` / PR / Issue，加上看板笔记 |
| 运行中纠偏 | 改主 Agent 的计划 | `agensh tell` 打断全部 worker；`add` / `remove` 改人数 |
| 结束条件 | 主 Agent 宣布完成 | 全员退休且无剩余工作，或空闲达到 `--idle-minutes` |
| 本机代价 | 隔离可以做得很重 | 默认同用户进程，门槛低，隔离也薄 |

作者的判断：去中心化把「谁有权改计划」从主 Agent 手里拿出来，交给正在干活的人。代价是发起方必须学会看僵局、看失败退出码，并在需要时人工介入。Skill 把启动变简单之后，这些运行期动作变成了日常操作。

## 跑起来之后：看见、纠偏、识别僵局

`agensh watch` 在任意终端里按秒刷新每个 worker 的 claim、token 和最后发言。三个 Harness 还各自接了原生状态栏：Claude Code 用 Skill 目录里的 plugin band，画在发起会话的输入框上方；Codex 用安装器写入的 MCP server 和 `status_line_provider`；Copilot 用 `statusLine` 脚本。`agensh tell` 向全部 worker 广播并打断当前轮次；`agensh add` / `agensh remove` 在团队工作期间扩缩人数。最后一个 worker 不能被 remove，结束整次 run 要用 `agensh stop`。

僵局（文档称 standstill）的判定是：还活着的 worker 都结束了当前轮次，并且 5 秒内没有新事件。系统随后追问他们在等什么、还有没有活、没有就退休。若再次僵住，最早隔 10 秒再问，然后 20 秒，按指数退避，最长间隔 10 分钟。与此同时，`agensh wait` 以退出码 `4` 返回，把每个 worker 最后说的话交给发起方 Agent，由它决定 `tell`、`stop` 或继续等。若空闲持续达到 `--idle-minutes`（默认 3 分钟），run 自动收尾，交付当时的 `main`。worker 若在一轮里沉默超过 `--stall-minutes`（默认 60 分钟），run 记为失败。prompt 连续失败时，`agensh wait` 以退出码 `5` 返回。

Benchmark 这边，v1.6 在 ProgramBench、DeepSWE 之外加上 Terminal-Bench（57 个任务）和 Terminal-Bench-Science（10 个任务）。跑法也改了：整支团队进任务镜像的同一个容器，容器外只留持有网关凭据的 model proxy。1.5 那种「一个 worker 一个容器」的 Compose 栈不再使用。

## 同用户进程模型下的信任边界

`agensh/README.md` 第 1 节写明：Everything is a process of one user on one system. 本机 Skill 路径上，容器只留给需要隔离的 benchmark。第 2.8 节把风险面写得很具体。

| 维度 | 本地 Skill 运行 | 单容器 Benchmark 运行 |
| --- | --- | --- |
| 执行身份 | 宿主用户；Claude Code `bypassPermissions`，Codex `approval_policy = never` 且无 sandbox | 容器内非 root 用户；部分任务镜像给 `sudo` |
| worker 之间 | 无 OS 级隔离，可互读对方凭据 | 仍是同一容器内的多进程，隔离边界是容器本身 |
| 模型凭据 | 走你自己的 Harness 登录 | 容器无外网直连网关，凭据留在旁边的 proxy |
| 网络 | 默认能用你环境里的网络；可用 `--no-web` 关掉 web 工具 | ProgramBench / DeepSWE 无 Internet；Terminal-Bench 系列按任务开放 |
| 适合场景 | 你愿意交给无人值守 Agent 的本机任务 | 必须隔离、或要按评测协议计分的任务 |

同用户权限共享是第一层。所有 worker 以启动者身份运行，能读宿主用户能读的文件和登录态。服务默认只听本机；看板上的名字是调用方自报的。board token 和 internal secret 用来挡住同机其他用户冒名写笔记、读私信或退休别人，挡不住同一 run 里的同伴互相冒充。文档原话是：看板防止 worker 误用 harness 身份发帖，防不住一个有敌意的 worker。

进程清理是第二层。会话结束和 run 结束时，启动器按环境变量标记、进程会话、以及从该会话间接拉起的子进程回收残留。worker 若借助外部守护进程再拉起容器、`systemd --user` 单元，或占用一个原本就在跑的 `tmux` 窗口，这些对象不会被自动回收。Skill 要求发起方 Agent 在结束后用 `docker ps -a`、`systemctl --user list-units`、`tmux list-windows -a` 做人工巡检，只删能从 worker 消息或会话记录里对上的那些。

Git 环境变量清洗是第三层，也是最值得抄进自研 Harness 的细节。从 hook 或其他仓库环境启动时，`GIT_DIR`、`GIT_WORK_TREE` 一类变量会把 Git 指到错误的仓库。启动器保证这些变量既进不了自己的 Git 命令，也进不了 worker。`GIT_ASKPASS`、`SSH_ASKPASS`、`GIT_AUTHOR_*`、`GIT_COMMITTER_*` 同样不会传给 worker：每个 worker 的 Git 使用自己的身份和团队 Gitea 凭据。`agensh gitea use` 读取的管理员 token `AGENSH_GITEA_TOKEN` 只留给 launcher。少了这一步，worker 可能在你以为的「团队仓库」之外，直接改到宿主工作区，或用你的身份提交。

Git + PR 模式泛化到非代码任务，是第四层代价。写长报告、做数据分析时，PR 评审能留下审计痕迹，也能逼作者把结论和证据放进可核对的 diff。对高度探索、或产物主要是二进制与图表的任务，认领、开 PR、互查、合并会变成一套协作仪式。v1.6 把 worker 指令改成不再假设面前有代码库，Git 仍被用来追踪团队进度。选任务时要先问：这份产物适不适合被拆成可合并的变更。

## 给正在做 Agent Harness 的团队一份检查清单

1. **先决定隔离级别。** 本机 Skill 适合你本来就会交给无人值守 Agent 的任务。必须隔离时，走 benchmark 那条「整队进一个容器」的路径，或自己再包一层。
2. **把任务写成 worker 能独立执行的 request 文件。** 目标、范围、约束、验收方式和关键路径都要写进去。worker 看不到你和发起方 Agent 的对话。
3. **启动后立刻把观察面接上。** 把 Gitea / Mattermost 链接交给用户，另开终端跑 `agensh watch`。Harness 自己的状态栏只显示从该会话启动的团队。
4. **把 `wait` 的退出码写进 launcher 循环。** `0` 结束，`3` 继续等，`4` 处理僵局，`5` 处理 worker 失败。僵局时先读 `agensh messages`，再决定 `tell`、问用户或 `stop`。
5. **清洗会改写仓库指向和提交身份的环境变量。** 至少剥掉 `GIT_DIR`、`GIT_WORK_TREE`、askpass 和 author / committer 变量，管理员 token 不要进 worker 环境。
6. **结束后续扫外部残留。** 自动回收覆盖 worker 自己的进程树。容器、`systemd --user`、既有 tmux 窗口要按会话记录人工核对。
7. **共享记忆要允许纠错，也要拒绝假合并。** 过时笔记需要可编辑、可删除；两条互相矛盾的发现必须同时可见。用关键词给「已验证」盖章，会把失败证据渲染成成功。
8. **非代码任务先做小规模试跑。** 默认 4 个 worker。报告类任务先看 PR 仪式是否值得；探索性任务考虑更短的 `--hours` 和更勤的 `tell`。

维护者还可以抽查：Codex 里 `/agensh` 是否被拒绝、带 `GIT_DIR` 的环境会不会写错仓库、矛盾 `FACT` 是否同时可见、僵局时 `wait` 是否先返回 `4`，以及 worker 拉起的容器在 run 结束后是否仍需人工巡检。

## 团队能自己合并进度之后，Harness 要守住的是边界

回到开头那句「用三个 Agent 写报告」。Skill 让启动成本降到一次安装、一条命令。团队能不能把报告写完，取决于 Gitea 上的合并、Mattermost 上的打断、看板上的纠错，以及僵局时有没有人接手。本机跑起来之后，真正要盯住的是同用户权限、进程清理盲区、Git 环境变量，以及 PR 流程套到非代码产物上的开销。Agensh 1.6 把多 Agent 团队装进了 Skill；用它的人仍要按任务选择隔离级别，并在 run 结束后把现场收回来。

## 扩展阅读

* [Agensh v1.6 Release](https://github.com/microsoft/Agensh/releases/tag/v1.6)
* [microsoft/Agensh](https://github.com/microsoft/Agensh)
* [agensh/README.md（v1.6）](https://github.com/microsoft/Agensh/blob/v1.6/agensh/README.md)
* [agensh/skill/SKILL.md（v1.6）](https://github.com/microsoft/Agensh/blob/v1.6/agensh/skill/SKILL.md)
* [core/README.md（v1.6）](https://github.com/microsoft/Agensh/blob/v1.6/core/README.md)
* [core/board-service/README.md（v1.6）](https://github.com/microsoft/Agensh/blob/v1.6/core/board-service/README.md)
* [Self-Managing Agent Teams Achieve Collective Intelligence（arXiv:2612.34628）](https://arxiv.org/abs/2612.34628)
* [Issue #54 Board tags a PATCH_SUMMARY as verified when its evidence says the tests failed](https://github.com/microsoft/Agensh/issues/54)
* [PR #55 Don't tag a patch verified when its evidence says the check failed](https://github.com/microsoft/Agensh/pull/55)
* [Issue #63 SharedLessons anchor-only deduplication can merge contradictory findings](https://github.com/microsoft/Agensh/issues/63)
* [PR #66 Preserve distinct findings and detail labels on the shared board](https://github.com/microsoft/Agensh/pull/66)
* [别把 Agent2Agent 当普通 RPC：拆解 OpenAI Agents SDK A2A 四条硬边界](https://cfireworks.github.io/2026/12/29/2026-12-29-openai-agents-a2a-four-boundaries/)

## 讨论

你现在拉起多 Agent 团队，入口是容器编排，还是现有 Coding Agent 里的一条 Skill？团队僵住时，launcher 会不会根据 `wait` 的退出码去 `tell` 或 `stop`？worker 以你的用户身份跑在本机时，Git 环境变量和结束后的容器 / tmux 残留，有没有进检查清单？我没有在本机安装 Agensh 1.6。上文按 2026-12-30 核对的 v1.6 Release、tag 文档与看板源码整理。
