#!/usr/bin/env python3
"""Verify the daily skill sync and the network-free client launcher."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from lxml import html

from test_layout import create_docx

ROOT = Path(__file__).resolve().parents[1]
SKILL = Path('skills/academic-wechat-post')
SNAPSHOT = SKILL / 'assets/recommendations.json'


def execute(cwd, *args, ok=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=40)
    assert (result.returncode == 0) == ok, (args, result.stdout, result.stderr)
    return result


def verify(work):
    remote = work / 'source'
    remote.mkdir()
    shutil.copy2(ROOT / 'team_skill.py', remote)
    shutil.copy2(ROOT / '.gitignore', remote)
    shutil.copy2(ROOT / 'requirements.txt', remote)
    shutil.copytree(ROOT / SKILL, remote / SKILL, ignore=shutil.ignore_patterns('__pycache__'))
    execute(remote, 'git', 'init', '--initial-branch=main')

    def commit(message):
        execute(remote, 'git', 'add', '--all')
        execute(remote, 'git', '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                '-c', 'core.hooksPath=/dev/null', 'commit', '-m', message)
        return execute(remote, 'git', 'rev-parse', '--short', 'HEAD').stdout.strip()

    initial = commit('Initial skill')
    member = work / 'member'
    execute(work, 'git', 'clone', str(remote), str(member))
    installed_skill = work / 'installed-skill'
    installed_skill.symlink_to(member / SKILL, target_is_directory=True)
    command = (sys.executable, str(installed_skill / 'scripts/run.py'))
    receipt = member / '.team-skill' / 'last-sync-date'
    unavailable = work / 'offline'
    remote.rename(unavailable)
    launched = execute(work, sys.executable, str(member / 'team_skill.py'), 'run', '--',
                       sys.executable, '-c', 'print("client started")')
    assert launched.stdout.strip() == 'client started' and not launched.stderr
    assert not receipt.exists()
    first_failure = execute(work, *command, 'sync', ok=False)
    assert '正在同步远端 main' in first_failure.stdout
    assert not receipt.exists()
    unavailable.rename(remote)

    first = execute(work, *command, 'sync')
    assert initial in first.stdout and '正在同步远端 main' in first.stdout
    first_receipt = receipt.read_text(encoding='ascii')
    current = remote / SNAPSHOT
    recommendations = json.loads(current.read_text(encoding='utf-8'))
    original_title = recommendations[0]
    recommendations[0] = '已审核的新标题'
    current.write_text(json.dumps(recommendations, ensure_ascii=False), encoding='utf-8')
    updated = commit('Update team recommendations')

    source = work / 'fixture.docx'
    create_docx(source)
    output = work / 'layout.html'
    result = execute(work, *command, 'layout_docx', str(source), '-o', str(output))
    assert not result.stderr
    rendered = html.fromstring(output.read_text(encoding='utf-8'))
    assert rendered.xpath('//*[@data-wechat-recommendation="1"]/text()') == ['●' + original_title]
    assert execute(work, *command, 'sync').stdout == ''
    assert receipt.read_text(encoding='ascii') == first_receipt

    remote.rename(unavailable)
    # Same-day work still succeeds when Git cannot contact the remote.
    execute(work, *command, 'layout_docx', str(source), '-o', str(output))
    # An older receipt makes the next use eligible for a remote refresh.
    old_receipt = '2000-01-01\n'
    receipt.write_text(old_receipt, encoding='ascii')
    blocked = work / 'blocked.html'
    failure = execute(work, *command, 'layout_docx', str(source), '-o', str(blocked), ok=False)
    assert '正在同步远端 main' in failure.stderr and not blocked.exists()
    assert receipt.read_text(encoding='ascii') == old_receipt
    unavailable.rename(remote)

    result = execute(work, *command, 'layout_docx', str(source), '-o', str(output))
    assert updated in result.stderr
    rendered = html.fromstring(output.read_text(encoding='utf-8'))
    assert rendered.xpath('//*[@data-wechat-recommendation="1"]/text()') == ['●已审核的新标题']
    result = execute(work, *command, 'sync_recommendations', str(output))
    assert json.loads(result.stdout) == recommendations and not result.stderr
    assert execute(member, 'git', 'rev-parse', '--short', 'HEAD').stdout.strip() == updated
    print('启动无同步、每日首次同步、同日离线复用、失败重试和最新版排版均通过。')


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        verify(Path(directory))
