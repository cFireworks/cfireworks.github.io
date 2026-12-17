#!/usr/bin/env python3
"""Local fixture: "plugin uninstalled successfully" is not "its saved options and secrets are gone".

Sources (read 2026-12-13, Asia/Shanghai):
  Changelog 2.1.346 (Added):
    Added a warning to claude plugin uninstall and /plugin when a plugin's saved options
    or secrets may not have been deleted, with what to do next
  Plugin commands reference, "What an uninstall deletes and keeps":
    When you uninstall a plugin from the last scope it's installed at, Claude Code also deletes
    the plugin's stored options and secrets and its data directory, ~/.claude/plugins/data/<id>/.
    Some or all of them can stay:
      * With --keep-data, the data directory stays
      * When another installed plugin uses the same folder, the data directory stays
      * When Claude Code can't read the list of installed plugins back after it removes the plugin
        from that scope, the options, secrets, and data directory all stay. The uninstall still
        succeeds. The message lists what stayed and how to delete it, and with --json the result
        carries savedKept: "install_records_unreadable"
    If the failure line names a settings file, the plugin stays installed with everything it saved
    (failureCode: "settings_still_on").

Pure local simulation of those sentences. No network, no Claude Code run.
Anything the sentences do not state is reported as 'unverified'.
"""
from __future__ import annotations

FAILS: list[str] = []


def outcome(s: dict) -> dict:
    if s.get('settings_unconfirmed'):
        return {'uninstall': 'failed', 'options_secrets': 'kept', 'data_dir': 'kept'}
    if not s.get('last_scope', True):
        return {'uninstall': 'success', 'options_secrets': 'unverified', 'data_dir': 'unverified'}
    if s.get('records_unreadable'):
        return {'uninstall': 'success', 'options_secrets': 'kept', 'data_dir': 'kept'}
    data = 'kept' if (s.get('keep_data') or s.get('folder_shared')) else 'deleted'
    return {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': data}


CASES = [
    ({}, {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'deleted'}),
    ({'keep_data': True}, {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'kept'}),
    ({'folder_shared': True}, {'uninstall': 'success', 'options_secrets': 'deleted', 'data_dir': 'kept'}),
    ({'records_unreadable': True}, {'uninstall': 'success', 'options_secrets': 'kept', 'data_dir': 'kept'}),
    ({'settings_unconfirmed': True}, {'uninstall': 'failed', 'options_secrets': 'kept', 'data_dir': 'kept'}),
    ({'last_scope': False}, {'uninstall': 'success', 'options_secrets': 'unverified', 'data_dir': 'unverified'}),
]


def main() -> int:
    for s, want in CASES:
        got = outcome(s)
        ok = got == want
        if not ok:
            FAILS.append(f'{s}: want {want}, got {got}')
        print(f"{'ok ' if ok else 'BAD'} {s or '{last scope, nothing kept}'} -> {got}")
    print('result=' + ('pass' if not FAILS else 'fail'))
    return 0 if not FAILS else 1


if __name__ == '__main__':
    raise SystemExit(main())
