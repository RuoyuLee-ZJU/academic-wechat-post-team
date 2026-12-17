# 学术微信公众号推文 Skill

用论文或草稿生成结构化 DOCX 审阅稿，并将定稿 DOCX 套用 135 编辑器 HTML 版式。写作规范、模板、脚本和团队推荐清单都随 `main` 的提交更新。

## 安装与使用

同步脚本支持 macOS 和 Linux，需要 Git 和 Python 3.10+。首次使用时克隆并安装团队 Skill。

```bash
git clone https://github.com/RuoyuLee-ZJU/academic-wechat-post-team.git team-skills
cd team-skills
python3 team_skill.py install --agent codex
```

`--agent` 可选 `codex`、`claude`、`cursor`，可重复。安装会在仓库内建立 `.venv`、安装 `python-docx` 和 `lxml`，然后把**这一个** Skill 链接到相应用户目录。已有同名 Skill 时会提示冲突。已具备依赖时可用 `--use-system-python`，之后用相同的 Python 环境运行 Skill。Codex 使用 `~/.agents/skills`，Claude Code 使用 `~/.claude/skills`，Cursor 使用 `~/.cursor/skills`。安装后在对应工具的新会话中确认发现了 `academic-wechat-post`。若工具同时识别多个路径，用其 Skill 列表选择同一份团队副本。

## 每次任务前同步

从稿件目录启动终端 Agent 时，下面的命令会先同步，再启动客户端。

```bash
python3 /路径/team-skills/team_skill.py run -- codex
python3 /路径/team-skills/team_skill.py run -- claude
```

每次调用 Skill 开始推文任务时，客户端会按 `SKILL.md` 的第一步调用同步入口。桌面或编辑器客户端也可手动执行同一命令。即使本地已经是最新版，入口仍会先向远端核对 `main` 并显示提交号。离线、远端不可用或本地存在未处理改动时，任务暂停。

```bash
python3 /路径/team-skills/skills/academic-wechat-post/scripts/run.py sync
```

已安装旧版且 `run.py sync` 尚不可用时，执行 `python3 /路径/team-skills/team_skill.py sync`。日常排版、字数检查、推荐提取和已发查询使用 `scripts/run.py`，它在每次辅助命令前自动同步。同步检出请保持干净，贡献改动在另外的检出里提交 PR。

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
python3 tests/test_sync_gate.py
```

测试从内置 Word 模板生成合成稿件并实际执行排版，核对文本、图注、上下标、图片、标题样式与推荐区。产物默认保存在自动清理的临时目录。用 `--output-dir` 可保留样张。同步测试使用临时 Git 远端，覆盖当前版本核对、快进后排版，以及远端不可达时停止。
