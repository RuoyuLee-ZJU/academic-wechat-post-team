#!/usr/bin/env python3
"""Validate the default drafting structure and length of a WeChat DOCX."""
import argparse
import re
import sys
from pathlib import Path
from docx import Document

HEADINGS = ('文章摘要', '研究方法', '主要发现', '结论与启示')
SUBTITLES = re.compile(r'^(?:Abstract\s*0?1|Methods\s*0?2|Results\s*0?3|Conclusion\s*0?4)$', re.I)
CAPTION = re.compile(r'^图\s*\d+\s*[.．、:]')
FINDING = re.compile(r'^\s*[1-4][.、．\s]+\S')

def count(text):
    return sum(1 for c in text if not c.isspace() and c not in '●•')

def parse(path):
    sections = {h: [] for h in HEADINGS}
    seen = []
    current = None
    for p in Document(path).paragraphs:
        text = p.text.strip()
        if not text:
            continue
        compact = re.sub(r'\s+', '', text)
        heading = next((h for h in HEADINGS if h in compact and (p.style.name.lower().startswith('heading') or len(compact) < 42)), None)
        if heading:
            seen.append(heading)
            current = heading
        elif current and not SUBTITLES.fullmatch(text):
            sections[current].append((text, p.style.name))
    if seen != list(HEADINGS):
        raise ValueError('四个章节缺失、重复或顺序错误：' + repr(seen))
    abstract, methods, results, conclusions = (sections[h] for h in HEADINGS)
    if len(abstract) != 1 or len(methods) != 3 or len(conclusions) != 3:
        raise ValueError(f'结构错误：摘要{len(abstract)}段，方法{len(methods)}点，结论{len(conclusions)}点；应为1、3、3。')
    for section, entries in [('方法', methods), ('结论', conclusions)]:
        for text, style in entries:
            if not (style == 'WeChat Bullet' or re.match(r'^[●•]', text)) or not re.search(r'[：:]',text):
                raise ValueError(f'{section}条目需使用项目符号和“标题：说明”：{text[:30]}')
    findings = []
    for text, style in results:
        if CAPTION.match(text):
            if not findings or findings[-1]['caption']:
                raise ValueError('图注缺少对应发现或重复。')
            findings[-1]['caption'] = text
        elif style == 'WeChat Number' or FINDING.match(text):
            findings.append({'title': re.sub(r'^\s*[1-4][.、．\s]+', '', text), 'body': [], 'caption': None})
        elif findings:
            findings[-1]['body'].append(text)
        else:
            raise ValueError('发现标题前有正文。')
    if len(findings) not in (3,4) or any(len(f['body']) != 1 or not f['caption'] for f in findings):
        raise ValueError('需有3或4个发现，每个发现各含一段正文和一条图注。')
    numbers = {'文章摘要': count(abstract[0][0]), '研究方法': sum(count(x[0]) for x in methods),
               '主要发现': sum(count(f['title']) + count(f['body'][0]) for f in findings),
               '结论与启示': sum(count(x[0]) for x in conclusions)}
    individual = [count(f['title']) + count(f['body'][0]) for f in findings]
    return numbers, individual, abstract[0][0]

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('docx', type=Path)
    args = ap.parse_args()
    try:
        numbers, findings, abstract = parse(args.docx)
    except (ValueError, OSError) as e:
        print(f'检查失败：{e}', file=sys.stderr)
        return 2
    total = sum(numbers.values())
    limits = {'文章摘要': (300,450), '研究方法': (250,350), '主要发现': (900,1000), '结论与启示': (240,350), '正文合计': (2000,2100)}
    failures = []
    for name, n in [*numbers.items(), ('正文合计', total)]:
        low, high = limits[name]
        status = '通过' if low <= n <= high else '未通过'
        print(f'{name}：{n}字（{low}—{high}）{status}')
        if status == '未通过': failures.append(name)
    sentences = re.findall(r'[^。！？]+[。！？]', abstract)
    tail = sentences[-1].strip() if sentences and sentences[-1].strip() and abstract.rstrip().endswith(('。','！','？')) else ''
    tail_len = count(tail)
    tail_content = tail[len('研究指出'):].lstrip('，,') if tail.startswith('研究指出') else ''
    tail_ok = tail.startswith('研究指出') and 35 <= tail_len <= 40 and ('，' in tail_content or ',' in tail_content)
    print(f'摘要末句：{tail_len}字（以研究指出开头、句内逗号分隔、35—40字）' + ('通过' if tail_ok else '未通过'))
    if not tail_ok: failures.append('摘要末句')
    print('各发现字数（标题和正文）：' + '、'.join(map(str, findings)))
    print('统计包含中文、数字、字母和标点；不含空白、列表符号、主标题、章节标题、引用和图注。')
    if failures:
        print('未通过：' + '、'.join(failures), file=sys.stderr)
        return 1
    print('默认字数检查通过。')
    return 0
if __name__ == '__main__':
    raise SystemExit(main())
