# FreeBSD 三仓库自动化变更日志 - Product Requirement Document

## Overview
- **Summary**: 构建一个自动化工具，每日从 freebsd-src、freebsd-doc、freebsd-ports 三个 GitHub 仓库拉取过去 24 小时（东八区）的 git 提交，分类并提炼出高价值变更摘要，按主题组织后写入 `YYYY-MM-DD.md` 文件，便于工程团队快速浏览。
- **Purpose**: 将海量 FreeBSD 社区提交过滤为工程可读的「每日速报」，聚焦影响系统行为、稳定性、安全性的重要变更，排除拼写、格式、常规 port bump 等琐碎项。
- **Target Users**: FreeBSD 内核与 ports 工程团队、下游发行版维护者、基础设施安全工程师。

## Goals
- 用最少人工干预生成过去 24 小时的三仓库变更摘要。
- 按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四大主题输出 4–8 条关键条目。
- 每条摘要都可追溯到具体提交（仓库 + 简述 + 作者），不做主观推断。
- 当某时段无有意义变更时，输出固定的「无重大变更记录」文案。
- 输出文件名与时区：`YYYY-MM-DD.md`（例如 `2026-05-16.md`），时间以东八区（UTC+8）为准。

## Non-Goals (Out of Scope)
- 不做跨语言或跨自然语言的翻译与润色（摘要保持中文即可，引用原 commit title 英文不翻译）。
- 不提供 Web UI、图表、数据库存储、订阅推送、邮件发送等额外交付形态。
- 不做任何 LLM / 大模型调用；仅基于 git 提交标题、正文、文件路径、关键词模式进行规则化判定。
- 不处理 GitHub Issue / Discussion / Release Note 等非 commit 来源。
- 不承诺穷尽全部变更；明确以「相关性而非完整性」为原则。

## Background & Context
- 现有脚本 `generate_changelog.py` 已实现浅克隆 + 关键词分类 + 分组汇总的主干能力（位于 `/workspace/generate_changelog.py`）。本次 spec 聚焦将其打磨成符合用户对「覆盖日期、主题结构、待跟进事项、文件名格式」明确要求的可交付版本。
- 三个仓库体量差异巨大：freebsd-src 每日提交数百条，freebsd-ports 数千，freebsd-doc 几十。必须有有效的 trivial 过滤与相关性阈值。
- 仓库主干分支命名：`freebsd-src` 与 `freebsd-doc` 使用 `main`；`freebsd-ports` 同样为 `main`。工具需对分支不存在时能优雅降级。

## Functional Requirements
- **FR-1 仓库同步**：首次运行自动克隆三个仓库至 `repos/`，后续运行使用 `git fetch --depth 200 + git reset --hard origin/main` 增量更新。
- **FR-2 时间窗口**：以当前系统时间（东八区）为终点，回溯 24 小时作为查询窗口；`git log --since` 的参数需带正确时区偏移。
- **FR-3 提交元数据**：每条提交必须抽取 hash、作者、ISO 严格时间、提交标题、完整 body、涉及文件列表。
- **FR-4 过滤琐碎提交**：标题匹配 "fix typo/spelling/whitespace/indent/minor fix" 或 ports 中 "bump port revision/regen pkg-plist/mark broken/chase rename" 等常规操作的提交被跳过。
- **FR-5 分类**：按 security / stability / feature / dependency / todo / other 六类进行优先级分类，优先级顺序为 security > stability > feature > dependency > todo > other。
- **FR-6 相关性判定**：已被分类为 security / stability / feature 的提交直接进入摘要；其他提交若涉及 `.c/.h/.cpp/.rs/.go/.py/.sh/.pl` 等源码文件、`Makefile/CMakeLists.txt/meson.build/Cargo.toml/configure` 等构建文件，或一次变更超过 5 个文件，则视为有意义。
- **FR-7 分组**：在同一仓库内，基于提交标题中 ≥ 4 个字符的共同关键词（≥ 2 个）将相关提交合并为一个条目，超过 3 条时折叠为「…及其他 N 项相关变更」。
- **FR-8 输出结构**：按「重要合并 → 稳定性与可靠性 → 安全与依赖 →（可选）其他值得关注的变更 → 需要关注」顺序输出，总数 4–8 条。
- **FR-9 需要关注**：识别提交文本或 body 中出现 `TODO/FIXME/XXX/HACK/WORKAROUND/incomplete/unfinished/temporary/placeholder` 的条目，上限 3 条。
- **FR-10 无变更场景**：过滤后无有效提交时仅输出「过去 24 小时内无重大变更记录。」。
- **FR-11 文件名**：写入 `output/YYYY-MM-DD.md`，编码 UTF-8。

## Non-Functional Requirements
- **NFR-1 可重现性**：同一时间窗口在相同 HEAD 下重复运行应产出一致的摘要内容（作者 / 顺序可能有微小浮动，但条目集合一致）。
- **NFR-2 性能**：一次完整运行（包含增量 fetch 与 commit body/files 解析）在常规网络与磁盘条件下应在 3 分钟内完成。
- **NFR-3 健壮性**：`git` 命令失败（网络问题、分支不存在、空输出）不应抛出未捕获异常；需回落到有意义的提示并退出码非零。
- **NFR-4 可扫读性**：输出必须是规范 Markdown，每段 ≤ 160 字符行宽，避免出现长行难扫读。
- **NFR-5 时区正确**：所有打印和文件中展示的「覆盖时间范围」必须以东八区格式呈现。

## Constraints
- **Technical**: Python 3.8+ 标准库 + 系统 git（无第三方依赖）；Linux 环境。
- **Dependencies**: GitHub 可达、git 已安装；不引入 `requests/pygit2/click` 等外部包。
- **业务**: 输出文件需被下游自动化读取，Markdown 层级需固定（`#` 大标题、`##` 主题、`-` 条目）。

## Assumptions
- 每日运行一次，系统时间正确且为东八区（由 `datetime.timezone(timedelta(hours=8))` 补正时区信息）。
- 三个仓库默认分支为 `main`；如远端变更分支名称，脚本需能检测并回退。
- 浅克隆 `depth=200` 足以覆盖过去 24 小时的提交量（对三个仓库均成立）。
- 仓库本地目录可由脚本读写，`repos/` 与 `output/` 不纳入版本控制。

## Acceptance Criteria

### AC-1: 仓库同步
- **Given**: 三个 FreeBSD 仓库 URL 可访问
- **When**: 运行脚本执行 `init_repos`
- **Then**: `repos/freebsd-src/`、`repos/freebsd-doc/`、`repos/freebsd-ports/` 目录存在，且 HEAD 指向 `origin/main`
- **Verification**: `programmatic`

### AC-2: 时间窗口与时区
- **Given**: 当前系统时间为 T（东八区）
- **When**: 调用 `get_commits_since(repo_dir, T - 24h)`
- **Then**: 返回的提交时间均 ≥ T - 24h，且输出文件顶部的「覆盖时间范围」以 `YYYY-MM-DD HH:MM` 东八区格式呈现
- **Verification**: `programmatic`

### AC-3: 分类正确性
- **Given**: 提交标题含 `CVE-2025-1234` 关键词
- **When**: 调用 `classify_commit`
- **Then**: 返回 `security` 类别
- **Verification**: `programmatic`

### AC-4: Trivial 过滤
- **Given**: 提交标题为 "fix spelling in README"
- **When**: 调用 `is_trivial`
- **Then**: 返回 `True`，且不出现在最终摘要中
- **Verification**: `programmatic`

### AC-5: 相关性判定
- **Given**: 一条未命中任何关键词的提交，但修改了 `sys/kern/kern_proc.c`
- **When**: 调用 `is_significant`
- **Then**: 返回 `True`
- **Verification**: `programmatic`

### AC-6: 输出结构
- **Given**: 过去 24 小时内三个仓库有若干有效提交
- **When**: 脚本运行完成写入 `output/YYYY-MM-DD.md`
- **Then**: 文件包含「重要合并 / 稳定性与可靠性 / 安全与依赖 / 需要关注」等一级小节，条目总数 4–8 条
- **Verification**: `programmatic`

### AC-7: 需要关注识别
- **Given**: 某提交 body 中包含 "TODO: add tests"
- **When**: 脚本分析
- **Then**: 出现在「需要关注」小节，且不超过 3 条
- **Verification**: `programmatic`

### AC-8: 空窗期文案
- **Given**: 无任何有意义提交
- **When**: 脚本运行完成
- **Then**: 文件内容仅为「过去 24 小时内无重大变更记录。\n」
- **Verification**: `programmatic`

### AC-9: Markdown 可扫读性
- **Given**: 生成的 `.md` 文件
- **When**: 人类审阅
- **Then**: 结构清晰、要点符号统一、单条变更陈述 ≤ 160 字符
- **Verification**: `human-judgment`

### AC-10: 异常健壮性
- **Given**: 临时断网或某个仓库分支名变化
- **When**: 运行脚本
- **Then**: 输出有意义的错误信息到 stderr，以非零退出码结束，不产生空的或半完成的 Markdown 文件
- **Verification**: `programmatic`

## Open Questions
- [ ] 未来是否需要将输出同时发送到邮件/Slack？（当前 out of scope）
- [ ] 是否需要对 MFC（stable 分支回退）做显式标注？（当前依赖关键词匹配）
- [ ] 摘要是否需要包含 PR/Commit 的直接 URL 链接？（当前仅标注仓库名 + 简述）
