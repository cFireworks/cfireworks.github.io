#!/usr/bin/env python3
"""Local fixture: a Bash allow rule is not "this program is allowed however it is invoked" (2.1.347, xargs).

Sources (read 2026-12-15, Asia/Shanghai):
  Changelog 2.1.347 (Changed, breaking):
    Changed (breaking) Bash allow rules such as Bash(rm *) and Bash(sed *) to no longer
    cover those commands when xargs runs them: they now ask, or are refused in claude -p
  Permissions, "Wrappers":
    * xargs with no flags: an allow rule such as Bash(grep *) matches
      xargs grep pattern, but not xargs -n1 grep pattern.
    (This bullet was still on the page on 2026-12-15 08:21 Asia/Shanghai, unchanged from the
    2026-12-13 snapshot.)

Pure local model of those sentences. No network, no Claude Code run.
Before 2.1.347 the "no flags" case is modeled from the Permissions bullet, which is still published.
Whether the change also covers read-only inner commands such as grep, deny/ask rules, other wrappers,
or "| xargs" pipelines is not stated -> 'unverified'.
"""
from __future__ import annotations

FAILS: list[str] = []


def outcome(s: dict) -> str:
    """How an allow rule for the inner command treats a command that runs it through xargs."""
    if not s.get("via_xargs"):
        return "allow-rule-matches(direct command)"
    if s.get("flags"):
        return "not-covered(xargs with flags; Permissions bullet)"
    if s["version"] < (2, 1, 347):
        return "allow-rule-matches(xargs no flags stripped; Permissions bullet)"
    if s.get("inner_readonly_example"):
        return "unverified(read-only inner command; docs bullet still says matches)"
    return "refused(claude -p)" if s.get("print_mode") else "ask"


CASES = [
    # direct rm, allow Bash(rm *): still covered
    ({"version": (2, 1, 347)}, "allow-rule-matches(direct command)"),
    # xargs rm before the change: modeled from the still-published docs bullet
    ({"version": (2, 1, 346), "via_xargs": True},
     "allow-rule-matches(xargs no flags stripped; Permissions bullet)"),
    # xargs rm from 2.1.347: asks in an interactive session
    ({"version": (2, 1, 347), "via_xargs": True}, "ask"),
    # same, in claude -p: refused
    ({"version": (2, 1, 347), "via_xargs": True, "print_mode": True}, "refused(claude -p)"),
    # xargs with flags: already not covered by the docs bullet
    ({"version": (2, 1, 346), "via_xargs": True, "flags": True}, "not-covered(xargs with flags; Permissions bullet)"),
    ({"version": (2, 1, 347), "via_xargs": True, "flags": True}, "not-covered(xargs with flags; Permissions bullet)"),
    # xargs grep: docs example is grep and still says it matches; changelog says "such as" rm/sed
    ({"version": (2, 1, 347), "via_xargs": True, "inner_readonly_example": True},
     "unverified(read-only inner command; docs bullet still says matches)"),
]


def main() -> int:
    for s, want in CASES:
        got = outcome(s)
        ok = got == want
        if not ok:
            FAILS.append(f"{s}: want {want}, got {got}")
        label = dict(s)
        label["version"] = ".".join(map(str, s["version"]))
        print(f"{'ok ' if ok else 'BAD'} {label} -> {got}")
    print("network=0 claude_invoked=0")
    print("result=" + ("pass" if not FAILS else "fail"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
