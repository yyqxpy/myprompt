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

## description 写作取向

本仓库技能的 `description` 一律写短句（个人偏好）。机制上的依据与边界：

| 项 | 事实 |
| --- | --- |
| 触发依据 | `description` 是唯一的自动触发依据，`name` 只作标识 |
| 露出长度 | 技能列表里只显示一行，过长会被截断，靠前的位置才可见 |
| 短描述成立的前提 | 触发场景本身有固定说法（如"需要调研""要建 APK""创建工具"） |
| 短描述的边界 | 同一需求有多种叫法时（概念解释 / 是什么 / 区别 / 原理），单句覆盖不全，会漏触发 |

要加长时把这些叫法并入 `description`，用分号分隔——frontmatter 只接受一个字符串，没有"多描述"字段。

### 可选加长版

装上后若出现"该触发没触发"，用对应一行替换 `SKILL.md` 的 `description`：

| 技能 | 加长版 description |
| --- | --- |
| `architecture-doc` | 为项目建立可自动校验的架构文档：多文件项目、需按功能定位修改点、要写 ARCHITECTURE.md 或代码地图时使用；<10 个代码文件只写 README，不用本技能 |
| `deep-search` | 调研、查证、需要最新信息或原始出处时使用：查资料、核实事实、查版本与发布日期、找一手来源；产出带出处、区分观察/推断/未核实的回答 |
| `tech-tutor` | 讲解技术概念时使用：是什么、有哪些类型、X 与 Y 的区别、原理为什么、怎么学、哪个更好或选型权衡；并纠正前提里的层级混淆与未核实断言 |
| `vibe-architect` | 提出制作/开发/创建一个工具或应用时使用：选技术栈、选工具、定实现路线、比较方案；给方案组与单一推荐后停住 |

## prompts/AGENTS.md

`prompts/AGENTS.md` 是全局常驻指令，会与项目自身的规则共同生效。使用时按需取用条目，不建议整份覆盖到已有项目规则的工程里；放置位置为 `~/.zcode/AGENTS.md`（用户级）或项目根 `AGENTS.md`（项目级）。

## License

MIT
