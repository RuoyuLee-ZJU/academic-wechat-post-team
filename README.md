# 学术微信公众号推文 Skill

用论文或草稿生成结构化 DOCX 审阅稿，并将定稿 DOCX 套用 135 编辑器 HTML 版式。写作规范、模板、脚本和团队推荐清单都随 `main` 的提交更新。

## 安装与使用

同步脚本支持 macOS 和 Linux，需要 Git 和 Python 3.10+。先把本目录内容提交到团队 Git 仓库的 `main`，再让成员克隆。以下以仓库绝对路径为例。

```bash
git clone <团队仓库地址> team-skills
cd team-skills
python3 team_skill.py install --agent codex
```

`--agent` 可选 `codex`、`claude`、`cursor`，可重复。安装会在仓库内建立 `.venv`、安装 `python-docx` 和 `lxml`，然后把**这一个** Skill 链接到相应用户目录。已有同名 Skill 时会提示冲突。已具备依赖时可用 `--use-system-python`，之后用相同的 Python 环境运行 Skill。Codex 使用 `~/.agents/skills`，Claude Code 使用 `~/.claude/skills`，Cursor 使用 `~/.cursor/skills`。安装后在对应工具的新会话中确认发现了 `academic-wechat-post`。若工具同时识别多个路径，用其 Skill 列表选择同一份团队副本。

从自己的稿件工作目录启动终端 Agent，更新成功后才启动命令。

```bash
python3 /路径/team-skills/team_skill.py run -- codex
python3 /路径/team-skills/team_skill.py run -- claude
```

用桌面或编辑器界面时，在打开新会话前调用下面同一入口。也可以让本机已有的启动脚本或钩子调用它，并在更新后重新发现 Skill。它会显示当前提交号。网络或 Git 更新失败时返回非零状态。同步检出请保持干净，贡献改动在另外的检出里提交 PR。

```bash
python3 /路径/team-skills/team_skill.py sync
```

## 团队素材与推荐

- 用环境变量 `WECHAT_POST_ARCHIVE_DIR` 指定本机文献归档根目录，也可在任务中直接提供路径。归档的位置约定见 `SKILL.md`。
- 公开版保留原有版式，使用中性页眉页脚和内嵌占位图。正式发布前换成团队自己的页眉页脚和题图。自用样式从本仓库的 HTML 模板复制并修改，可通过 `layout_docx --template` 传入，保留 `data-wechat-slot` 和 `data-wechat-recommendation` 属性。贴入远端编辑器前，按编辑器要求上传并替换占位和本地图像。
- 往期推荐候选清单在稿件目录生成，维护者确认后通过 PR 更新 `skills/academic-wechat-post/assets/recommendations.json`。公开初版内置五条待替换的示例标题。临时预览使用 `layout_docx --recommendations` 指定候选 JSON。
- `query_published` 是可选的 macOS 公众号已发文章查询。仅有权限的成员在本机配置钥匙串。公众号凭据与日常稿件保存在仓库之外。

```bash
python3 /路径/team-skills/skills/academic-wechat-post/scripts/run.py sync_recommendations \
  已排版.html -o recommendations.candidate.json
python3 /路径/team-skills/skills/academic-wechat-post/scripts/run.py layout_docx \
  定稿.docx -o 预览.html --recommendations recommendations.candidate.json
```

## 验证

```bash
python3 tests/test_layout.py
```

测试从内置 Word 模板生成合成稿件并实际执行排版，核对文本、图注、上下标、图片、标题样式与推荐区。产物默认保存在自动清理的临时目录。用 `--output-dir` 可保留样张。
