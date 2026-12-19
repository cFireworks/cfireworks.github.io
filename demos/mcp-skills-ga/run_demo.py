#!/usr/bin/env python3
"""本地夹具：按 Claude Code 文档描述，推演「MCP 技能在某种会话里是否可用」。

没有运行 Claude Code。依据是 2026-12-19 上午（Asia/Shanghai）读到的 MCP 文档
「Use skills from MCP servers」一节和 Skills 文档「Skills from MCP servers」一节，
以及 changelog 2.1.353 的一句：「Skills from MCP servers are now generally available」。

夹具只把文档里的条件写成判断，不代表真实 Claude Code 行为，也不判断 GA 是否改变了这些条件。
文档页没有标出版本号。
"""

IGNORED_IN_MCP_SKILL = [
    "allowed-tools", "disallowed-tools", "hooks", "model", "effort", "context",
    "agent", "background", "shell", "paths", "metadata",
    "! commands", "@ file references", "${CLAUDE_PROJECT_DIR}", "${CLAUDE_SESSION_ID}",
]


def availability(s):
    """返回 (是否可用, 原因)。s 是一个会话描述。"""
    if s["session"] in ("print", "sdk", "github_actions"):
        return False, "claude -p、GitHub Actions、Agent SDK 不支持"
    if s["session"] in ("cloud_cli", "slack", "scheduled", "project_thread", "self_hosted"):
        return False, "claude --cloud、Slack、scheduled tasks 等启动的云会话不支持"
    if s.get("gateway") or s.get("custom_base_url"):
        return False, "经网关、代理或自定义 ANTHROPIC_BASE_URL 连接时不支持"
    if s.get("compliance") in ("hipaa",) and s["signin"] == "login":
        return False, "组织开启 HIPAA 时不支持"
    if s.get("cloud_provider"):
        if s.get("disable_direct") is False:
            return True, "云厂商：管理员在 managed settings 设 disableDirectMcpSkills: false 后可用"
        return False, "云厂商：默认关闭，要管理员打开"
    if s["signin"] == "login" and s["plan"] in ("team", "enterprise"):
        if s.get("org_turned_on"):
            return True, "Team/Enterprise：组织已打开"
        if s.get("date", "") >= "2027-01-21" and not s.get("compliance"):
            if s.get("keep_disabled"):
                return False, "2027-01-21 之后，但组织选择了保持关闭"
            return True, "2027-01-21 起 Team/Enterprise 默认打开"
        return False, "Team/Enterprise 用 /login：组织打开之前是关闭的"
    if s["signin"] == "api_key" and s.get("compliance") in ("zdr", "cmek"):
        return False, "API key 登录且组织使用零数据保留或客户管理密钥时关闭"
    return True, "Pro/Max/Ultra 用 /login，或 API key / Console 登录：默认打开"


CASES = [
    ("个人 Max 套餐，终端交互会话", {"session": "terminal", "signin": "login", "plan": "max"}, True),
    ("同一账号，CI 里跑 claude -p", {"session": "print", "signin": "login", "plan": "max"}, False),
    ("同一账号，Agent SDK 脚本", {"session": "sdk", "signin": "api_key", "plan": "api"}, False),
    ("claude --cloud 启动的云会话", {"session": "cloud_cli", "signin": "login", "plan": "max"}, False),
    ("claude.ai/code 启动的云会话", {"session": "cloud_web", "signin": "login", "plan": "max"}, True),
    ("Team 套餐 /login，组织没动过设置，今天", {"session": "terminal", "signin": "login", "plan": "team", "date": "2026-12-19"}, False),
    ("Team 套餐 /login，2027-01-21 之后，组织没动过设置", {"session": "terminal", "signin": "login", "plan": "team", "date": "2027-01-21"}, True),
    ("Team 套餐 /login，2027-01-21 之后，组织选择保持关闭", {"session": "terminal", "signin": "login", "plan": "team", "date": "2027-01-21", "keep_disabled": True}, False),
    ("Bedrock，管理员没设置", {"session": "terminal", "signin": "cloud", "plan": "cloud", "cloud_provider": True}, False),
    ("Bedrock，管理员设 disableDirectMcpSkills: false", {"session": "terminal", "signin": "cloud", "plan": "cloud", "cloud_provider": True, "disable_direct": False}, True),
    ("Max 套餐，经 LLM 网关连接", {"session": "terminal", "signin": "login", "plan": "max", "gateway": True}, False),
]


def main():
    ok = True
    print("changelog 2.1.353: Skills from MCP servers are now generally available")
    print("夹具按文档条件逐个判断，GA 不作为任何一条判断的输入。\n")
    for desc, s, want in CASES:
        got, why = availability(s)
        good = got == want
        ok &= good
        print(f"[{'ok' if good else 'FAIL'}] {desc}")
        print(f"    -> {'可用' if got else '不可用'}：{why}")
    print("\nMCP 技能里被忽略的本地技能特性：")
    for f in IGNORED_IN_MCP_SKILL:
        print("  -", f)
    good = len(IGNORED_IN_MCP_SKILL) == 15
    ok &= good
    print(f"[{'ok' if good else 'FAIL'}] 共 {len(IGNORED_IN_MCP_SKILL)} 项（11 个 frontmatter 字段 + 4 类正文特性）")
    print("result=pass" if ok else "result=fail")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
