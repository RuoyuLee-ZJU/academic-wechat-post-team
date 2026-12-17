#!/usr/bin/env python3
"""Apply the bundled 135editor reference layout to a structured WeChat DOCX."""

from __future__ import annotations

import argparse
import html as html_lib
import re
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from docx import Document
from lxml import html

from sync_recommendations import RECOMMENDATIONS, load_titles


SKILL_DIR = Path(__file__).resolve().parents[1]
REFERENCE = SKILL_DIR / "assets" / "135editor-reference.html"
HEADINGS = ("文章摘要", "研究方法", "主要发现", "结论与启示")
SUBTITLES = {
    "文章摘要": re.compile(r"^Abstract\s*0?1$", re.I),
    "研究方法": re.compile(r"^Methods\s*0?2$", re.I),
    "主要发现": re.compile(r"^Results\s*0?3$", re.I),
    "结论与启示": re.compile(r"^Conclusion\s*0?4$", re.I),
}
LIST_NUMBER = r"(?:[0-9０-９]+|[一二三四五六七八九十百]+|[A-Za-z])"
LIST_MARKERS = re.compile(
    rf"^\s*(?:(?:[●•·▪◦○■□◆◇‣∙*−–—-]|[①-⑳❶-❿⑴-⒇]"
    rf"|[（(]{LIST_NUMBER}[）)]|{LIST_NUMBER}[.．、)）])\s*)+"
)


@dataclass
class Entry:
    text: str
    markup: str
    style: str
    paragraph: object
    image: bytes | None = None
    image_ext: str | None = None


def text_runs(paragraph):
    for item in paragraph.iter_inner_content():
        if hasattr(item, 'runs'):
            yield from item.runs
        else:
            yield item


def rich_markup(paragraph) -> str:
    pieces = []
    for run in text_runs(paragraph):
        value = html_lib.escape(run.text)
        if run.font.subscript:
            value = f"<sub>{value}</sub>"
        elif run.font.superscript:
            value = f"<sup>{value}</sup>"
        pieces.append(value)
    return "".join(pieces)


def bullet_body_markup(entry: Entry) -> str:
    raw = entry.paragraph.text
    match = re.search(r"[：:]", raw)
    if not match:
        raise ValueError(f"项目符号缺少冒号：{entry.text[:50]}")
    skip = match.end()
    pieces = []
    for run in text_runs(entry.paragraph):
        if skip >= len(run.text):
            skip -= len(run.text)
            continue
        value = html_lib.escape(run.text[skip:])
        skip = 0
        if run.font.subscript:
            value = f"<sub>{value}</sub>"
        elif run.font.superscript:
            value = f"<sup>{value}</sup>"
        pieces.append(value)
    return "".join(pieces)


def read_entries(source: Path) -> list[Entry]:
    doc = Document(source)
    out = []
    for paragraph in doc.paragraphs:
        images = paragraph._p.xpath(".//a:blip")
        if len(images) > 1:
            raise ValueError("一个段落含多张图片，请将图片分别放在独立段落。")
        image = None
        ext = None
        if images:
            rid = images[0].get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
            part = paragraph.part.related_parts[rid]
            image = part.blob
            ext = Path(part.partname).suffix.lower() or ".png"
        if paragraph.text.strip() or image:
            out.append(Entry(paragraph.text.strip(), rich_markup(paragraph), paragraph.style.name, paragraph, image, ext))
    return out


def heading_of(entry: Entry) -> str | None:
    text = re.sub(r"\s+", "", entry.text)
    for label in HEADINGS:
        if label in text and (entry.style.lower().startswith("heading") or len(text) < 42):
            return label
    return None


def split_sections(entries: list[Entry]):
    starts = [(i, heading_of(entry)) for i, entry in enumerate(entries) if heading_of(entry)]
    labels = [label for _, label in starts]
    if labels != list(HEADINGS):
        raise ValueError(f"DOCX 必须按顺序包含四个章节：{' / '.join(HEADINGS)}；检测到：{labels}")
    first = starts[0][0]
    preamble = entries[:first]
    citation = next((e for e in preamble if e.text.startswith("引用格式")), None)
    if citation is None:
        raise ValueError("DOCX 缺少“引用格式”段落。")
    titles = [entry for entry in preamble if entry.text and entry is not citation]
    if len(titles) != 1:
        raise ValueError("DOCX 在四节之前须有一段标题和一段引用格式。")
    sections = {}
    for j, (index, label) in enumerate(starts):
        end = starts[j + 1][0] if j + 1 < len(starts) else len(entries)
        content = entries[index + 1:end]
        if content and SUBTITLES[label].fullmatch(content[0].text.strip()):
            content = content[1:]
        sections[label] = content
    return preamble, titles[0], citation, sections


def split_bullet(entry: Entry) -> tuple[str, str]:
    text = LIST_MARKERS.sub("", entry.paragraph.text.lstrip())
    match = re.fullmatch(r"(.+?[：:])(.*)", text, re.S)
    if not match:
        raise ValueError(f"项目符号需包含“短标题：说明”：{entry.text[:50]}")
    label = "●" + match.group(1)
    body = match.group(2)
    if not body.strip():
        raise ValueError(f"项目符号缺少说明文字：{entry.text[:50]}")
    return label, body


def parse_findings(entries: list[Entry]):
    findings = []
    current = None
    for entry in entries:
        if entry.image:
            if current is None or current["image"] is not None:
                raise ValueError("发现图片的位置不明确，请将图片放在对应发现标题之后。")
            current["image"] = entry
            continue
        caption = re.match(r"^图\s*\d+\s*[.．、:：]\s*\S", entry.text)
        if caption:
            if current is None or current["caption"]:
                raise ValueError("图注没有对应的发现，或同一发现有多个图注。")
            current["caption"] = entry
            continue
        if entry.style == "WeChat Number" or re.match(r"^\s*[1-4][.、．\s]+\S", entry.text):
            title = re.sub(r"^\s*[1-4][.、．\s]+", "", entry.text).strip()
            current = {"title": title, "body": None, "caption": None, "image": None}
            findings.append(current)
            continue
        if current is None:
            raise ValueError(f"发现标题前出现正文：{entry.text[:50]}")
        if current["body"] is not None:
            raise ValueError("每个发现只支持一个正文段落，请先合并段落。")
        current["body"] = entry
    if len(findings) != 3 or any(not f["body"] or not f["caption"] for f in findings):
        raise ValueError("基准版式要求三个发现，每个发现各有一段正文和一条图注。")
    return findings


def slot(root, name):
    matches = root.xpath(".//*[@data-wechat-slot=$name]", name=name)
    if len(matches) != 1:
        raise ValueError(f"模板中需要唯一的排版位置：{name}")
    return matches[0]


def put_markup(node, value: str):
    fragment = html.fragment_fromstring(value, create_parent="div") if value else None
    for child in list(node):
        node.remove(child)
    node.text = fragment.text if fragment is not None else None
    if fragment is not None:
        node.extend(list(fragment))


def save_image(entry: Entry, output: Path, name: str) -> str:
    existing_dir = output.parent / "assets"
    if existing_dir.is_dir():
        for candidate in existing_dir.iterdir():
            if candidate.is_file() and candidate.name.isascii() and candidate.suffix.lower() == entry.image_ext and candidate.read_bytes() == entry.image:
                return f"assets/{candidate.name}"
    asset_dir = output.parent / "assets"
    asset_dir.mkdir(parents=True, exist_ok=True)
    path = asset_dir / f"wechat_{name}_{sha256(entry.image).hexdigest()[:10]}{entry.image_ext}"
    path.write_bytes(entry.image)
    return f"{asset_dir.name}/{path.name}"


def fixed_heading_snapshot(root) -> tuple[list[bytes], list[bytes]]:
    """Keep fixed section modules and finding rows, masking only finding wording."""
    section_modules = root.xpath(".//section[@style='display: flex;align-items: center;margin-bottom: 15px;']")
    finding_rows = root.xpath(".//section[starts-with(@style, 'display: flex;margin-bottom: 10px;')]")
    if len(section_modules) != 4 or len(finding_rows) != 3:
        raise ValueError("基准标题模块数量已变化，请明确适配后再排版。")
    fixed_sections = [html.tostring(node, with_tail=False) for node in section_modules]
    fixed_findings = []
    for node in finding_rows:
        row = deepcopy(node)
        labels = row.xpath(".//strong")
        if len(labels) != 2:
            raise ValueError("主要发现标题行应仅包含一个编号和一个标题。")
        put_markup(labels[1], "")
        fixed_findings.append(html.tostring(row, with_tail=False))
    return fixed_sections, fixed_findings


def render(source: Path, output: Path, placeholder_first_image: bool = True,
           template: Path = REFERENCE, recommendations: Path = RECOMMENDATIONS):
    if output.resolve() in {path.resolve() for path in (source, template, recommendations)}:
        raise ValueError("输出路径必须与输入、模板和推荐清单分开。")
    entries = read_entries(source)
    preamble, title, citation, sections = split_sections(entries)
    abstract = [e for e in sections["文章摘要"] if e.text]
    methods = [e for e in sections["研究方法"] if e.text]
    conclusions = [e for e in sections["结论与启示"] if e.text]
    findings = parse_findings(sections["主要发现"])
    if len(abstract) != 1 or len(methods) != 3 or len(conclusions) != 3:
        raise ValueError("基准版式要求：摘要一段、方法三点、结论三点。")

    root = html.fromstring(template.read_text(encoding="utf-8"))
    fixed_headings = fixed_heading_snapshot(root)
    put_markup(slot(root, "title"), title.markup)
    citation_span = slot(root, "citation")
    citation_block = citation_span.getparent()
    if citation_block.tag != "p":
        raise ValueError("基准 HTML 的引用格式段落结构已变化。")
    for child in list(citation_block):
        if child is not citation_span:
            citation_block.remove(child)
    citation_block.text = None
    citation_span.tail = None
    put_markup(citation_span, citation.markup)
    if citation_block.text_content() != citation.paragraph.text:
        raise ValueError("HTML 引用格式与 DOCX 原文不一致。")
    put_markup(slot(root, "abstract"), abstract[0].markup)

    for prefix, entries in (("method", methods), ("conclusion", conclusions)):
        for index, entry in enumerate(entries, 1):
            label, _ = split_bullet(entry)
            put_markup(slot(root, f"{prefix}-label-{index}"), html_lib.escape(label))
            put_markup(slot(root, f"{prefix}-body-{index}"), bullet_body_markup(entry))

    for index, finding in enumerate(findings, 1):
        put_markup(slot(root, f"finding-title-{index}"), html_lib.escape(finding["title"]))
        put_markup(slot(root, f"finding-body-{index}"), finding["body"].markup)
        put_markup(slot(root, f"finding-caption-{index}"), finding["caption"].markup)

    for index, recommendation in enumerate(load_titles(recommendations), 1):
        nodes = root.xpath(".//*[@data-wechat-recommendation=$index]", index=str(index))
        if len(nodes) != 1:
            raise ValueError(f"模板中需要唯一的第 {index} 条推荐位置。")
        put_markup(nodes[0], html_lib.escape("●" + recommendation))

    first_image = root.xpath(".//img")[0]
    image_nodes = [slot(root, name) for name in ("cover", "figure-1", "figure-2", "figure-3")]
    if any(node.tag != "img" for node in image_nodes):
        raise ValueError("模板的四个文章图位须为 img。")
    cover = [e for e in preamble if e.image]
    if len(cover) > 1:
        raise ValueError("引用格式前有多张图，无法确定哪张是题图。")
    variable_images = [cover[0] if cover else None] + [f["image"] for f in findings]
    for i, (node, entry) in enumerate(zip(image_nodes, variable_images)):
        if placeholder_first_image:
            node.set("src", first_image.get("src"))
            for key in ("data-ratio", "data-w"):
                if first_image.get(key):
                    node.set(key, first_image.get(key))
                else:
                    node.attrib.pop(key, None)
        elif entry:
            node.set("src", save_image(entry, output, "cover" if i == 0 else f"figure{i}"))
            node.attrib.pop("data-ratio", None)
            node.attrib.pop("data-w", None)
        else:
            # Never publish images of the unrelated paper embedded in the reference.
            node.getparent().remove(node)
    if fixed_heading_snapshot(root) != fixed_headings:
        raise ValueError("四节标题或主要发现编号/标题行样式发生了变化。")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html.tostring(root, encoding="unicode", method="html"), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path, help="已定稿且按四节组织的 DOCX")
    parser.add_argument("-o", "--output", type=Path, help="输出 HTML 路径；默认在 DOCX 同目录")
    parser.add_argument("--template", type=Path, default=REFERENCE, help="保留排版位置标记的自用 HTML 模板")
    parser.add_argument("--recommendations", type=Path, default=RECOMMENDATIONS, help="预览用的五条推荐 JSON")
    image_mode = parser.add_mutually_exclusive_group()
    image_mode.add_argument("--placeholder-first-image", dest="placeholder_first_image", action="store_true", help="默认：题图和全部正文图使用基准 HTML 的第一张图片占位")
    image_mode.add_argument("--use-docx-images", dest="placeholder_first_image", action="store_false", help="改用 DOCX 中的对应图片；缺图时移除该图位")
    parser.set_defaults(placeholder_first_image=True)
    args = parser.parse_args()
    output = args.output or args.docx.with_suffix(".html")
    render(args.docx, output, args.placeholder_first_image, args.template, args.recommendations)
    print(output)


if __name__ == "__main__":
    main()
