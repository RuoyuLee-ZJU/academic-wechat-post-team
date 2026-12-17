#!/usr/bin/env python3
"""Synchronize the team skill, then run a bundled helper."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


HELPERS = ('check_length', 'layout_docx', 'sync_recommendations', 'query_published')


def main():
    scripts = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('helper', choices=('sync', *HELPERS))
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    root = scripts.parents[2]
    sync_only = args.helper == 'sync'
    if sync_only and args.arguments:
        parser.error('sync 不接受额外参数')
    launcher = root / 'team_skill.py'
    if not launcher.is_file():
        parser.exit(1, '找不到团队同步入口，请从团队 Git 仓库克隆并安装 Skill。\n')

    result = subprocess.call([sys.executable, str(launcher), 'sync'],
                             stdout=None if sync_only else sys.stderr)
    if result or sync_only:
        return result

    python = root / '.venv' / 'bin' / 'python'
    interpreter = str(python) if python.is_file() else sys.executable
    return subprocess.call([interpreter, str(scripts / (args.helper + '.py')), *args.arguments])


if __name__ == '__main__':
    raise SystemExit(main())
