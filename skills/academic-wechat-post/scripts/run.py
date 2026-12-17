#!/usr/bin/env python3
"""Run a bundled helper using the installed repository Python environment."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    scripts = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('helper', choices=('check_length', 'layout_docx', 'sync_recommendations', 'query_published'))
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    python = scripts.parents[2] / '.venv' / 'bin' / 'python'
    interpreter = str(python) if python.is_file() else sys.executable
    return subprocess.call([interpreter, str(scripts / (args.helper + '.py')), *args.arguments])


if __name__ == '__main__':
    raise SystemExit(main())
