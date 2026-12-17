#!/usr/bin/env python3
"""Local fixture: a PostToolUse hook that audits Bash output can see little or none of it
when a command with `sleep` moves to the background (Claude Code 2.1.349).

Sources (read 2026-12-17, Asia/Shanghai):
  Changelog 2.1.349:
    Changed commands with a long `sleep` to run instead of being blocked, now on every
    provider; they move to the background at their timeout, or when you send a message
    Changed `PostToolUse` hooks to get little or no output from a command with `sleep`
    that moves to the background; `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1` avoids this
    but turns off all background tasks
  Tools reference, "Foreground commands that move to the background":
    When the timeout triggers the move, the result reports it explicitly: `Command did not
    complete within its 120s timeout and was moved to the background` ... followed by the
    task ID and the path of the file the output is being written to.
  Interactive mode, "How backgrounding works":
    Output is written to a file and Claude can retrieve it using the Read tool

Pure local model. No network, no Claude Code run. The tool_response a real session hands
to PostToolUse for a backgrounded sleep command was not captured; the changelog only says
"little or no output". The fixture therefore treats an empty stdout, or a stdout that only
carries the "moved to the background" notice, as "not the command's real output".
Whether a PostToolUse-style event fires again when the background task finishes is not
stated -> unverified.
"""
from __future__ import annotations

import re

FAILS: list[str] = []
MOVED = re.compile(r"moved to the background")
SECRET = re.compile(r"(?i)(api[_-]?key|password|token)\s*[:=]\s*\S+")


def naive_audit(tool_response: dict) -> str:
    """Hook that scans tool_response.stdout and reports 'clean' when nothing matches."""
    return "flag" if SECRET.search(tool_response.get("stdout", "")) else "clean"


def careful_audit(tool_response: dict) -> str:
    """Same scan, but refuses to call it clean when the command went to the background."""
    out = tool_response.get("stdout", "")
    if tool_response.get("backgrounded") or MOVED.search(out) or out.strip() == "":
        return "unknown(backgrounded or empty: check the output file later)"
    return "flag" if SECRET.search(out) else "clean"


# Illustrative inputs shaped by the docs; not captured from a real session.
CASES = [
    # command finished in the foreground: the hook sees the real output
    ({"name": "finished, output has secret", "stdout": "DB_PASSWORD=hunter2 loaded", "backgrounded": False},
     "flag", "flag"),
    ({"name": "finished, output clean", "stdout": "build ok", "backgrounded": False},
     "clean", "clean"),
    # sleep command moved to the background, hook gets no output
    ({"name": "sleep backgrounded, empty output", "stdout": "", "backgrounded": True},
     "clean", "unknown(backgrounded or empty: check the output file later)"),
    # sleep command moved to the background, hook gets only the notice
    ({"name": "sleep backgrounded, notice only",
      "stdout": "Command did not complete within its 120s timeout and was moved to the background (ID: b7). Output is being written to: /tmp/b7.output",
      "backgrounded": True},
     "clean", "unknown(backgrounded or empty: check the output file later)"),
]

for case, want_naive, want_careful in CASES:
    got_naive, got_careful = naive_audit(case), careful_audit(case)
    ok = got_naive == want_naive and got_careful == want_careful
    if not ok:
        FAILS.append(case["name"])
    print(f"{'ok  ' if ok else 'FAIL'} {case['name']}: naive={got_naive} | careful={got_careful}")

# Later, the background task's output file holds what the command really printed.
later_output = "waiting...\nexport TOKEN=abc123\ndone\n"
later = "flag" if SECRET.search(later_output) else "clean"
print(f"{'ok  ' if later == 'flag' else 'FAIL'} later read of output file: {later}")
if later != "flag":
    FAILS.append("later output file")

print("result=pass" if not FAILS else "result=fail " + ", ".join(FAILS))
