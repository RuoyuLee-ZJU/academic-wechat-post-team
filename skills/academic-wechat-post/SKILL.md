---
name: academic-wechat-post
description: Write and revise Chinese academic WeChat posts from papers or drafts, and apply the bundled 135editor layout to a finished DOCX in one step. Drafting and DOCX-to-HTML layout are separate stages; use when either stage is requested. Also use for explicit requests to download or move a paper PDF into the 文献荐读 archive.
---

# Academic WeChat Post

## 每次运行前必须同步

每次开始撰写、修改、排版、审校或归档任务，先用已安装 Skill 的绝对路径运行 `python3 /技能目录/scripts/run.py sync`。同一对话中的新任务也重新执行。入口会从团队 Git 远端获取 `main`，快进本地版本并显示提交号。成功后，重新读取当前磁盘上的 `SKILL.md` 及任务需要的规范与模板，再处理稿件。同步失败或客户端无法运行同步命令时，说明原因并暂停任务。

配套脚本统一从 `scripts/run.py` 调用。入口会在每次执行辅助命令前同步，从终端启动客户端时的同步也由 `team_skill.py run` 完成。

## Source of truth

Read [references/style-guide.md](references/style-guide.md) for content and factual rules. For visual formatting, [assets/135editor-reference.html](assets/135editor-reference.html) is the layout reference. It supersedes older HTML examples, any same-named template in the working directory, and approximate CSS snippets in older guidance. Preserve its fixed opening, closing, inline styles, spacing, section modules, recommendation block styling, and footer. Replace article-specific content/images; load recommendation titles from the reviewed [assets/recommendations.json](assets/recommendations.json) snapshot.

Do not invent facts, data, metadata, figure meanings, or policy claims. Mark undisclosed source details as `原文未披露`.

## 论文归档、原图下载与推文图序

用户明确要求下载或移动「文献荐读」中的某篇论文 PDF 时，执行以下流程。

1. **归档到本月。** 将下载完成或用户指定移动的 PDF 放入 `文献荐读/YYYY年MM月/期刊名_中文主题/`。归档根目录优先用用户本次提供的路径，其次用本机 `WECHAT_POST_ARCHIVE_DIR`。两者均未设置时，在明确的项目根目录下使用 `文献荐读/`；没有明确项目时先确认归档位置。配置值本身即归档根目录，无需再拼一层 `文献荐读/`。月份以执行时的北京时间为准，用户指定月份时按指定月份归档。
2. **为每篇论文建立并命名子文件夹。** 文件夹统一使用 `期刊名_中文主题`，例如 `NatureCommunications_极寒天气与供暖碳排放`。同一月份已有该论文的文件夹时，复用该文件夹。已有文件夹使用临时名称时，核对论文题名或 DOI 后，将其重命名为正式名称。
3. **同步下载论文原图。** 归档 PDF 后，从出版社的论文网页下载正文原图，保存到同一文章子文件夹。图片文件名保留原文图号和简短图名。网页无法取得某张原图时，从原始 PDF 提取该图，保留面板编号、图例和单位，并在交付时注明来源。
4. **生成推文时标注图序。** 确定实际配图后，按图片在推文正文中的首次出现顺序标为「图1」「图2」「图3」等。正文引用与图注统一使用推文图号。交付时给出「推文图号 → 原文图号及面板 → 本地图片文件」的对应关系，例如「推文图1 → 原文 Fig. 3a–c → 本地图片文件」。原图文件名保留论文原编号。HTML 使用占位图时，将对应文件标为「拟替换图片」。直接排版用户提供的定稿 DOCX 时，沿用定稿图号。发现编号不一致时，在交付说明中指出，按用户授权调整正文或图注。

## Two-stage workflow

1. **Writing and revision:** From a paper, PDF, abstract, DOI, pasted text, or draft, produce the requested Chinese article content. The first deliverable is a structured DOCX reading/editing copy for review; do not generate or deliver an HTML file at this stage. If the user explicitly asks for text-only drafting or another format, follow that request. Keep the four-section structure and checks in the style guide. All three conclusion bullets, including the last, must give source-supported policy, planning, or governance recommendations; do not place research limitations or result boundaries in that section.
2. **One-step layout after DOCX arrives:** Treat the supplied DOCX as the content source. Inspect its title, citation, four sections, bullets, findings, captions, and images. Use the synchronized `layout_docx` command below to apply the bundled 135editor reference. Deliver the resulting HTML only after checking content and styling. Do not create an additional DOCX unless requested.

The user may supply a DOCX without a preceding drafting stage; proceed directly to layout. A clear request to export HTML earlier also overrides the staged default.

**Drafting length gate:** Apply the mandatory default ranges and exact counting convention in style-guide §3. After creating the review DOCX, run `python3 scripts/run.py check_length /absolute/path/to/draft.docx`; correct every failure and rerun before delivery. The abstract must end with one 35–40-character policy sentence beginning “研究指出”, with a comma separating clauses; each finding must follow a summary–evidence–summary paragraph structure, with an opening distinct from its heading. Verify the sentence and paragraph logic against the source. Explicit user length instructions override the defaults. If the source cannot support the minimum without repetition or invention, disclose the measured counts and reason instead of claiming success. This gate does not apply to layout from a supplied final DOCX.

## Layout content fidelity — mandatory

During DOCX-to-HTML layout, the supplied DOCX is the sole source of article wording. Preserve its text exactly: article title, finding-title wording, author/citation text, body sentences, numbers and units, terminology, spelling, punctuation (including duplicates), spaces, bullet labels, captions, and order. Section-heading aliases, finding-number prefixes, and method and conclusion list markers are structural input. Follow the fixed-heading and bullet rules below for their visible output. Do not apply factual corrections, polishing, compression, terminology normalization, or the writing-stage spacing rules while typesetting, even when the paper or an earlier conversation supports a correction. Report suspected errors separately; change the article text only when the user explicitly authorizes those edits.

### Method and conclusion bullets — mandatory

In drafts and finished layouts, start every item in `研究方法` and `结论与启示` with a single `●`. Replace any source list marker (such as `1.`, `1、`, `（一）`, `①`, or `•`) and its following separator space with `●`; add `●` when the source has no marker. Keep the text, punctuation, and spaces within the item intact in layout. Verify that every item in these two sections starts with exactly one `●`.

### Fixed section headings and finding-title modules — mandatory

Keep the four section-heading modules exactly as they appear in `assets/135editor-reference.html`: Chinese labels, English subtitles, `01`–`04`, DOM structure, inline styles, fonts, sizes, colors, line spacing, borders, padding and margins. Do not restyle or rewrite these modules to match DOCX heading punctuation or wording; heading aliases are only for parsing.

For each finding-title row, preserve the reference number badge and the complete title-row structure and inline styles. Replace only the title wording after the badge. Parse away source numbering such as `1.`, `1、` or `1 ` before inserting the wording; never copy that punctuation into the badge or prepend a second number to the title. The current reference badges display `1`, `2`, `3` without an added full stop. This is an explicit exception to literal preservation of source heading labels and number prefixes, not permission to alter finding-title wording or body text. Validate each fixed section-heading module against the reference and each finding-title row against the reference with only its title wording masked.

Adapt the template to the document's actual finding count without dropping or rewriting article text. Explicitly requested chemical subscripts/superscripts are formatting only: preserve the decoded character sequence (for example, `CO2` becomes `CO<sub>2</sub>`).

Before delivery, compare every DOCX text block with its corresponding HTML visible text, including numbers, punctuation and source spaces; all article text must match. Exclude only HTML markup and fixed template-only header/footer content from this comparison. If a parser or helper normalizes source wording or punctuation, adapt its output to restore the exact DOCX text before delivery.

## Refresh the complete citation on every layout

The citation is variable article content, not fixed template text. On every DOCX-to-HTML run, read the complete citation from that DOCX and replace the entire citation region, including sibling spans or links that contain the reference article's authors, title, journal, year, or DOI. Replacing only the “引用格式：” label or appending the new citation is insufficient. Preserve the source citation's wording and punctuation exactly, together with the template's visual styles; never carry a previous article's citation forward or fill missing metadata by inference.

Before delivery, confirm that the citation region's complete visible text equals the DOCX citation and that the obsolete template citation is absent. Content-fidelity validation must check both missing source text and extra template article text; a containment-only check does not establish an exact match.

## One-step layout command

Use the helper path relative to this skill directory, or resolve it to an absolute path when working in the article project. Keep article inputs and outputs in the article project.

```bash
python3 scripts/run.py layout_docx /absolute/path/to/final.docx -o /absolute/path/to/output.html
```

By default, the article cover and every finding-image slot use the first `<img>` source in the bundled reference HTML as a placeholder, regardless of embedded DOCX images. Fixed header/footer images stay as they are. Use `--use-docx-images` only when the user explicitly asks to use the real images from the DOCX. `--placeholder-first-image` remains an optional explicit alias for the default.

The script accepts a structured DOCX with `文章摘要`, `研究方法`, `主要发现`, `结论与启示`, one abstract paragraph, three method bullets, three numbered findings with one paragraph and caption each, and three conclusion bullets. It recognizes the bundled DOCX template's `WeChat Bullet`, `WeChat Number`, and `Caption` paragraph styles, and plain numbered titles / `●标题：说明` bullets. In `--use-docx-images` mode it copies matched images into a sibling asset folder; replace local paths with hosted image URLs before pasting into a remote editor when needed. Never carry the reference article's paper-specific images into another article.

If parsing reports ambiguity, inspect the DOCX and adapt the mapping or source structure; do not silently drop text, choose unrelated images, or publish a partial result. The bundled renderer accepts three finding slots. When the source has a different count, explicitly adapt a working copy of the layout and check the result visually.

## Post-layout review and recommendation sync

When the user supplies a finished layout and asks whether it has low-level errors (e.g. “是否有低级错误”, “排版完了检查一下”), review the supplied HTML/text for typos, terminology, dates, numbers/units, sample versus national estimates, percentage versus percentage-point wording, figure/table labels, text-image correspondence when images can be inspected, duplicate content, and broken markup. Check scientific statements against the supplied paper. Report concrete errors with replacement wording; distinguish factual errors from optional style improvements.

在同一轮审阅中，如果用户提供了完整的五条**往期推荐**，按原标题、标点和顺序提取候选清单。运行 `python3 scripts/run.py sync_recommendations /absolute/path/to/reviewed.html` 查看 JSON。需要保存时加 `-o /absolute/path/to/recommendations.candidate.json`，候选文件放在稿件工作目录。缺少完整清单时沿用仓库中的版本并说明。标题清单不作为发表日期的依据。

审阅只生成候选清单。预览单篇时，给排版命令传入 `--recommendations` 和候选 JSON 路径。团队维护者可在独立的开发检出中把核准清单更新到 `assets/recommendations.json`，经 PR 合并后由团队成员同步。排版模板的五行样式和页脚独立保存。保留用户提供的标题与顺序，推荐内容的更新由用户确认。

## Validation

Compare the finished HTML against the reference for the fixed header/footer, four section modules, exact inline styles, `#003f88` accent, paragraph typography, bullets, numbered finding boxes, figure captions, and the conclusion module. Check that all DOCX article text is present in the intended order, the four variable image slots use the first reference image by default, every finding retains its DOCX caption and the recommendation titles match the selected JSON. When previewing a review candidate, compare all five titles with the user's list and check the recommendation styles and footer against the template. In `--use-docx-images` mode, report missing source images and verify image-caption pairing. Preserve DOCX subscript/superscript in body text where present.

Use [references/wechat_post_docx_template.docx](references/wechat_post_docx_template.docx) when creating a structured DOCX on request.
