#!/usr/bin/env python3
"""Verify that installed skill commands synchronize before processing a task."""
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
    assert initial in execute(work, *command, 'sync').stdout

    current = remote / SNAPSHOT
    recommendations = json.loads(current.read_text(encoding='utf-8'))
    recommendations[0] = '已审核的新标题'
    current.write_text(json.dumps(recommendations, ensure_ascii=False), encoding='utf-8')
    updated = commit('Update team recommendations')

    source = work / 'fixture.docx'
    create_docx(source)
    output = work / 'layout.html'
    result = execute(work, *command, 'layout_docx', str(source), '-o', str(output))
    assert updated in result.stderr
    rendered = html.fromstring(output.read_text(encoding='utf-8'))
    assert rendered.xpath('//*[@data-wechat-recommendation="1"]/text()') == ['●已审核的新标题']
    result = execute(work, *command, 'sync_recommendations', str(output))
    assert json.loads(result.stdout) == recommendations
    assert updated in result.stderr

    remote.rename(work / 'offline')
    execute(work, *command, 'sync', ok=False)
    blocked = work / 'blocked.html'
    execute(work, *command, 'layout_docx', str(source), '-o', str(blocked), ok=False)
    assert not blocked.exists()
    assert execute(member, 'git', 'rev-parse', '--short', 'HEAD').stdout.strip() == updated
    print('同步入口、辅助命令自动更新、最新版推荐、JSON 输出和断网停止均通过。')


if __name__ == '__main__':
    with TemporaryDirectory() as directory:
        verify(Path(directory))
