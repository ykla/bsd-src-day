# FreeBSD 三仓库 24 小时自动化变更日志 - Product Requirement Document

## Overview
- **Summary**: 一个基于 Python 与 git 的自动化工具，每天对 FreeBSD 的三个核心仓库（freebsd-src / freebsd-doc / freebsd-ports）过去 24 小时内的提交进行抓取、过滤与主题归纳，输出一份精炼、高价值、便于工程团队快速扫读的日度 Markdown 变更摘要。
- **Purpose**: 为维护者、提交者以及下游使用者提供一个低噪声的每日视图，从海量 commit 中筛出安全补丁、稳定性修复、功能合并与依赖升级四类有意义变化，并标出需要后续跟进的条目。
- **Target Users**: FreeBSD 开发者、ports 维护者、文档翻译者、工程/发布团队，以及需要每日跟进上游变更的下游厂商。

## Goals
- 每天自动从 GitHub 拉取三个仓库的最新提交（浅克隆即可）。
- 以中国标准时间（东八区，UTC+8）为基准生成「过去 24 小时」窗口。
- 按主题归纳成 4–8 条核心变更条目，按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四个板块组织。
- 将最终结果写入 `YYYY-MM-DD.md` 文件（`2026-05-16.md` 样式），便于归档与浏览。
- 在当日无有意义变更时输出固定文本：「过去 24 小时内无重大变更记录。」

## Non-Goals (Out of Scope)
- 不实现 GitHub Issue / PR 级的评论/投票等 API 聚合，仅基于本地 git 日志。
- 不做自然语言摘要模型（LLM）生成；不引入外部 API 调用。
- 不做跨日增量对比、趋势分析或可视化图表。
- 不提供 Web UI，不实现邮件/IM 推送。
- 不覆盖 FreeBSD 下除指定三个仓库外的其他仓库。

## Background & Context
- 工作目录 `/workspace` 已存在一个早期脚本 `generate_changelog.py`，结构与本需求基本对齐，但需要对分类器、主题归纳和输出格式进行规范化。
- 三个仓库体积较大，必须使用 `--depth` 进行浅克隆/抓取，降低磁盘与网络成本。
- 时区统一为东八区，所有时间比较与展示必须显式使用 UTC+8（Python `timezone(timedelta(hours=8))`），避免本地时区带来的歧义。
- 输出文件命名遵循 `YYYY-MM-DD.md`；若同一日内多次运行应覆盖同名文件。

## Functional Requirements
- **FR-1 仓库准备**: 对三个仓库执行浅克隆或增量 fetch + reset 到 `origin/main`（若仓库不存在则 clone，存在则 update）。
- **FR-2 时间窗口**: 以东八区当前时间为基准，计算「现在 - 24h」作为 since；所有 git 查询使用 ISO 严格格式含时区信息。
- **FR-3 提交获取**: 通过 `git log --since` 获取提交哈希、作者、日期、主题（subject），并对每条提交取完整正文（body）与影响文件列表。
- **FR-4 过滤与分类**:
    - 跳过明显琐碎提交（拼写/空白/格式、pkg-plist/port revision 等常规维护）。
    - 按关键字分类为 `security / stability / feature / dependency / todo / other` 六类，优先级按 security→stability→feature→dependency 顺序。
- **FR-5 显著性判断**: 若被划入 security/stability/feature 任一主题；或命中源代码/Makefile/配置文件；或影响文件数 ≥ 阈值，则判定为「有意义」。
- **FR-6 主题归纳**: 对同一仓库下词汇重合度较高的提交进行合并，以「主题 + 相关条目若干」形式呈现，避免逐条罗列。
- **FR-7 输出结构**:
    - 标题行：`# FreeBSD 变更日志 - YYYY-MM-DD`
    - 覆盖时间范围（东八区）。
    - 依次输出 `重要合并 / 稳定性与可靠性 / 安全与依赖` 等板块，总条数控制在 4–8 条。
    - 单独 `需要关注` 部分，列出 1–3 条风险/待跟进事项。
    - 每一条变更应带仓库标识、简述、范围（顶层目录）、作者；相关变更数可附「及其他 N 项相关变更」。
- **FR-8 空输出处理**: 当过滤后无有意义变更时，输出文件只包含一行中文：「过去 24 小时内无重大变更记录。」
- **FR-9 文件落盘**: 将最终内容写入 `output/YYYY-MM-DD.md`，UTF-8 编码。

## Non-Functional Requirements
- **NFR-1 可运行性**: 脚本在标准 Python 3 环境（仅使用 stdlib，无第三方依赖）直接执行即可输出结果。
- **NFR-2 健壮性**: 任一仓库抓取失败不应中断整个流程；应打印警告并继续处理其他仓库。
- **NFR-3 可复现性**: 同一日同一份仓库快照，重复运行应产出相同文件内容。
- **NFR-4 性能**: 单仓浅抓取与处理时间应在分钟级以内；`--depth` 不做更深。
- **NFR-5 可读性**: 输出结构清晰、有层次、便于扫读；不引入 Markdown 语法错误。

## Constraints
- **Technical**: 纯 Python 3 标准库；调用系统 `git`；输出为单文件 Markdown。
- **Business**: 每日调度（具体由外部 runner 负责），结果文件落盘到仓库下的 `output/`。
- **Dependencies**: 外部依赖只有 `git`；网络需能访问 `github.com`。

## Assumptions
- 三个仓库的默认主分支名为 `main`（或脚本内存在兼容分支名处理逻辑）。
- 机器时区无关紧要，脚本内部强制 UTC+8。
- 脚本运行用户对 `repos/` 与 `output/` 目录具备读写权限。

## Acceptance Criteria

### AC-1: 时间窗口正确
- **Given**: 当前时间为东八区 `YYYY-MM-DD HH:MM`
- **When**: 运行脚本后查看生成的 `YYYY-MM-DD.md` 文件顶部
- **Then**: 顶部时间范围行显示「东八区」，起始时间 = 当前时间 - 24h，结束时间 = 当前时间；格式符合示例。
- **Verification**: `programmatic`
- **Notes**: 通过读取文件头与 `datetime` 校验。

### AC-2: 三个仓库均被拉取/更新
- **Given**: 初始无 `repos/` 目录，或目录内仓库未同步
- **When**: 执行脚本并检查日志输出
- **Then**: 脚本日志依次显示三个仓库的 clone/fetch 动作；`repos/freebsd-src`、`repos/freebsd-doc`、`repos/freebsd-ports` 均存在且包含 `.git`。
- **Verification**: `programmatic`

### AC-3: 24 小时内提交被识别
- **Given**: 仓库处于最新状态，过去 24 小时存在提交
- **When**: 脚本运行并打印「freebsd-src: N 条提交」等行
- **Then**: 三仓各自计数 ≥ 0，总计打印一次；计数与 `git log --since=<24h前>` 结果一致。
- **Verification**: `programmatic`

### AC-4: 琐碎提交被过滤
- **Given**: 存在明显拼写/空白/commit message 命中 `TRIVIAL_PATTERNS` 的提交
- **When**: 脚本分类后统计
- **Then**: 该类提交不会出现在四个主题板块与需要关注板块中。
- **Verification**: `programmatic`

### AC-5: 分类与显著性符合规则
- **Given**: 存在一条包含 "CVE-xxxx-xxxx" 的 commit
- **When**: 脚本分类运行
- **Then**: 该提交被划入 `security` 类别，并进入「安全与依赖」板块。
- **Verification**: `programmatic`

### AC-6: 输出结构符合 4 板块模板
- **Given**: 有有意义变更
- **When**: 查看生成的 Markdown
- **Then**: 至少包含标题、覆盖时间范围、至少一个主题板块（重要合并 / 稳定性与可靠性 / 安全与依赖）、以及「需要关注」部分或显式说明「过去 24 小时内无重大变更记录。」；主题总条目在 4–8 之间。
- **Verification**: `human-judgment` + `programmatic`

### AC-7: 需要关注板块存在
- **Given**: 分类结果中包含 `todo` 或被判定有风险的提交
- **When**: 查看文件尾
- **Then**: 存在「## 需要关注」板块，列出 1–3 条。
- **Verification**: `programmatic`

### AC-8: 空输出正确
- **Given**: 过去 24 小时内无任何有意义提交（或人工构造该情形）
- **When**: 查看生成的 `.md`
- **Then**: 文件内容为一行中文：「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-9: 文件名与编码正确
- **Given**: 当日日期 `YYYY-MM-DD`
- **When**: 运行脚本后检查 `output/`
- **Then**: 存在 `output/YYYY-MM-DD.md`，UTF-8 编码；文件名与示例 `2026-05-16.md` 同形。
- **Verification**: `programmatic`

### AC-10: 无外部 Python 依赖
- **Given**: 干净 Python 3 环境（无 venv，无 requirements）
- **When**: 运行 `python3 generate_changelog.py`
- **Then**: 脚本能成功运行至文件写出；无 `ImportError`。
- **Verification**: `programmatic`

### AC-11: 语言与可读性
- **Given**: 生成的 Markdown 文件
- **When**: 人工审阅
- **Then**: 语言简洁、可扫读；每条陈述基于 commit message 可验证；结构层次分明；无语法错误。
- **Verification**: `human-judgment`

## Open Questions
- [ ] 是否需要在 `output/` 目录下保留旧文件而非覆盖？（当前默认覆盖，如需要再调整）
- [ ] 是否需要将脚本集成到 `cron`/`systemd-timer` 等外部调度器，或由上层 runner 自行负责？
- [ ] 默认 `origin/main` 是否覆盖三仓实际主分支名称？（必要时可在脚本内回退 `origin/master`）
