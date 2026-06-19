# FreeBSD 三个仓库自动化变更日志整理工具 - Product Requirement Document

## Overview
- **Summary**: 本工具每天拉取 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库在过去 24 小时（东八区）内的提交，通过启发式分类与过滤，生成一份精炼、高价值的中文 Markdown 变更摘要，便于 FreeBSD 工程团队快速浏览当日重点变更。
- **Purpose**: 解决「三个 FreeBSD 上游仓库每日提交量大，人工扫读成本高」的问题，帮助团队聚焦于真正重要的合并、稳定性修复、安全补丁和风险项，减少信息噪声。
- **Target Users**: FreeBSD 开发与维护团队、依赖 FreeBSD 上游的下游发行版与产品团队。

## Goals
- 自动化拉取三个 FreeBSD 仓库并分析最近 24 小时内的提交。
- 按主题（重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项）组织输出 4–8 条高价值摘要。
- 将相关变更归纳为连贯主题，而非逐条罗列。
- 过滤掉拼写修正、空白字符调整、小版本 bump 等琐碎或常规变更。
- 在东八区时间下输出格式为 `YYYY-MM-DD.md` 的 Markdown 文件。
- 无有意义变更时，文件内容为「过去 24 小时内无重大变更记录。」。

## Non-Goals (Out of Scope)
- 不提供 Web 前端、通知推送（邮件 / IM）或历史数据聚合。
- 不翻译提交信息；仅在必要时以中文撰写分类标题与引导语。
- 不做语义级别的自动摘要（AI 大模型重写），只基于 commit 消息、diff 文件列表与提交正文做启发式归类与引用。
- 不分析 GitHub Issue 或 PR discussion；仅使用 `git` 本地历史。
- 不做跨多日对比与长周期趋势分析。

## Background & Context
- 现有实现位于 [generate_changelog.py](file:///workspace/generate_changelog.py)，已经实现了「拉取三仓库、过滤琐碎提交、分类、生成 Markdown」的雏形，但存在若干结构与鲁棒性问题（见下方 Open Questions/改进列表），需要规范化并重写为可稳定生产运行的版本。
- 三个仓库默认分支为 `main`（部分历史分支为 `master`），脚本使用 `--depth 200` 进行浅克隆以节省带宽。
- 输出目录约定：脚本当前目录下 `output/YYYY-MM-DD.md`。

## Functional Requirements
- **FR-1 仓库管理**：脚本启动时自动检查 `repos/` 目录；若仓库不存在则 `git clone`，若存在则 `git fetch` + `git reset --hard origin/main` 以保证本地与远端同步。
- **FR-2 时间窗口**：默认使用东八区（UTC+8）当前时间往前推 24 小时作为时间窗口；可通过命令行参数覆盖「基准日期」。
- **FR-3 提交采集**：对每个仓库在时间窗口内执行 `git log --since`，收集 `hash / author / date / subject`，并对每条有效提交补齐 `body` 与 `files` 列表。
- **FR-4 琐碎过滤**：根据提交消息与文件列表识别琐碎变更（拼写修正、空白调整、`bump port revision`、`regen pkg-plist`、`mark broken/deprecated` 等），并剔除它们。
- **FR-5 主题归类**：对非琐碎提交进行优先级主题归类，依次为 `security` → `stability` → `feature` → `dependency` → `todo/other`，每条只归到一个最高优先级主题。
- **FR-6 相关性聚合**：同一仓库内多条提交若共享 ≥2 个 4 字符以上关键词，则归并为同一主题块，以「主条目 + …及其他 N 项相关变更」形式呈现。
- **FR-7 Markdown 输出**：生成结构化 Markdown 文件，包含顶部日期范围声明、按主题分区的 4–8 条条目、以及「需要关注」小节（1–3 条）。
- **FR-8 空仓处理**：若过滤后无任何「有意义」提交，则仅输出一行：「过去 24 小时内无重大变更记录。」。
- **FR-9 命令行入口**：提供 `--date YYYY-MM-DD`、`--hours N`、`--output-dir PATH`、`--repos-dir PATH` 等参数，方便手工回溯任意日期或更改路径。

## Non-Functional Requirements
- **NFR-1 性能**：单次全量运行（含 fetch）在常规家用带宽下 ≤ 5 分钟完成（不包括首次 clone）。
- **NFR-2 鲁棒性**：任何单仓库 fetch / log 失败不得影响其它仓库；脚本以非零退出码报告失败并写入失败原因到 stderr。
- **NFR-3 可读性**：最终 Markdown 单文件 ≤ 2500 汉字（约一张 A4 可读屏幕），条目不超过 8 条，以利于快速扫读。
- **NFR-4 时区一致性**：所有时间显示与窗口计算统一使用东八区（UTC+8），ISO 字符串中包含 `+0800` 偏移。
- **NFR-5 可审计**：每条摘要必须附带仓库名、提交消息首行、作者（可选），以便读者回溯原 commit；不做任何超出现有 commit 文本的推测陈述。

## Constraints
- **Technical**: Python 3.9+ 标准库 + `git` 命令行；不引入 PyPI 依赖；不使用 GitHub API（避免令牌、速率限制）。
- **Business**: 内容全中文标题与结构；提交消息保留原文，不做翻译改写。
- **Dependencies**: 运行环境需能访问 `github.com` 的 `git` 协议；本地需安装 `git` ≥ 2.30。

## Assumptions
- 三个仓库默认分支均为 `main`；若仓库实际为 `master`，由运维通过 `--branch` 参数覆盖。
- `--depth 200` 的浅克隆足以覆盖任意 24 小时窗口；若当日提交异常多，脚本会在日志中提示，但不中断流程。
- 提交消息中的关键词足以支撑「安全 / 稳定 / 特性 / 依赖」的启发式归类；不做人工二次审阅。

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 本地 `repos/` 目录下存在或不存在三个 FreeBSD 仓库
- **When**: 运行脚本
- **Then**: 脚本对不存在的仓库执行 clone，对已存在仓库执行 fetch + reset 到 `origin/main`；三个仓库最终 `HEAD` 与远端一致
- **Verification**: `programmatic`
- **Notes**: 可通过 `git -C <dir> rev-parse HEAD` 与远端比较进行验证。

### AC-2: 时间窗口与东八区
- **Given**: 系统时间为东八区任意时刻
- **When**: 脚本以默认参数运行
- **Then**: 日志输出的「since / until」时间与文件命名 `YYYY-MM-DD.md` 均以东八区为准；`git log --since` 传入 `+0800`
- **Verification**: `programmatic`

### AC-3: 琐碎过滤生效
- **Given**: 输入包含若干拼写修正、`bump port revision`、`fix whitespace` 等提交
- **When**: 脚本执行完 `is_trivial()`
- **Then**: 上述提交均不出现在最终 Markdown 中
- **Verification**: `programmatic`

### AC-4: 主题归类正确
- **Given**: 提交消息分别包含 "CVE-2026-1234"、"kernel panic"、"new driver for..."、"bump openssl to 3.2"、"TODO: verify later"
- **When**: `classify_commit()` 被调用
- **Then**: 依次归类为 `security / stability / feature / dependency / todo`，优先级高者覆盖优先级低者
- **Verification**: `programmatic`

### AC-5: 聚合相关提交
- **Given**: 同一仓库内有多条消息共享 `zstd` 与 `compress` 等关键词
- **When**: `group_related()` 运行
- **Then**: 这些提交被归并为一条，且摘要显示「…及其他 N 项相关变更」
- **Verification**: `programmatic`

### AC-6: Markdown 结构符合模板
- **Given**: 存在有意义的提交
- **When**: 脚本输出 `output/YYYY-MM-DD.md`
- **Then**: 文件包含标题、覆盖日期范围、若干主题小节（总计 4–8 条条目）与「需要关注」小节
- **Verification**: `human-judgment` + 程序校验顶层结构

### AC-7: 空仓场景输出正确
- **Given**: 过去 24 小时内无任何有效提交，或全部被琐碎过滤
- **When**: 脚本结束
- **Then**: 输出文件内容仅为一行：「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-8: 命令行参数生效
- **Given**: 传入 `--date 2026-05-15 --hours 48 --output-dir /tmp/out`
- **When**: 脚本运行
- **Then**: 时间窗口为 2026-05-14 00:00 ~ 2026-05-16 00:00（东八区解释），输出写入 `/tmp/out/2026-05-15.md`
- **Verification**: `programmatic`

### AC-9: 单仓库失败不影响全局
- **Given**: 某一仓库因网络失败
- **When**: 脚本运行
- **Then**: 其它两个仓库继续分析；脚本输出非零退出码，stderr 中有失败仓库名与原因
- **Verification**: `programmatic`

### AC-10: 输出简洁可读
- **Given**: 完整运行产物
- **When**: 由人工审阅
- **Then**: 内容不超过 8 条主条目，语言精炼、结构清晰，便于 1–2 分钟内扫读
- **Verification**: `human-judgment`

## Open Questions
- [ ] 是否需要对 `freebsd-ports` 的 `bump PORTVERSION` 与新端口新增分别处理，以避免漏报重要升级？
- [ ] 是否需要在输出中附带 commit hash（短 7 位）以便读者精确定位？当前实现只打印作者与主题路径。
- [ ] 是否需要在每次运行后附加一个 `index.md` 归档目录，便于跨日浏览？
