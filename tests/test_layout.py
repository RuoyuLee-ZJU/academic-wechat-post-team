#!/usr/bin/env python3
"""Build a small synthetic DOCX and verify both image modes and recommendation review."""
from __future__ import annotations

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

from docx import Document
from docx.shared import Inches
from lxml import html

SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'academic-wechat-post'
SCRIPTS = SKILL / 'scripts'
TEMPLATE = SKILL / 'assets' / '135editor-reference.html'
RECOMMENDATIONS = SKILL / 'assets' / 'recommendations.json'


def png(channel):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes((0, channel, 63, 136))))
            + chunk(b'IEND', b''))


def create_docx(path):
    doc = Document(SKILL / 'references' / 'wechat_post_docx_template.docx')
    first, citation, *rest = doc.paragraphs
    first.text = '样稿｜通勤方式与模拟排放比较'
    citation.text = '引用格式：测试作者. 模拟研究与通勤方式. 合成资料, 2026.'
    abstract = rest[1]
    abstract.text = '本文用合成数据比较两种通勤方式的 CO'
    abstract.add_run('2').font.subscript = True
    abstract.add_run(' 排放。本文仅用于验证排版。')
    citation.insert_paragraph_before().add_run().add_picture(BytesIO(png(1)), width=Inches(1))
    for n, paragraph in enumerate(rest[3:6], 1):
        paragraph.text = f'{n}、方法{n}： 对两组样本  计算指标。'
    expected = {'title': first.text, 'citation': citation.text, 'abstract': abstract.text}
    for index in range(3):
        finding, body, caption = rest[7 + index * 3:10 + index * 3]
        n = index + 1
        finding.text = f'{n}、模拟结果 {n}'
        body.text = f'第{n}组数值为  {12 + n} g/m'
        body.add_run('2').font.superscript = True
        body.add_run('，保留原文标点。。')
        caption.text = f'图{n}． 第{n}组模拟结果'
        if n != 2:
            caption.insert_paragraph_before().add_run().add_picture(BytesIO(png(n + 1)), width=Inches(1))
        expected.update({f'finding-title-{n}': f'模拟结果 {n}',
                         f'finding-body-{n}': body.text, f'finding-caption-{n}': caption.text,
                         f'method-label-{n}': f'●方法{n}：', f'method-body-{n}': ' 对两组样本  计算指标。',
                         f'conclusion-label-{n}': f'●启示{n}：', f'conclusion-body-{n}': ' 根据模拟结果调整方案。'})
    for n, paragraph in enumerate(rest[-3:], 1):
        paragraph.text = f'① 启示{n}： 根据模拟结果调整方案。'
    doc.save(path)
    return expected


def call(name, *args, ok=True):
    # Verify the renderer in the checkout under test, including unmerged changes.
    result = subprocess.run([sys.executable, str(SCRIPTS / (name + '.py')), *map(str, args)],
                            check=False, capture_output=True, text=True)
    assert (result.returncode == 0) == ok, result.stdout + result.stderr
    return result


def read_html(path):
    return html.fromstring(path.read_text(encoding='utf-8'))


def slot(root, name):
    node, = root.xpath('.//*[@data-wechat-slot=$name]', name=name)
    return node


def verify(directory):
    directory.mkdir(parents=True, exist_ok=True)
    source = directory / 'layout-fixture.docx'
    expected = create_docx(source)
    placeholder = directory / 'layout-preview.html'
    call('layout_docx', source, '-o', placeholder)
    template = read_html(TEMPLATE)
    preview = read_html(placeholder)
    assert {name: slot(preview, name).text_content() for name in expected} == expected
    assert preview.xpath('//sub/text()') == ['2']
    assert preview.xpath('//sup/text()') == ['2', '2', '2']
    assert all(slot(preview, key).get('src') == template.xpath('//img')[0].get('src')
               for key in ('cover', 'figure-1', 'figure-2', 'figure-3'))
    for expression in ('//img[not(@data-wechat-slot)]',
                       '//section[@style="display: flex;align-items: center;margin-bottom: 15px;"]'):
        assert [html.tostring(node) for node in preview.xpath(expression)] == [
            html.tostring(node) for node in template.xpath(expression)]
    rows = '//*[starts-with(@style,"display: flex;margin-bottom: 10px;")]'
    assert [row.xpath('.//strong')[0].text for row in preview.xpath(rows)] == ['1', '2', '3']
    assert [row.attrib for row in preview.xpath(rows)] == [row.attrib for row in template.xpath(rows)]

    real = directory / 'with-images' / 'layout.html'
    call('layout_docx', source, '-o', real, '--use-docx-images')
    with_images = read_html(real)
    for key, channel in (('cover', 1), ('figure-1', 2), ('figure-3', 4)):
        assert (real.parent / slot(with_images, key).get('src')).read_bytes() == png(channel)
    assert not with_images.xpath('//*[@data-wechat-slot="figure-2"]')
    assert slot(with_images, 'finding-caption-2').text_content() == expected['finding-caption-2']

    recommendations = [f'候选标题 {index}｜A & B < C' for index in range(1, 6)]
    # Simulate an edited 135editor export using nested spans and HTML entities.
    for node, title in zip(preview.xpath('//*[@data-wechat-recommendation]'), recommendations):
        node.text = '●' + title
    reviewed = directory / 'reviewed.html'
    reviewed.write_text(html.tostring(preview, encoding='unicode'), encoding='utf-8')
    original_hashes = [hashlib.sha256(path.read_bytes()).digest() for path in (TEMPLATE, RECOMMENDATIONS)]
    assert json.loads(call('sync_recommendations', reviewed).stdout) == recommendations
    candidate = directory / 'recommendations.candidate.json'
    call('sync_recommendations', reviewed, '-o', candidate)
    assert json.loads(candidate.read_text()) == recommendations
    call('sync_recommendations', reviewed, '-o', candidate, ok=False)
    call('sync_recommendations', reviewed, '-o', TEMPLATE, ok=False)
    custom = directory / 'recommendation-preview.html'
    call('layout_docx', source, '-o', custom, '--recommendations', candidate)
    assert read_html(custom).xpath('//*[@data-wechat-recommendation]/text()') == [
        '●' + title for title in recommendations]
    assert [hashlib.sha256(path.read_bytes()).digest() for path in (TEMPLATE, RECOMMENDATIONS)] == original_hashes
    assert preview.xpath('//*[@data-wechat-recommendation]/@style') == template.xpath(
        '//*[@data-wechat-recommendation]/@style')
    print('DOCX 两种图片模式、标题样式、全文与图注、推荐候选和原模板保护均通过。')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    if args.output_dir:
        verify(args.output_dir)
    else:
        with TemporaryDirectory() as temporary:
            verify(Path(temporary))
