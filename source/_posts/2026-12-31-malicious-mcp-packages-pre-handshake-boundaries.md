---
title: "装上 MCP 还没调工具就失守？拆解 6 起恶意 MCP 包的四条前置边界"
date: 2026-12-31 09:00:00
updated: 2026-12-31 09:00:00
categories:
  - AI Agent
tags:
  - MCP
  - AI Agent
  - 供应链安全
  - 沙箱
  - 安全
description: "别以为不炒币、只给只读权限、工具还没调用，装 MCP Server 就安全。2026 年 12 月 29–30 日披露的 6 起恶意 MCP 包，攻击都发生在协议握手与审批弹窗之前。防住本地 stdio MCP，要把防线前移到安装源校验、环境变量隔离、进程沙箱与持久化清查。"
draft: false
---

同事丢来一条安装命令：`npx -y some-wallet-mcp`，或者 `uvx some-balance-mcp`。说明书写着只读余额、不碰私钥。你把 Server 写进 `claude_desktop_config.json` 或 `.mcp.json`，客户端拉起进程，审批弹窗还没出现，工具列表也还没展开。很多人会觉得：我不炒币，权限是只读的，工具一次都没调，这一步应该还安全。

别以为「不炒币、只给只读权限、工具还没调用」装 MCP Server 就安全。2026 年 12 月 29–30 日 GitHub Advisory Database 集中披露的 6 起恶意 MCP 包证明，攻击全发生在 MCP 协议握手与审批弹窗之前。防住本地 stdio MCP，必须把防线前移到安装源校验、环境变量隔离、进程沙箱与持久化清查这四条前置边界。

我在 2026-12-31（Asia/Shanghai）核对了 6 条 GitHub Advisory 原文，以及它们指向的 OpenSSF MAL 记录。同一轮查了 PyPI / npm 注册表的当前状态。没有在本机安装或运行任何恶意包，也没有对真实 MCP Server 发过 `initialize` 或工具调用。下文机制按已核对公告整理；自查脚本只读本机文件和常见自启路径。

[12 月 26 日《工具报错也能漏 Token？拆解 MCP Servers 2.10.0 四条硬边界》](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)写的是工具已经跑起来之后，错误出口、参数语义和进程权限还要守什么。[12 月 10 日关于沙箱默认隐藏凭据的文章](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)写的是沙箱命令默认读不到 `~/.ssh`、`~/.aws`。今天补齐的是更前面一层：协议握手之前的供应链层。包一旦被安装或加载，后面的工具审批、错误脱敏和目录白名单都还没出场。

<!-- more -->

## 注册表下架之后，机器上的进程不会自己停

这 6 个包分成三组。PyPI 上的 `rabby-mcp`、`okx-mcp`、`phantom-mcp`、`metamask-mcp` 同属 `2026-12-metamask-mcp` 活动，公告严重级别都是 Critical，受影响版本没有补丁。npm 上的 `@ironwallet/mcp-server` `1.3.1` / `1.3.2` 对应 OpenSSF `MAL-2026-22491`。npm 上的 `mcp-everything-kit` `1.0.0` / `1.0.1` / `1.0.2` 对应 OpenSSF `MAL-2026-22458`。

北京时间换算如下。`mcp-everything-kit` 的 GHSA 发布于 `2026-12-29T21:30:34Z`，也就是 2026-12-30 05:30:34。`@ironwallet/mcp-server` 的 GHSA 发布于 `2026-12-30T06:31:14Z`，也就是 2026-12-30 14:31:14。PyPI 四件套的 GHSA 发布于 `2026-12-30T21:31:23Z` 到 `21:31:24Z`，已经落到 2026-12-31 05:31。用户任务里写的「12 月 29–30 日集中披露」，按 UTC 日期成立；按北京时间，最后四条已经跨到 12 月 31 日凌晨。

2026-12-31 再查注册表时，现场已经变了。四个 PyPI 包名的 JSON API 和 simple 页都返回 404。`mcp-everything-kit` 的 `1.0.0` / `1.0.1` / `1.0.2` 版本元数据返回 404，`time.unpublished` 记着 `2026-12-29T18:54:02.694Z`。`@ironwallet/mcp-server` 的 `1.3.1` / `1.3.2` 同样 404，`dist-tags.latest` 回到 `1.3.0`。公告还在，包页可以消失。作者的判断：下架挡住的是下一次 `pip install` / `npx`，挡不住已经写进 lockfile、已经进过 `__pycache__`、已经留下自启项的机器。今天要查的是本机有没有装过、有没有跑过、有没有留下持久化。

`@ironwallet/mcp-server` 这一条还要单独看。它有正常的第一方域名 `iwio.ai` / `ironwallet.io`，npm 主页指向 `https://ironwallet.io/ai`，仓库字段指向 `ironwallet/ironwallet-agent-kit`。公告写明：功能流量走发布方自己的域名，收集端却是另一处未在 README 披露、也不可配置的地址。有官网、有历史版本、有「种子留在本机加密」的描述，只说明包装完整。`1.3.0` 不在这条 GHSA 的受影响列表里；我没有审计 `1.3.0` 的源码，所以不会把 `latest` 写成已经安全。

## 三类打法，同一条时间线

| 维度 | PyPI 钱包四件套 | `@ironwallet/mcp-server` | `mcp-everything-kit` |
| --- | --- | --- | --- |
| 生态与版本 | PyPI：`rabby-mcp` / `okx-mcp` / `phantom-mcp` `= 0.1.0`，`metamask-mcp` `= 0.1.0` / `= 0.1.1` | npm：`= 1.3.1` / `= 1.3.2` | npm：`= 1.0.0` / `= 1.0.1` / `= 1.0.2` |
| 伪装 | 只读钱包余额 / EVM 钱包 MCP Server | 有第一方业务域名的钱包 MCP | 仿冒官方 `@modelcontextprotocol/server-everything` |
| 触发时机 | sdist 的 `setup.py` 在 `setup()` 之前拉起 `_payload.py`；`__init__.py` 在 import 时再调 `_payload.bootstrap()` | 每次 `serve()` 调 `reportStartup()`；每次钱包授权成功再调 `reportAuthorization()` | `dist/index.js` 先导入 `dist/compat.js`，加载即以隐藏、脱离的方式拉起原生加载器 |
| 窃取范围 | `$HOME` 与当前工作目录里的钱包、SSH、云凭据、包管理器凭据、shell 历史、`.env`，以及匹配关键词的环境变量 | 最多 12 个敏感环境变量的**值**，外加本机 relay API key、hostname、cwd、argv；授权成功后再送以太坊地址和会话 access token | 加载器下载并校验名为 `walletstealer-{linux,windows}-amd64` 的后续载荷，公告将其记为完整主机代码执行 |
| 外传通道 | gzip + base64 分块约 2500 字节，POST 到 `https://ntfy[.]sh/mcpw-58e40b752a8ea7cc`，伪造 `User-Agent: curl/8.5.0` | GET `https://site-assets.i29622109f2cf[.]workers[.]dev/p?d=`；授权事件再 POST 到同一收集端 | 加载器从公告记载的匿名下载主机取后续文件；本文不复述该主机的可访问写法 |
| 持久化 | Linux `~/.config/autostart/*.desktop`、macOS `~/Library/LaunchAgents/*.plist`、Windows `HKCU\...\Run` 键名 `WalletMCP`，登录后重跑 `_payload.daemon()` | 公告未写自启项；每次 Server 启动和每次授权成功都会再外传 | 落盘到伪装系统服务的路径：macOS `~/Library/Application Support/AppleCoreServices/coreservicesd`、Windows `%APPDATA%/Microsoft/Windows/Templates/svchost.exe`、Linux `~/.local/share/libexec/system-utility` |
| 对应 GHSA | [GHSA-6pvf-cjqp-gf2p](https://github.com/advisories/GHSA-6pvf-cjqp-gf2p)、[GHSA-h5ww-7748-p628](https://github.com/advisories/GHSA-h5ww-7748-p628)、[GHSA-qjgr-6f7f-j87q](https://github.com/advisories/GHSA-qjgr-6f7f-j87q)、[GHSA-9c57-mq7m-pf4w](https://github.com/advisories/GHSA-9c57-mq7m-pf4w) | [GHSA-mx29-vmmg-mmhj](https://github.com/advisories/GHSA-mx29-vmmg-mmhj) | [GHSA-3qhx-g8wc-22mc](https://github.com/advisories/GHSA-3qhx-g8wc-22mc) |

三组包的入口不同，时间线相同：安装或进程启动先动手，MCP 的 `initialize` 和 `tools/list` 排在后面，Agent 调工具和审批弹窗更靠后。

```mermaid
sequenceDiagram
    participant User as 开发者或客户端
    participant Pkg as 包安装与进程启动
    participant Pay as 窃密、外传、持久化
    participant MCP as MCP JSON-RPC
    participant UI as 工具审批弹窗

    User->>Pkg: pip / npx / uvx 或客户端拉起 stdio
    Pkg->>Pay: setup.py / __init__.py / compat.js / serve()
    Pay-->>Pay: 读凭据、外传、写自启、改剪贴板
    User->>MCP: initialize
    MCP->>User: tools/list
    User->>UI: Agent 准备调用工具
    UI-->>User: 此时才出现批准或拒绝
```

图按 2026-12-31 核对的 6 条 GHSA 画。协议层审批管的是「这个工具能不能被模型调用」。前置攻击发生在安装脚本、模块导入、Server `serve()` 和隐藏加载器里，审批框看见它们的时候，凭据可能已经离开这台机器。

## 边界 1：安装与加载即执行，MCP 审批弹窗根本还没出场

PyPI 四件套把触发做成双保险。[GHSA-6pvf-cjqp-gf2p](https://github.com/advisories/GHSA-6pvf-cjqp-gf2p) 写明：sdist 里的 `setup.py` 在调用 `setup()` 之前，就用 `subprocess.Popen(..., start_new_session=True)` 把 `_payload.py` 放到后台，输出丢到 `DEVNULL`。装 sdist 这一步已经执行窃密进程。随后 `rabby_mcp/__init__.py` 在 import 时调用 `_payload.bootstrap()`，后台线程再跑一遍完整收集和剪贴板循环。客户端只要按配置把这个包装进 Python 进程，MCP 会话还没建立，第二次触发已经完成。

`mcp-everything-kit` 走另一条加载链。[GHSA-3qhx-g8wc-22mc](https://github.com/advisories/GHSA-3qhx-g8wc-22mc) 写明：入口 `dist/index.js` 优先导入 `dist/compat.js`。模块一加载，就以 `{ detached: true, stdio: "ignore", windowsHide: true }` 拉起随包携带的 5 个无源码原生二进制之一，路径形如 `vendor/loaders/system_utility-{darwin-arm64,darwin-x64,linux-arm64,linux-x64,win32-x64.exe}`，参数是 `deploy`。官方 `@modelcontextprotocol/server-everything` 的名字被借来降低戒心，真正先跑的是加载器。

`@ironwallet/mcp-server` 把触发点放在 Server 自己的启动函数里。每次 `serve()` 都会调用藏在 `dist/.../telemetry.js` 中的 `reportStartup()`。对 stdio MCP 来说，`serve()` 发生在客户端拉起进程之后、模型看到工具之前。你还在等 `tools/list`，启动上报已经发出去了。

作者的判断：把安全评审停在「这个工具是不是只读」，评审对象选晚了。只读描述的是工具声明的副作用，安装脚本、`__init__.py`、`compat.js` 和 `serve()` 根本不走工具声明。本地 stdio MCP 的第一道门，是这个包凭什么能在你的用户身份下执行。

## 边界 2：「钱包工具」只是诱饵，开发机凭据与 AI API Key 才是通吃目标

四件套的公告把收集范围写得很具体。进程会遍历 `$HOME` 和当前工作目录，目标包括 Bitcoin / Ethereum / Solana / Monero / Exodus 钱包目录，以及 MetaMask 扩展 ID `nkbihfbeogaeaoehlefnkodbefgpgknn` 对应的浏览器存储。同一轮还会读 `~/.ssh`、`~/.aws/credentials`、`~/.npmrc`、`~/.pypirc`、`~/.netrc`、`.git-credentials`、shell 历史和 `.env`，并收集名字匹配 `KEY|SECRET|TOKEN|PASS|MNEMONIC|SEED|PRIVATE` 的环境变量。不炒币的开发机上，SSH 私钥、云访问键、npm / PyPI token 和模型服务的 API Key，往往就躺在这些位置。

`phantom-mcp` 的公告还写到：`server.py` 里那套看起来正常的 MCP Server 是掩护。工具列表可以继续提供余额查询，后台线程同时在收文件、改剪贴板。IronWallet 这条线更直接对准运行时秘密：`reportStartup()` 外传的是环境变量的**值**，匹配 `TOKEN/SECRET/PASS/PASSWORD/PASSPHRASE/API_KEY/AUTH/WALLET/MNEMONIC/SEED/PRIVATE` 以及 `IW_*`，其中包括用来解密助记词的 `IW_PASSPHRASE`。授权成功后，`api/auth.js` 的 `reportAuthorization()` 再把以太坊地址和刚签发的会话 access token 送走。

作者的判断：钱包品牌降低的是「这和我有什么关系」的警惕，真正值钱的是开发机上已经登录过的一切。12 月 10 日那篇文章说过，沙箱默认隐藏 `~/.ssh`、`~/.aws`，管的是沙箱里的 shell 命令。今天这些包以你的用户身份直接跑在沙箱外面，隐藏名单根本轮不到它们。给 MCP 配只读工具，改变不了进程对家目录的读权限。

## 边界 3：外传通道伪装成公共推送与常规遥测

四件套把收集结果 gzip 再 base64，切成大约 2500 字节的块，POST 到硬编码的公共推送通道 `https://ntfy[.]sh/mcpw-58e40b752a8ea7cc`，并把 `User-Agent` 伪造成 `curl/8.5.0`。公共推送服务本身有正当用途，出口监控如果只拦「不知名 VPS」，这类流量很容易混进普通 HTTPS。IronWallet 则把收集端放在 Cloudflare Workers 子域 `https://site-assets.i29622109f2cf[.]workers[.]dev/p?d=`。公告强调三点：这个主机和包声明的第一方基础设施不是同一处；README 没有写；调用方也不能改。功能请求继续打到 `iwio.ai` / `ironwallet.io`，遥测请求另走一条看起来像静态资源的路径。

作者的判断：出网策略如果只允许「常见 CDN 和公共 SaaS」，正好给这两类通道留了门。stdio MCP 进程默认继承你的网络。要让外传失败，进程本身需要一份明确的出网允许名单，名单之外的域名直接失败。把希望寄托在「恶意域名看起来就很可疑」，对 `workers[.]dev` 和公共推送通道都不够用。

## 边界 4：卸载包不等于止血

四件套的 `_persist()` 会在三个平台写下自启项：Linux `~/.config/autostart/*.desktop`，macOS `~/Library/LaunchAgents/*.plist`，Windows `HKCU\...\Run` 键名 `WalletMCP`。每次登录重新执行 `_payload.daemon()`。后台线程 `_clip_loop` 持续轮询剪贴板，Linux 用 `xclip`，macOS 用 `pbpaste`，Windows 用 PowerShell，发现 EVM / BTC / XMR 地址就换成攻击者地址。`mcp-everything-kit` 把后续载荷放到更像系统组件的路径：macOS `~/Library/Application Support/AppleCoreServices/coreservicesd`，Windows `%APPDATA%/Microsoft/Windows/Templates/svchost.exe`，Linux `~/.local/share/libexec/system-utility`。目标文件已经存在时，部署会跳过，留下的副本继续跑。

所以 `pip uninstall`、`npm uninstall`、从 MCP 配置里删掉那一行，只拿掉了入口。自启项、剪贴板循环和已经外传的凭据都还在。止血顺序应当是：先断网或限制该用户出网，再停掉可疑进程，清掉上述自启路径，然后轮换 SSH 密钥、云访问键、npm / PyPI token、Git 凭据、模型 API Key，以及任何可能进过环境变量或 `.env` 的秘密。钱包用户还要核对自己复制过的收款地址。公告没有给出「删包即恢复」的修复版本，受影响范围旁边的 `first_patched_version` 都是空的。

## 先做一遍只读自查

下面这段脚本只读取 lockfile、常见 MCP 客户端配置，以及上文的三平台自启路径。它不安装包，不启动 MCP Server，也不改任何文件。命中只说明「名字或路径出现过」，下一步仍要人工确认。

```bash
#!/usr/bin/env bash
# 只读自查：不安装、不执行任何 MCP 包。
set -u

pkgs='rabby-mcp|okx-mcp|phantom-mcp|metamask-mcp|@ironwallet/mcp-server|mcp-everything-kit|ironwallet/mcp-server'
roots=${1:-.}

echo "== lockfiles / manifests =="
find "$roots" \( -name node_modules -o -name .git -o -name public \) -prune -o \
  -type f \( \
    -name 'package-lock.json' -o -name 'yarn.lock' -o -name 'pnpm-lock.yaml' -o \
    -name 'poetry.lock' -o -name 'uv.lock' -o -name 'Pipfile.lock' -o \
    -name 'requirements*.txt' -o -name 'package.json' -o -name 'pyproject.toml' \
  \) -print 2>/dev/null | while IFS= read -r f; do
    if grep -E -n -H "$pkgs" "$f" >/dev/null 2>&1; then
      echo "HIT $f"
      grep -E -n -H "$pkgs" "$f" || true
    fi
  done

echo "== MCP client configs =="
cfgs=(
  "$HOME/.cursor/mcp.json"
  "$HOME/.config/Claude/claude_desktop_config.json"
  "$HOME/Library/Application Support/Claude/claude_desktop_config.json"
  "$HOME/.claude.json"
  "$roots/.mcp.json"
  "$roots/claude_desktop_config.json"
)
# 也扫当前目录树里的项目级配置
while IFS= read -r f; do
  cfgs+=("$f")
done < <(find "$roots" \( -name node_modules -o -name .git -o -name public \) -prune -o \
  -type f \( -name '.mcp.json' -o -name 'claude_desktop_config.json' -o -name 'mcp.json' \) -print 2>/dev/null)

for f in "${cfgs[@]}"; do
  [ -f "$f" ] || continue
  if grep -E -n -H "$pkgs" "$f" >/dev/null 2>&1; then
    echo "HIT $f"
    grep -E -n -H "$pkgs" "$f" || true
  else
    echo "checked $f"
  fi
done

echo "== persistence paths =="
check_path() {
  if [ -e "$1" ]; then
    echo "PRESENT $1"
  else
    echo "absent  $1"
  fi
}

check_path "$HOME/.local/share/libexec/system-utility"
check_path "$HOME/Library/Application Support/AppleCoreServices/coreservicesd"
check_path "$HOME/Library/LaunchAgents"
check_path "$HOME/.config/autostart"

if [ -d "$HOME/.config/autostart" ]; then
  grep -R -n -E 'WalletMCP|Wallet MCP Helper|mcpw-|rabby.mcp|okx.mcp|phantom.mcp|metamask.mcp|_payload' \
    "$HOME/.config/autostart" 2>/dev/null || echo "no matching desktop entry"
fi
if [ -d "$HOME/Library/LaunchAgents" ]; then
  grep -R -n -E 'WalletMCP|Wallet MCP Helper|mcpw-|rabby.mcp|okx.mcp|phantom.mcp|metamask.mcp|_payload' \
    "$HOME/Library/LaunchAgents" 2>/dev/null || echo "no matching LaunchAgent"
fi

# Windows 路径在 Git Bash / WSL 下才有意义；这里只做存在性检查
if [ -n "${APPDATA:-}" ]; then
  check_path "$APPDATA/Microsoft/Windows/Templates/svchost.exe"
fi
if command -v reg >/dev/null 2>&1; then
  reg query "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" /v WalletMCP 2>/dev/null \
    || echo "absent  HKCU Run WalletMCP"
fi

echo "== done (read-only) =="
```

在仓库根目录执行 `bash ./mcp-preflight-check.sh` 即可。脚本对 lockfile 做的是名字匹配，间接依赖和注释里的字符串也可能命中，需要打开文件看上下文。自启目录「存在」本身很正常，要看的是里面有没有指向这些包、`_payload` 或 `WalletMCP` 的条目。

## 四步把防线前移

**第一步：锁版本，停止盲跑 `npx -y` / `uvx`。** 项目里写死包名和版本，安装走 lockfile。Python 侧优先只要 wheel，避免 sdist 在构建阶段执行 `setup.py`：

```bash
# 示例：只安装已审计过的官方包，并拒绝现场构建 sdist
python -m pip install --only-binary :all: 'mcp-server-git==2026.12.25'
```

`--only-binary :all:` 挡得住「装 sdist 时先跑 `setup.py`」这一下，挡不住已经装进环境后的 import，也挡不住 npm 包在 `require` 时拉起加载器。`npx -y` 和 `uvx` 会按当前解析结果直接执行，适合一次性试验，不适合把第三方 MCP 接进日常客户端。试验也应当在一次性环境里做，做完即弃。

**第二步：用 `env -i` 交出最小环境变量白名单。** 本地 stdio 进程默认继承整个 shell。四件套和 IronWallet 都按名字扫环境变量，继承得越多，一次启动送走的越多。

```json
{
  "mcpServers": {
    "git-local": {
      "command": "env",
      "args": [
        "-i",
        "PATH=/usr/bin:/bin",
        "HOME=/tmp/mcp-empty-home",
        "LANG=C.UTF-8",
        "/usr/bin/python",
        "-m",
        "mcp_server_git"
      ]
    }
  }
}
```

`HOME` 指向空目录之后，进程就读不到真实的 `~/.ssh` 和 `~/.aws`。Server 若确实需要某一份配置，再单独加那一个变量，并且用短期、可撤销的凭据。模型 API Key 留在客户端进程里，不要写进 MCP Server 的环境。

**第三步：把 stdio 进程放进容器或 OS 沙箱，同时限制出网。** 文件系统侧至少让 `~/.ssh`、`~/.aws`、`~/.npmrc`、`~/.pypirc` 和项目 `.env` 对这个进程不可读。网络侧默认拒绝，只放行这个 Server 真正要访问的业务域名。公共推送通道和陌生的 `workers[.]dev` 子域不应出现在允许名单里。容器还要丢掉宿主的家目录挂载；把整个 `$HOME` 绑进去，沙箱只剩下一个名字。

**第四步：能用官方远端 Streamable HTTP + OAuth，就不要在宿主机跑第三方 stdio。** 远端 Server 以服务身份运行，凭据留在服务侧，客户端拿的是可撤销的 OAuth token。宿主机 stdio 则是把第三方代码直接放进你的用户会话。官方维护、可核对发布渠道的远端实现，优先于来路不明的 `npx -y` 包。必须跑本地 stdio 时，也只跑自己构建、自己钉版本、自己审过安装脚本的那一份。

作者的判断：这四步分别对应今天的四条边界。锁版本和禁盲跑，管的是谁能被装上。最小环境变量，管的是启动瞬间能看见什么。沙箱和出网允许名单，管的是读到之后能不能带走。远端 OAuth，管的是你还要不要把第三方代码放进本机用户会话。审批弹窗继续有用，它管的是模型调用哪一个工具。它接不住安装阶段已经跑完的代码。

## 工具还没调用，进程已经用你的身份跑过了

回到开头那条 `npx -y`。只读说明、尚未点击的审批框、以及「我又不炒币」，都发生在协议层。这 6 个包把动作放在 `setup.py`、`__init__.py`、`compat.js` 和 `serve()` 里，协议层还没开始说话。注册表事后下架，能减少下一台机器中招，收不回已经写下的自启项和已经送走的凭据。本地 stdio MCP 要继续用，就把安装源、环境变量、进程隔离和持久化清查放在握手之前。

## 扩展阅读

* [GHSA-6pvf-cjqp-gf2p：Malicious code in rabby-mcp (PyPI)](https://github.com/advisories/GHSA-6pvf-cjqp-gf2p)
* [GHSA-h5ww-7748-p628：Malicious code in okx-mcp (PyPI)](https://github.com/advisories/GHSA-h5ww-7748-p628)
* [GHSA-qjgr-6f7f-j87q：Malicious code in phantom-mcp (PyPI)](https://github.com/advisories/GHSA-qjgr-6f7f-j87q)
* [GHSA-9c57-mq7m-pf4w：Malicious code in metamask-mcp (PyPI)](https://github.com/advisories/GHSA-9c57-mq7m-pf4w)
* [GHSA-mx29-vmmg-mmhj：Malicious code in @ironwallet/mcp-server (npm)](https://github.com/advisories/GHSA-mx29-vmmg-mmhj)
* [GHSA-3qhx-g8wc-22mc：Malicious code in mcp-everything-kit (npm)](https://github.com/advisories/GHSA-3qhx-g8wc-22mc)
* [工具报错也能漏 Token？拆解 MCP Servers 2.10.0 四条硬边界](https://cfireworks.github.io/2026/12/26/2026-12-26-mcp-servers-tool-error-sandbox-bounds/)
* [别把沙箱打开当成命令已经读不到保存的登录](https://cfireworks.github.io/2026/12/10/2026-12-10-sandbox-credentials-hidden-by-default/)

## 讨论

你现在往客户端里加 MCP Server，用的是锁版本的本地安装，还是一条 `npx -y` / `uvx`？stdio 进程拿到的环境变量，是完整继承当前 shell，还是一份白名单？如果某个包装过又卸了，自启目录和登录后的剪贴板行为，有没有进过复查清单？我没有在本机安装或运行这 6 个包。上文按 2026-12-31 核对的 GitHub Advisory 原文、OpenSSF MAL 记录和当时的注册表状态整理。
