# FreeBSD 三仓库自动化变更日志整理工具 - 产品需求文档

## Overview
- **Summary**: 本工具自动拉取 FreeBSD 项目的三个核心 GitHub 仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的提交，按主题分类并筛选有意义变更，生成一份精炼、可扫读的 Markdown 摘要文件，文件名以东八区日期命名（YYYY-MM-DD.md）。
- **Purpose**: 帮助 FreeBSD 工程团队快速掌握过去一天内的核心变更，聚焦于新能力、稳定性修复、安全补丁和待跟进事项，过滤掉拼写、格式、琐碎 bump 等低价值提交。
- **Target Users**: FreeBSD 维护者、src/doc/ports 子系统开发者、发布团队与安全团队成员。

## Goals
- 每日可重复、自动化地从三个仓库拉取最新 git 提交。
- 按"重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项"四大主题进行归纳。
- 每个主题保留 4–8 条以内的高价值条目，突出范围、意图与证据（仓库名 + 摘要）。
- 在"需要关注"小节中标记 1–3 条潜在风险（缺少测试、TODO、高风险区域等）。
- 当天无有效变更时输出一行固定提示文本。
- 输出文件保存在 `output/YYYY-MM-DD.md`（东八区日期）。

## Non-Goals (Out of Scope)
- 不调用 GitHub API / Issues / PR 接口，仅依赖本地 `git` 日志与 diff。
- 不做跨语言的翻译或润色；保留提交原始信息的摘要。
- 不进行长周期（超过 24 小时）的趋势分析或统计图表生成。
- 不实现发布订阅、通知推送或 Web 端展示。
- 不做 AI 生成式总结，仅基于提交信息/文件路径/关键词进行分类与摘要。

## Background & Context
- `/workspace/generate_changelog.py` 已存在一个初版脚本，能 clone/fetch 三个仓库、解析 24 小时提交、基于关键词正则归类并写出 Markdown 报告。
- 初版存在若干可改进点：分类规则覆盖不足、"待跟进事项"逻辑与其他分类存在优先级冲突、`sections_written` 计数与 `max_items_per_section` 限制不完全生效、文件名写入路径需明确。
- 工具依赖系统 `git` 命令，在 Linux 环境运行，时区固定为东八区（UTC+8）。

## Functional Requirements
- **FR-1 仓库同步**: 首次运行自动克隆三个仓库，后续运行自动 fetch 并 reset 到 `origin/main`，fetch 深度至少 200 条提交以覆盖 24 小时窗口。
- **FR-2 时间窗口**: 以当前东八区时间为基准，回溯 24 小时作为 `--since` 参数拉取提交。
- **FR-3 琐碎过滤**: 对纯拼写/格式/空白/minor fix/ports bump revision/mark deprecated 等低价值提交进行显式过滤。
- **FR-4 主题分类**: 基于提交 subject + body 的关键词，将每条提交归入 `security / stability / feature / dependency / todo / other` 之一，优先级顺序为 security > stability > feature > dependency > todo > other（命中即止）。
- **FR-5 相关性判定**: 分类为 security/stability/feature 即视为有意义；其余需满足"涉及源代码文件"或"变更文件数超过 5"才视为有意义。
- **FR-6 主题聚合**: 同一仓库内关键词重合度 ≥ 2 个 4 字母以上词的提交视为一组，组内最多列举 3 条，超出以"…及其他 N 项相关变更"提示。
- **FR-7 结构化输出**: 输出必须包含（1）标题与日期范围、（2）"重要合并"、（3）"稳定性与可靠性"、（4）"安全与依赖"、（5）"需要关注"（当 todo 类存在时）。每节 4–8 条以内；超出需按相关性取舍。
- **FR-8 空输出**: 如 24 小时内无任何有意义提交，输出文件仅含"过去 24 小时内无重大变更记录。"一行内容。
- **FR-9 文件落盘**: 将最终内容写入 `output/YYYY-MM-DD.md`，日期采用东八区当日日期，UTF-8 编码。

## Non-Functional Requirements
- **NFR-1 性能**: 单次运行（含三次 fetch）在 10 分钟内完成，脚本内存占用不超过 256 MB。
- **NFR-2 健壮性**: 单次仓库网络失败不得中断整体流程；应打印警告并继续使用既有本地数据。
- **NFR-3 可扫读性**: 输出行数不超过 200 行，使用 Markdown 二级标题分节、无序列表展示条目。
- **NFR-4 可重复性**: 同日多次运行生成相同 `YYYY-MM-DD.md` 时内容一致（基于同一时间窗口的相同提交集）。
- **NFR-5 代码风格**: Python 3 标准库即可运行，不引入外部依赖；保留现有工具的结构与命名约定。

## Constraints
- **Technical**: Python 3.8+；仅使用标准库（`subprocess`, `datetime`, `re`, `pathlib`, `collections`）；调用系统 `git`。
- **Dependencies**: 外网可达 `github.com` 以进行 fetch；如不可达需降级使用本地已有仓库。
- **Output**: 输出目录固定为 `/workspace/output/`，文件名固定为 `YYYY-MM-DD.md`。

## Assumptions
- 运行环境为 Linux，已安装 Python 3 与 `git`。
- 三个仓库默认分支为 `main`（若实际为 `master` 需容错）。
- 过去 24 小时的提交数量在单次 `--depth 200` 覆盖范围内；不足时自动使用全量。
- 提交信息为英文或可被正则关键词正确匹配。

## Acceptance Criteria

### AC-1: 仓库同步
- **Given**: 三个仓库之一尚未存在于 `repos/`
- **When**: 运行脚本
- **Then**: 该仓库被 `git clone --depth 200` 克隆到 `repos/<name>`，且返回码为 0；若仓库已存在则执行 `git fetch --depth 200` + `git reset --hard origin/main`
- **Verification**: `programmatic`
- **Notes**: 网络失败时打印警告，仍继续处理其他仓库。

### AC-2: 时间窗口与提交解析
- **Given**: 当前东八区时间为 `T`
- **When**: 脚本调用 `git log --since`
- **Then**: 仅拉取 `T-24h` 之后的提交，每条至少能解析出 `hash / author / date / subject`
- **Verification**: `programmatic`

### AC-3: 琐碎提交被过滤
- **Given**: 提交 subject 为"Fix typo in comment"或"Bump port revision"
- **When**: 脚本执行 `is_trivial` 判断
- **Then**: 该提交被标记为 trivial，不会出现在最终报告中
- **Verification**: `programmatic`

### AC-4: 安全/稳定性/功能变更被识别
- **Given**: 一条提交 body 含"CVE-2024-0001"或"kernel panic"或"add new driver"
- **When**: 脚本执行 `classify_commit`
- **Then**: 分别被归入 `security / stability / feature`
- **Verification**: `programmatic`

### AC-5: 待跟进事项被识别并置于"需要关注"小节
- **Given**: 提交 body 含"TODO"或"FIXME"，且未被更高级分类命中
- **When**: 脚本分类与渲染
- **Then**: 该提交出现在"## 需要关注"小节，数量 ≤ 3
- **Verification**: `programmatic`

### AC-6: 主题聚合
- **Given**: 同一仓库内有多条在相同子系统的相关提交
- **When**: 脚本执行 `group_related`
- **Then**: 它们被聚合为一组展示，超过 3 条时以"…及其他 N 项相关变更"提示
- **Verification**: `programmatic`

### AC-7: 结构化且可扫读的 Markdown 输出
- **Given**: 存在有效提交
- **When**: 生成最终 Markdown
- **Then**: 输出文件包含"标题 + 覆盖时间范围"以及至少 1 个二级主题小节（重要合并/稳定性与可靠性/安全与依赖/需要关注）；每节条目 4–8 条
- **Verification**: `human-judgment`
- **Notes**: 审稿人需核验整体结构与易读性。

### AC-8: 空输出提示
- **Given**: 24 小时内无有效提交
- **When**: 生成输出
- **Then**: `output/YYYY-MM-DD.md` 内容仅为"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-9: 文件落盘与命名
- **Given**: 脚本执行成功
- **When**: 结束写入
- **Then**: `output/YYYY-MM-DD.md` 存在，日期以东八区为准，UTF-8 编码
- **Verification**: `programmatic`

### AC-10: 性能与健壮性
- **Given**: 正常网络下运行
- **When**: 完整跑完一次
- **Then**: 完成时间 ≤ 10 分钟，进程无异常退出；单个仓库 fetch 失败不阻断其他仓库
- **Verification**: `programmatic`

## Open Questions
- [ ] freebsd-doc 与 freebsd-ports 的"有意义"规则是否需要独立调整（例如 ports 中大量版本 bump 是否一律视为 dependency 而非 trivial）？
- [ ] 默认分支是否全部为 `main`，还是需要对老仓库回退 `master`？
- [ ] 是否需要同时生成一份 JSON 机读输出，或仅保留 Markdown？（本期仅实现 Markdown）
