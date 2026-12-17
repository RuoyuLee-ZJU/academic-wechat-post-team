#!/usr/bin/env python3
"""Extract five recommendation titles as a candidate JSON file for review."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from lxml import html

SKILL_DIR = Path(__file__).resolve().parents[1]
RECOMMENDATIONS = SKILL_DIR / 'assets' / 'recommendations.json'


def validate_titles(titles):
    if not isinstance(titles, list) or len(titles) != 5:
        raise ValueError('往期推荐必须包含五条标题。')
    if any(not isinstance(title, str) or not title.strip() or title.lstrip().startswith('●')
           or any(ord(char) < 32 for char in title) for title in titles):
        raise ValueError('每条推荐须有完整的单行标题，JSON 中不含项目符号。')
    if len({title.strip() for title in titles}) != 5:
        raise ValueError('五条推荐不能重复。')
    return titles


def load_titles(path):
    return validate_titles(json.loads(path.read_text(encoding='utf-8')))


def titles_from_html(text):
    root = html.fragment_fromstring(text, create_parent='div')
    headings = root.xpath('.//p[normalize-space(string(.))="往期推荐"]')
    if len(headings) != 1:
        raise ValueError('需唯一的“往期推荐”模块。')
    rows = [node.text_content().strip() for node in headings[0].itersiblings('p')]
    if any(not row.startswith('●') for row in rows):
        raise ValueError('每条推荐必须以●开头。')
    return validate_titles([row[1:] for row in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='排版后的 HTML 或含 HTML 的 TXT')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('-o', '--output', type=Path, help='仅创建 Skill 目录外的新候选 JSON')
    mode.add_argument('--dry-run', action='store_true', help='仅输出 JSON（默认）')
    args = parser.parse_args()
    try:
        titles = titles_from_html(args.source.read_text(encoding='utf-8'))
        payload = json.dumps(titles, ensure_ascii=False, indent=2) + '\n'
        if args.output is None:
            print(payload, end='')
        else:
            output = args.output.resolve()
            if output.is_relative_to(SKILL_DIR):
                raise ValueError('候选文件须保存到 Skill 目录外，供维护者审阅后提交。')
            with output.open('x', encoding='utf-8') as stream:
                stream.write(payload)
            print(output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f'{exc}\n')


if __name__ == '__main__':
    main()
