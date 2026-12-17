#!/usr/bin/env python3
"""Local fixture: a UserPromptSubmit hook that only reads `prompt` misses images and documents (2.1.348 adds `attachments`).

Sources (read 2026-12-16, Asia/Shanghai):
  Changelog 2.1.348:
    Added `attachments` to the input of `UserPromptSubmit` hooks: the images and documents
    sent with the prompt, with a file path for each image
  Hooks reference, "UserPromptSubmit input":
    On v2.1.348 or later, they receive an `attachments` array for images and documents sent
    with the prompt. Each entry has a `type` of `image` or `document`, and can have a
    `media_type` and a saved image's `file_path`. Files referenced by path, such as with `@`,
    aren't listed.

Pure local model. No network, no Claude Code run. The hook input before 2.1.348 is modeled
from the docs sentence "On v2.1.348 or later". The sample inputs below are illustrative,
shaped only by the fields the docs name; they are not captured from a real session.
Whether `attachments` is an empty array or absent when nothing is attached, and whether a
document entry ever has a `file_path`, is not stated -> 'unverified'.
"""
from __future__ import annotations

import json
import re

FAILS: list[str] = []
SECRET = re.compile(r"(?i)(api[_-]?key|password|token)\s*[:=]\s*\S+")


def hook_input(case: dict) -> dict:
    base = {"hook_event_name": "UserPromptSubmit", "prompt": case["prompt"]}
    if case["version"] >= (2, 1, 348) and case.get("sent_with_prompt"):
        base["attachments"] = case["sent_with_prompt"]
    return base


def text_only_gate(inp: dict) -> str:
    """A hook that inspects only the prompt text."""
    return "block" if SECRET.search(inp["prompt"]) else "allow"


def attachment_aware_gate(inp: dict) -> str:
    """Scan the prompt text, then every attachment's saved file if it has a file_path."""
    if text_only_gate(inp) == "block":
        return "block"
    for a in inp.get("attachments", []):
        path = a.get("file_path")
        if not path:
            return f"unverified(no file_path on {a['type']})"
        with open(path, encoding="utf-8", errors="replace") as f:
            if SECRET.search(f.read()):
                return f"block({a['type']} content)"
    return "allow"


CASES = [
    # secret typed in the prompt: the text-only hook already catches it
    ({"name": "secret in prompt text", "version": (2, 1, 348), "prompt": "deploy with password=hunter2"},
     "block", "block"),
    # screenshot sent with the prompt, harmless text: before 2.1.348 the hook cannot see it
    ({"name": "image attached, 2.1.347", "version": (2, 1, 347), "prompt": "check this screenshot",
      "sent_with_prompt": [{"type": "image", "media_type": "image/png", "file_path": "SHOT"}]},
     "allow", "allow"),
    # same on 2.1.348: attachments lists the image with its file path
    ({"name": "image attached, 2.1.348", "version": (2, 1, 348), "prompt": "check this screenshot",
      "sent_with_prompt": [{"type": "image", "media_type": "image/png", "file_path": "SHOT"}]},
     "allow", "block(image content)"),
    # @ path reference: docs say it is not listed in attachments
    ({"name": "@file reference, 2.1.348", "version": (2, 1, 348), "prompt": "check @shot.txt",
      "referenced_by_path": True},
     "allow", "allow"),
]


def main() -> int:
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        shot = os.path.join(tmp, "shot.txt")
        with open(shot, "w", encoding="utf-8") as f:
            f.write("OCR of the screenshot: api_key=sk-demo-123\n")
        for case, want_text, want_aware in CASES:
            case = dict(case)
            if case.get("sent_with_prompt"):
                case["sent_with_prompt"] = [dict(a, file_path=shot) for a in case["sent_with_prompt"]]
            inp = hook_input(case)
            got_text, got_aware = text_only_gate(inp), attachment_aware_gate(inp)
            ok = (got_text, got_aware) == (want_text, want_aware)
            if not ok:
                FAILS.append(f"{case['name']}: want {(want_text, want_aware)}, got {(got_text, got_aware)}")
            fields = sorted(k for k in inp if k in ("prompt", "attachments"))
            note = " (@ reference not listed)" if case.get("referenced_by_path") else ""
            print(f"{'ok ' if ok else 'BAD'} {case['name']}: fields={fields}{note} "
                  f"text_only={got_text} attachment_aware={got_aware}")
            print("    input:", json.dumps({k: ("[...]" if k == "attachments" else v) for k, v in inp.items()},
                                            ensure_ascii=False))
    print("network=0 claude_invoked=0")
    print("result=" + ("pass" if not FAILS else "fail"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
