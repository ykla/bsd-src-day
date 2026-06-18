# FreeBSD 三仓库变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 构建一个可重复运行的命令行工具，对 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库在过去 24 小时内的提交进行自动化抓取、筛选、分类与主题聚合，输出一份精炼、高价值、便于工程团队扫读的变更摘要文件（`年-月-日.md`）。
- **Purpose**: 让 FreeBSD 相关工程团队在东八区工作时段内，能以极低认知成本获悉过去 24 小时内「真正值得关注」的变更，规避手动翻三个仓库 log 的重复劳动，并对安全补丁、潜在回归、TODO 等风险事项进行显式标注。
- **Target Users**: 工程团队成员（平台/内核/构建/安全方向）、发布经理、技术主管。

## Goals
- 基于真实 git 提交证据，生成过去 24 小时的主题化变更摘要（4–8 条为宜）。
- 按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 需要关注」等主题组织输出。
- 过滤拼写、白空格等琐碎变更，避免噪音。
- 每次运行在本地生成一个以「东八区当日日期」命名的 markdown 文件。
- 脚本可重复运行；已有仓库自动增量 `fetch`，无需每次全量 clone。

## Non-Goals (Out of Scope)
- 不做跨 GitHub API 的 PR 级元数据抓取（仅用 git log）；不调用 GitHub REST/GraphQL。
- 不做 LLM 摘要与翻译；仅基于关键词 / 正则 / 启发式分类。
- 不做长期趋势分析、统计图、数据看板。
- 不与外部通知渠道（邮件 / Slack / 钉钉）集成。
- 不提供 Web UI；仅 CLI + 本地 markdown 文件。

## Background & Context
- 现有工作区已存在 `generate_changelog.py` 的基础实现，可作为本轮迭代/加固的起点。
- 三个 FreeBSD 主仓库体量较大，clone 耗时显著，必须支持本地 repo 增量更新（`git fetch` + `reset --hard origin/main`）。
- `ports` 仓库存在大量「bump port revision / mark broken」等常规维护型提交，需重点过滤。
- 「东八区」是唯一报告时区，所有时间窗口与文件名均以该时区计算。

## Functional Requirements
- **FR-1 仓库准备**: 工具在首次运行时克隆 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 到本地 `repos/` 目录；再次运行时对各仓库执行 `git fetch` + `reset` 到 `origin/main`，保持数据新鲜。
- **FR-2 时间窗口**: 以「东八区当前系统时间」为终点，往前 24 小时，作为 `git log --since` 的筛选区间。
- **FR-3 提交采集**: 对每个仓库在窗口内的提交，至少采集 `hash / author / date / subject / full body / touched files` 五类字段。
- **FR-4 噪音过滤**: 通过正则与关键字黑名单排除「拼写修正 / 白空格 / 缩进 / minor tweak / bump port revision / regen pkg-plist / mark broken / mark deprecated / chase rename」等琐碎提交。
- **FR-5 分类判定**: 按优先级 `security > stability > feature > dependency` 对每条非噪音提交进行分类，另识别 `TODO/FIXME/XXX/HACK/WORKAROUND/incomplete` 等风险标识。
- **FR-6 相关性判定**: 一条提交若被分类为 `security/stability/feature` 或触及源码文件（`.c/.h/.cpp/.rs/.go/.py/.sh/.pl/.asm/.s` 或 `Makefile/CMakeLists.txt/meson.build/Cargo.toml/configure/config.*`）或一次修改超过 5 个文件，则视为「有意义变更」。
- **FR-7 主题聚合**: 将同仓库、同分类且关键词（长度 ≥ 4）重叠 ≥ 2 的相邻提交合并为同一组，便于按主题扫读。
- **FR-8 摘要生成**: 每条条目以 `[repo] 提交主题 — author` 的格式输出，至多截断到 120 字符；通过顶层目录名（取前 3 个）提供范围提示。
- **FR-9 文档结构**: 输出 markdown 文件，包含标题、覆盖时间范围声明、4 个主题小节（重要合并 / 稳定性与可靠性 / 安全与依赖 / 其他值得关注的变更）及一个「需要关注」小节（最多 3 条），关键变更总数控制在 4–8 条范围内；若整个时段没有有意义的变更，输出 `过去 24 小时内无重大变更记录。` 单行文本。
- **FR-10 文件落地**: 文件名为 `YYYY-MM-DD.md`（东八区），写入到 `output/` 目录，并在标准输出打印完成状态与分类计数。

## Non-Functional Requirements
- **NFR-1 可重复运行**: 在稳定网络环境下，单机单次运行完成三仓库 fetch + 分析 + 输出的时间应可预期（不做硬性 SLA，但避免明显低效）。
- **NFR-2 鲁棒的 git 交互**: 子进程调用失败不应造成未捕获异常崩溃；`git log` 字段分隔符需能处理提交消息中包含 `|` 的情况（使用固定字段数 `split("|", 3)` 兜底）。
- **NFR-3 时区一致性**: 时间窗口、文件名、时间范围字符串均严格使用东八区（UTC+8），不得受主机默认时区影响。
- **NFR-4 可读代码结构**: 顶层函数 `init_repos / get_commits_since / get_commit_body / get_commit_files / is_trivial / classify_commit / is_significant / group_related / generate_summary / generate_changelog / main`，便于后续维护者按模块阅读。
- **NFR-5 可移植性**: 仅使用 Python 3 标准库（`os / subprocess / datetime / re / pathlib / collections`），不引入第三方依赖。

## Constraints
- **Technical**: Python 3 标准库 + 本机已安装 `git`；不得访问 GitHub API，仅使用 `git` 命令。
- **Business**: 输出必须以中文为主要语言，面向东八区工程团队；文档命名格式固定为 `YYYY-MM-DD.md`。
- **Dependencies**: `https://github.com/freebsd/freebsd-src`、`freebsd-doc`、`freebsd-ports`。

## Assumptions
- 运行环境具备公网访问 GitHub 的能力，且本地磁盘可容纳三个仓库的浅克隆（每仓库 `--depth 200`）。
- 系统中存在 `/usr/bin/env python3`，且 `git` 在 `PATH` 中。
- 三个仓库的默认分支名为 `main`（若后续 FreeBSD 调整分支名，需同步修改脚本）。
- 「过去 24 小时」以运行时刻（东八区）为基准，不是自然日 00:00–23:59。

## Acceptance Criteria

### AC-1: 仓库可自动准备
- **Given**: 本地 `repos/<name>` 目录可能不存在或存在旧 clone
- **When**: 运行 `python3 generate_changelog.py`
- **Then**: 脚本会 clone 缺失仓库，并对已有仓库执行 `git fetch` + `reset --hard origin/main`，命令均成功返回（0）或在失败时被妥善捕获，不会抛出未捕获异常
- **Verification**: `programmatic`

### AC-2: 时间窗口正确（东八区，过去 24 小时）
- **Given**: 运行脚本时东八区时间为 `T`
- **When**: 脚本计算 `since_date` 并调用 `git log --since`
- **Then**: `since_date = T - 24h`，且该字符串以 ISO 格式附带时区偏移 `+08:00` 传递给 git；输出文件顶部时间范围明确标示「东八区」
- **Verification**: `programmatic`

### AC-3: 输出文件名格式符合规范
- **Given**: 脚本在东八区 `2026-06-18 09:00` 运行
- **When**: 写盘完成
- **Then**: 输出文件存在于 `output/2026-06-18.md`，UTF-8 编码
- **Verification**: `programmatic`

### AC-4: 能排除拼写 / 白空格 / 端口维护类琐碎提交
- **Given**: 过去 24 小时内存在典型琐碎提交（例如主题匹配 `Fix typo` / `Remove trailing whitespace` / `Bump port revision` / `Regen pkg-plist`）
- **When**: 脚本完成分类
- **Then**: 这类提交不会出现在最终 markdown 的任何主题小节中
- **Verification**: `programmatic`

### AC-5: 能识别并归类安全补丁
- **Given**: 过去 24 小时内存在含 `CVE-XXXX-XXXXX / security / advisory / overflow / use-after-free` 等关键词的提交
- **When**: 脚本完成分类
- **Then**: 该提交被归类为 `security`，并出现在 markdown 的「安全与依赖」小节
- **Verification**: `programmatic`

### AC-6: 能识别并归类稳定性修复
- **Given**: 过去 24 小时内存在含 `panic / crash / race / leak / deadlock / regression / revert` 等关键词的提交
- **When**: 脚本完成分类
- **Then**: 该提交被归类为 `stability`，并出现在「稳定性与可靠性」小节
- **Verification**: `programmatic`

### AC-7: 能识别并归类新能力 / 功能合并
- **Given**: 过去 24 小时内存在含 `Add / Implement / New driver / Import vendor / Update to version X.Y` 等关键词的提交
- **When**: 脚本完成分类
- **Then**: 该提交被归类为 `feature`，并出现在「重要合并」小节
- **Verification**: `programmatic`

### AC-8: 「需要关注」小节标识 TODO / FIXME 等风险
- **Given**: 过去 24 小时内存在提交 message 或 body 包含 `TODO / FIXME / XXX / HACK`
- **When**: 脚本完成分类
- **Then**: 该提交会出现在 markdown 末尾的「需要关注」小节（最多 3 条），并附上「包含 TODO/FIXME，建议后续跟进」字样
- **Verification**: `programmatic`

### AC-9: 无重大变更时的空输出
- **Given**: 过去 24 小时内三条仓库均无符合「有意义变更」标准的提交（或完全没有提交）
- **When**: 脚本完成
- **Then**: `output/YYYY-MM-DD.md` 内容仅为一行 `过去 24 小时内无重大变更记录。`
- **Verification**: `programmatic`

### AC-10: 输出结构可扫读与主题聚合
- **Given**: 有意义变更 ≥ 4 条
- **When**: 脚本写盘完成
- **Then**: markdown 至少包含：标题行、覆盖时间范围行、按「重要合并 / 稳定性与可靠性 / 安全与依赖」顺序的主题小节、「需要关注」小节；每条变更以项目符号呈现，且单条文本 ≤ 约 120 字符；关键变更总数控制在 4–8 条；相关提交通过关键词聚合在同一组下以 `...及其他 N 项相关变更` 形式合并展示
- **Verification**: `human-judgment`
- **Notes**: 由人工评审检查文件是否可读、主题是否清晰、是否噪音过多。

### AC-11: 脚本失败时优雅降级
- **Given**: 某个仓库 fetch 失败（网络问题或远端分支名变化）
- **When**: 脚本运行
- **Then**: 失败的仓库在标准输出打印提示，但不导致脚本整体未捕获异常退出；其他可访问仓库继续参与汇总
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要在输出中附带每条关键提交的 short hash / GitHub commit URL，以便人工溯源？（当前实现未附带，可作为后续迭代）
- [ ] 是否需要支持「自定义时间窗口」参数（例如最近 7 天 / 自定义起止时间），而非固化 24 小时？
- [ ] 是否需要将脚本改造为可被 CI / cron 定时触发，并把输出提交到本仓库？
