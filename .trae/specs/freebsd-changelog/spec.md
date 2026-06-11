# FreeBSD 三仓库自动化变更日志 - Product Requirement Document

## Overview
- **Summary**: 构建并持续运行一个自动化脚本，从 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库拉取最近 24 小时的提交，基于关键词/路径/文件模式过滤出有意义的变更，按主题归纳后生成一份精炼、可扫读的 Markdown 摘要，并以 `YYYY-MM-DD.md`（东八区日期）命名输出到指定目录。
- **Purpose**: 让工程团队在每日站会或异步阅读时，能在 1–3 分钟内掌握过去 24 小时内值得关注的 FreeBSD 上游变化（新能力、关键修复、安全补丁、风险项），避免被大量细粒度的日常提交流没。
- **Target Users**: 内部工程团队、基于 FreeBSD 的产品线维护者、对 FreeBSD 上游变化敏感的研发/运维人员。

## Goals
- 每天可无参数运行一次，自动克隆/更新三个 FreeBSD 仓库，产出当日变更摘要。
- 通过启发式规则筛掉拼写、空白、pkg-plist、bump port revision 等低信息密度提交。
- 按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四大主题组织 4–8 条关键变更。
- 在「需要关注」小节标出 1–3 个有风险或需要后续行动的条目（缺测试、包含 TODO、涉及脆弱区域等）。
- 如过去 24 小时无有意义变更，输出固定提示文本。

## Non-Goals (Out of Scope)
- 不做跨分支/跨发布线的长周期趋势分析与图表。
- 不调用 GitHub API 或 PR/Issue 数据；仅依赖本地 git 历史与 diff 元数据。
- 不提供 Web UI、邮件投递或订阅机制（仅输出文件）。
- 不做中文翻译或摘要润色；以 commit message 原文为依据直接摘要。
- 不对变更做主观评估或预测（只陈述证据可见的事实）。

## Background & Context
- 工作区 `/workspace` 已存在一个原型脚本 `generate_changelog.py`，它已经实现了三仓库克隆、24 小时窗口过滤、关键词分类与主题聚合的核心流程。本次工作以该脚本为基础进行固化与强化。
- 三个仓库均采用 `main` 分支为主线；使用 `git fetch --depth=200` + `git reset --hard origin/main` 的轻量更新策略，以兼顾速度与覆盖最近 24 小时提交的需求。
- 时区固定为东八区（UTC+8），所有输出与时间窗口计算均以该时区为基准。

## Functional Requirements
- **FR-1 仓库管理**: 脚本首次运行时自动克隆三个仓库，后续运行时只做增量 fetch 与重置到 `origin/main`。
- **FR-2 时间窗口**: 以脚本执行时刻（东八区）向前回推 24 小时作为窗口起点，使用 `git log --since` 获取该区间内的所有提交。
- **FR-3 提交元数据**: 对每条提交抓取 hash、作者、时间、首行 message、完整 body、变更文件列表。
- **FR-4 琐碎过滤**: 基于正则关键词与常见 FreeBSD/ports 模式（如 bump port revision、regen pkg-plist、mark broken/deprecated、拼写空白修复等）过滤低价值提交。
- **FR-5 分类**: 对保留下来的提交按 security / stability / feature / dependency / todo / other 六类进行分类；分类优先级按上述顺序（security 最高）。
- **FR-6 相关性评估**: 以「命中安全/稳定性/新能力」、「修改源码/构建文件」、「改动文件数 > 5」等条件作为重要性阈值，保留高价值条目。
- **FR-7 主题聚合**: 将相关 commits（同仓库且首行共享若干关键词）聚合为同一条目展示，避免逐条罗列。
- **FR-8 输出文件**: 产出 Markdown 文件，文件名格式 `YYYY-MM-DD.md`（东八区日期），写入固定输出目录；文件内容包含时间范围、四个主题小节、一个「需要关注」小节，或在空窗时输出固定句子。
- **FR-9 空输出处理**: 当无任何高价值提交时，文件内容仅为「过去 24 小时内无重大变更记录。」。

## Non-Functional Requirements
- **NFR-1 可重复性**: 同一运行在相同输入条件下应产生稳定输出（不依赖外部随机源，不写入随机 ID）。
- **NFR-2 健壮性**: 某一个仓库克隆失败不应中断其他仓库处理；错误应记录到 stderr 并尽量继续。
- **NFR-3 可扫读性**: 单份报告整体关键变更控制在 4–8 条，需关注事项 1–3 条；每条使用短条目 + 仓库标签 + 作者 + 范围提示的格式。
- **NFR-4 时区一致性**: 所有时间计算与文件名均以东八区为准，不可在跨日交界时出现日期漂移。
- **NFR-5 代码可读性**: 脚本以单一 Python 文件实现，使用标准库，无第三方依赖；关键规则（正则、优先级）集中且易修改。

## Constraints
- **Technical**: 仅使用 Python 3 标准库 + 系统 `git` 命令；禁止引入 `requests`/`pygit2` 等第三方包。
- **Business**: 无需部署流水线即可直接运行；输出文件可被其他工具进一步处理。
- **Dependencies**: 运行环境必须可访问 `github.com:443` 并具备可执行的 `git` 客户端。

## Assumptions
- 三个仓库默认分支名为 `main`；如上游更改默认分支名，脚本需同步调整。
- `--depth=200` 足以覆盖过去 24 小时的提交数（FreeBSD 各仓库每日提交量远低于 200）。
- 脚本运行于支持 Python 3.8+、`subprocess.run` 可调用 `git` 的类 Unix 环境。
- 东八区在无夏令时切换的前提下稳定为 UTC+8。

## Acceptance Criteria

### AC-1: 运行一次即可得到当日输出文件
- **Given**: 机器具备 Python 3 与 `git`，可访问 GitHub
- **When**: 运行 `python3 generate_changelog.py`
- **Then**: 在输出目录下生成一个以当日东八区日期命名的 `YYYY-MM-DD.md` 文件
- **Verification**: `programmatic`
- **Notes**: 文件名中的日期为脚本运行时的东八区日期

### AC-2: 文件包含明确的时间范围
- **Given**: 脚本成功运行
- **When**: 打开当日 Markdown 文件
- **Then**: 开头或标题附近可见形如「YYYY-MM-DD HH:MM 至 YYYY-MM-DD HH:MM (东八区)」的时间范围文本
- **Verification**: `programmatic`

### AC-3: 四个主题小节按优先级组织
- **Given**: 过去 24 小时内存在多个分类的高价值提交
- **When**: 脚本完成分类与聚合
- **Then**: 报告依次呈现「重要合并 / 稳定性与可靠性 / 安全与依赖 / 其他」小节，每节由若干条目组成，总关键变更 4–8 条
- **Verification**: `programmatic` + `human-judgment`（由人工检查扫读体验与条目质量）

### AC-4: 安全相关提交优先归类为 security
- **Given**: 一条提交的 message 或 body 同时命中「security」与「bug fix」关键词
- **When**: 脚本执行分类逻辑
- **Then**: 该提交被归入 security，并出现在报告的「安全与依赖」小节
- **Verification**: `programmatic`

### AC-5: 琐碎提交被过滤
- **Given**: 存在仅修改拼写、空白、pkg-plist、bump port revision 等提交
- **When**: 脚本执行过滤
- **Then**: 它们不会出现在最终报告中
- **Verification**: `programmatic`

### AC-6: 包含「需要关注」小节
- **Given**: 存在命中 TODO/FIXME/XXX 或被标记为 todo 类的提交
- **When**: 脚本完成分类
- **Then**: 报告末尾出现「需要关注」小节，列出最多 3 项需后续跟进的事项
- **Verification**: `programmatic`

### AC-7: 空窗期输出标准提示
- **Given**: 在 24 小时窗口内无任何高价值提交
- **When**: 脚本完成分析
- **Then**: 输出文件内容仅为：「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-8: 时间与日期基于东八区
- **Given**: 运行在任意时区的机器
- **When**: 脚本计算时间窗口与文件名
- **Then**: since/until 时间与输出文件名均以东八区计算，与机器本地时区无关
- **Verification**: `programmatic`

### AC-9: 条目可读性与结构（人工复核）
- **Given**: 已生成一份包含若干条目的报告
- **When**: 评审者在 3 分钟内扫读
- **Then**: 每个条目能快速看出仓库、范围、摘要、作者；总体结构清晰，不做主观推测，引用信息可在 git log 中找到对应证据
- **Verification**: `human-judgment`
- **Notes**: 评审 rubric: 1) 条目不超过 8 条；2) 没有明显遗漏重大 security/stability 条目；3) 没有出现拼写/空白等琐碎变更。

## Open Questions
- [ ] 输出目录固定为 `/workspace/output`，未来是否需要通过命令行参数或环境变量配置？（当前实现采用硬编码）
- [ ] 是否需要在多日连续运行时避免重复生成，或记录最近一次成功生成时间以便调度？
- [ ] `--depth=200` 在极端活跃日是否可能被击穿？是否需要降级为全量 clone 或更大 depth？
