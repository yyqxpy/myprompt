# myprompt

个人常驻协作准则与 agent skills 合集，可直接取用。

## 目录

| 路径 | 内容 |
| --- | --- |
| `prompts/AGENTS.md` | 常驻协作准则（全局指令文件） |
| `skills/` | 可自动触发的技能，每个子目录一个技能 |

## 技能

| 技能 | 触发场景 | 内容 |
| --- | --- | --- |
| `architecture-doc` | 为多文件项目建立可自动校验的架构文档 | SKILL.md + 校验脚本模板 + 两个 references |
| `deep-search` | 知识不足、需时效性或调研，产出带原始出处、区分观察/推断/未核实的回答 | SKILL.md + 3 个检索脚本 |
| `tech-tutor` | 讲解技术概念并判断其框架 | SKILL.md |
| `vibe-architect` | 提出制作/开发/创建工具的需求时选工具与技术栈 | SKILL.md |

### 安装

把技能目录复制到 agent 的技能目录（ZCode 为 `~/.zcode/skills/` 或 `~/.agents/skills/`）。技能靠 `SKILL.md` 的 `description` 决定自动触发，目录名需与 `name` 一致。

### deep-search 依赖

脚本只用 Python 标准库，直接运行：

| 能力 | 通道 | 凭证 |
| --- | --- | --- |
| 包/版本/发布日期 | npm、PyPI、crates.io、goproxy、GitHub 公共 API | 无 |
| 网页搜索与正文抓取 | `scripts/tavily_search.py`、`scripts/tavily_extract.py`（Tavily keyless REST） | 无 |
| 语义检索 / 站点爬取 | Tavily MCP、Exa MCP（可选兜底通道，非运行依赖） | 见各自服务 |

## prompts/AGENTS.md

`prompts/AGENTS.md` 是全局常驻指令，会与项目自身的规则共同生效。使用时按需取用条目，不建议整份覆盖到已有项目规则的工程里；放置位置为 `~/.zcode/AGENTS.md`（用户级）或项目根 `AGENTS.md`（项目级）。

## License

MIT
