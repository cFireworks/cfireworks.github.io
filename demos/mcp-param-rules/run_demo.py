#!/usr/bin/env python3
"""本地夹具：按 Claude Code 权限文档描述的参数匹配规则，模拟 MCP 工具的 deny/ask 参数规则。

没有运行 Claude Code。规则语义取自 Permissions 页「Match by input parameter」：
- 只匹配工具输入的顶层字段
- 一条规则只写一个参数
- 值里的 * 匹配任意字符序列；没有 * 时精确匹配
- 模型省略的参数永远不匹配
- 比较的是 Claude 发出的字面输入
- 规则顺序 deny -> ask -> allow
changelog 2.1.352：「Added support in settings files for deny and ask rules on one parameter of an MCP tool,
such as mcp__github__create_pull_request(repo:acme*)」
Permissions 页（核对时）仍写：「When Claude Code loads a settings file, it skips any mcp__ rule that has parentheses.」
夹具把两种说法各算一遍，标成 changelog_2_1_352 与 permissions_page_as_read，不判断哪个是真实行为。
"""
import fnmatch
import re
import sys

RULE = re.compile(r"^(?P<tool>[A-Za-z0-9_.*-]+?)(?:\((?P<param>[^:()]+):(?P<value>.*)\))?$")


def parse(rule):
    m = RULE.match(rule)
    if not m:
        raise ValueError("bad rule: " + rule)
    return m.group("tool"), (m.group("param").strip() if m.group("param") else None), m.group("value")


def tool_matches(pattern, tool):
    return fnmatch.fnmatchcase(tool, pattern)


def rule_matches(rule, tool, args):
    rtool, param, value = parse(rule)
    if not tool_matches(rtool, tool):
        return False
    if param is None:
        return True
    if param not in args:  # 省略的参数永远不匹配
        return False
    v = args[param]
    if not isinstance(v, (str, int, float, bool)):  # 只匹配标量顶层字段
        return False
    text = v if isinstance(v, str) else str(v).lower() if isinstance(v, bool) else str(v)
    if "*" in value:
        return fnmatch.fnmatchcase(text, value)
    return text == value


def decide(settings, tool, args, source):
    skipped = []
    active = {kind: list(settings.get(kind, [])) for kind in ("deny", "ask", "allow")}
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
    for kind in ("deny", "ask", "allow"):
        for rule in active[kind]:
            _, param, _ = parse(rule)
            if kind == "allow" and param is not None and rule.startswith("mcp__"):
                continue  # MCP allow 规则带 specifier 时不匹配任何调用
            if rule_matches(rule, tool, args):
                return kind, rule, skipped
    return "default", None, skipped


SETTINGS = {
    "deny": ["mcp__github__create_pull_request(repo:acme*)"],
    "ask": ["mcp__github__merge_pull_request(repo:acme-prod)"],
    "allow": ["mcp__github__*"],
}

CASES = [
    # (说明, 工具, 参数, changelog 解读下期望, 权限页旧说法下期望)
    ("repo 以 acme 开头，命中 deny 参数规则", "mcp__github__create_pull_request", {"repo": "acme-web", "title": "x"}, "deny", "allow"),
    ("repo 不以 acme 开头，deny 不命中，落到 allow", "mcp__github__create_pull_request", {"repo": "other/web"}, "allow", "allow"),
    ("省略 repo，参数规则不匹配", "mcp__github__create_pull_request", {"title": "x"}, "allow", "allow"),
    ("ask 参数规则精确匹配 repo", "mcp__github__merge_pull_request", {"repo": "acme-prod"}, "ask", "allow"),
    ("ask 参数规则不匹配别的 repo", "mcp__github__merge_pull_request", {"repo": "acme-prod-2"}, "allow", "allow"),
    ("repo 是嵌套对象，顶层之外不可匹配", "mcp__github__create_pull_request", {"repo": {"name": "acme-web"}}, "allow", "allow"),
]

ALLOW_PARAM = {"allow": ["mcp__github__create_pull_request(repo:other*)"]}


def main():
    ok = True
    print("settings:", SETTINGS)
    for desc, tool, args, want_new, want_old in CASES:
        d_new, r_new, _ = decide(SETTINGS, tool, args, "settings_changelog")
        d_old, r_old, skipped = decide(SETTINGS, tool, args, "settings_permissions_page")
        good = d_new == want_new and d_old == want_old
        ok &= good
        print(f"[{'ok' if good else 'FAIL'}] {desc}")
        print(f"    call={tool} input={args}")
        print(f"    changelog_2_1_352 -> {d_new} ({r_new}); permissions_page_as_read -> {d_old} ({r_old}); skipped={skipped}")
    # 同一条 deny 通过 --disallowedTools 传入：权限页说这种写法可用
    d_flag, r_flag, _ = decide(SETTINGS, "mcp__github__create_pull_request", {"repo": "acme-web"}, "cli_flag")
    good = d_flag == "deny"
    ok &= good
    print(f"[{'ok' if good else 'FAIL'}] 同一条 deny 经 --disallowedTools 传入 -> {d_flag} ({r_flag})")
    # MCP allow 规则带参数：不匹配任何调用
    d_allow, _, _ = decide(ALLOW_PARAM, "mcp__github__create_pull_request", {"repo": "other/web"}, "settings_changelog")
    good = d_allow == "default"
    ok &= good
    print(f"[{'ok' if good else 'FAIL'}] MCP allow 规则带参数 repo:other* -> {d_allow}（文档：不匹配任何调用）")
    # deny 优先于 allow，且与具体程度无关
    both = {"deny": ["mcp__github__create_pull_request(repo:acme*)"], "allow": ["mcp__github__create_pull_request"]}
    d_both, _, _ = decide(both, "mcp__github__create_pull_request", {"repo": "acme-web"}, "settings_changelog")
    good = d_both == "deny"
    ok &= good
    print(f"[{'ok' if good else 'FAIL'}] 参数 deny 与整工具 allow 同时命中 -> {d_both}")
    print("result=" + ("pass" if ok else "fail"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
