#!/usr/bin/env python3
"""Install and update the academic WeChat skill on macOS and Linux."""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import os
import shlex
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / 'skills' / 'academic-wechat-post'
REQUIREMENTS = ROOT / 'requirements.txt'
VENV = ROOT / '.venv'
PYTHON = VENV / 'bin' / 'python'
BEIJING = timezone(timedelta(hours=8))
AGENTS = {
    'codex': '.agents/skills',
    'claude': '.claude/skills',
    'cursor': '.cursor/skills',
}


def git(*command):
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    result = subprocess.run(
        ['git', '-C', str(ROOT), *command], env=env, capture_output=True,
        text=True, timeout=30,
    )
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f'Git 命令失败：{shlex.join(command)}')
    return result.stdout.strip()


def install_dependencies():
    fingerprint = hashlib.sha256(REQUIREMENTS.read_bytes()).hexdigest()
    receipt = VENV / '.requirements-sha256'
    if PYTHON.is_file() and receipt.is_file() and receipt.read_text().strip() == fingerprint:
        return
    if not PYTHON.is_file():
        subprocess.run([sys.executable, '-m', 'venv', str(VENV)], check=True)
    subprocess.run([str(PYTHON), '-m', 'pip', 'install', '-r', str(REQUIREMENTS)], check=True)
    receipt.write_text(fingerprint + '\n', encoding='utf-8')


def install(agents, use_system_python):
    targets = [Path.home() / AGENTS[agent] / SKILL.name for agent in dict.fromkeys(agents)]
    for target in targets:
        if target.is_symlink() and target.resolve() == SKILL:
            continue
        if target.exists() or target.is_symlink():
            raise RuntimeError(f'已有同名 Skill，请先迁走再重试：{target}')
    if use_system_python:
        if VENV.exists():
            raise RuntimeError(f'已有仓库虚拟环境 {VENV}，请用默认安装方式。')
        subprocess.run([sys.executable, '-c', 'import docx, lxml'], check=True)
    else:
        install_dependencies()
    for target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not (target.is_symlink() and target.resolve() == SKILL):
            target.symlink_to(SKILL, target_is_directory=True)
        print(f'{target} → {SKILL}')


def sync(receipt):
    if not (ROOT / '.git').exists():
        raise RuntimeError('请从团队 Git 仓库克隆此目录，再运行同步。')
    branch = git('branch', '--show-current')
    if branch != 'main':
        raise RuntimeError('同步检出须使用 main 分支。')
    if git('status', '--porcelain'):
        raise RuntimeError('同步检出有本地改动。请先处理改动，再同步。')
    remote = git('config', '--get', 'branch.main.remote')
    if not remote or remote == '.' or git('config', '--get', 'branch.main.merge') != 'refs/heads/main':
        raise RuntimeError('main 须跟踪团队远端的 main 分支。')
    today = datetime.now(BEIJING).date().isoformat()
    if receipt.is_file() and receipt.read_text(encoding='ascii').strip() == today:
        return

    print(f'{SKILL.name} 正在同步远端 main（北京时间 {today}）。', flush=True)
    git('fetch', '--no-tags', '--', remote, 'refs/heads/main')
    remote_head = git('rev-parse', 'FETCH_HEAD')
    try:
        git('merge-base', '--is-ancestor', 'HEAD', remote_head)
    except RuntimeError as exc:
        raise RuntimeError('本地提交领先于远端或已分叉。请使用干净的团队检出。') from exc
    git('merge', '--ff-only', remote_head)
    if PYTHON.is_file():
        install_dependencies()
    commit = git('rev-parse', '--short', 'HEAD')
    completed_date = datetime.now(BEIJING).date().isoformat()
    pending = receipt.with_suffix('.tmp')
    pending.write_text(completed_date + '\n', encoding='ascii')
    pending.replace(receipt)
    print(f'{SKILL.name} 已同步到 {commit}。', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    bootstrap = commands.add_parser('install', help='安装 Python 依赖并链接 Skill')
    bootstrap.add_argument('--agent', choices=AGENTS, action='append', help='可重复，默认 codex')
    bootstrap.add_argument('--use-system-python', action='store_true', help='使用当前已装好依赖的 Python')
    commands.add_parser('sync', help='北京时间当天首次使用时同步远端 main')
    run = commands.add_parser('run', help='从当前目录启动本地客户端')
    run.add_argument('command', nargs=argparse.REMAINDER, help='例如 -- codex')
    args = parser.parse_args()
    command = []
    if args.action == 'run':
        command = args.command[1:] if args.command[:1] == ['--'] else args.command
        if not command:
            parser.error('run 需要指定要启动的命令，例如 run -- codex')
    try:
        if command:
            env = os.environ.copy()
            if PYTHON.is_file():
                env['PATH'] = str(PYTHON.parent) + os.pathsep + env['PATH']
            return subprocess.call(command, env=env)

        lock_dir = ROOT / '.team-skill'
        lock_dir.mkdir(exist_ok=True)
        with (lock_dir / 'update.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if args.action == 'install':
                install(args.agent or ['codex'], args.use_system_python)
            else:
                sync(lock_dir / 'last-sync-date')
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'操作失败：{exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
