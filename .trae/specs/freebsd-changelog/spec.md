# FreeBSD 三仓库每日变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 构建/维护一个 Python 命令行工具，每日自动从 freebsd-src、freebsd-doc、freebsd-ports 三个 GitHub 仓库拉取过去 24 小时（东八区）的提交，按主题分类过滤并输出 `YYYY-MM-DD.md` 文件，内容为高价值摘要，便于工程团队快速扫读。
- **Purpose**: 解决工程团队跨多仓追踪重要变更效率低、噪音信息过多的问题，提高对 FreeBSD 上游关键 PR/提交的响应速度。
- **Target Users**: 基于 FreeBSD 的工程团队、Release 工程师、运维与安全值班人员。

## Goals
- 对三个 FreeBSD 官方仓库自动进行每日拉取与增量分析。
- 按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四大主题输出 4–8 条关键变更。
- 忽略琐碎/常规变更（拼写、缩进、风格等），确保输出精炼。
- 在「需要关注」部分列出 1–3 项高风险或需后续行动事项。
- 在无重大变更时输出固定语句。
- 输出文件以 `YYYY-MM-DD.md` 命名，时间以北京时间（东八区）为准。

## Non-Goals (Out of Scope)
- 不实现 Web UI / 图形界面。
- 不做跨平台 GUI，仅支持 *nix shell 环境。
- 不做 PR 级别精细分类（不调用 GitHub API 解析 PR 元数据，仅基于 git log/commit）。
- 不做历史回溯与对比分析（只覆盖最近 24 小时）。
- 不进行代码审查或产生正式 SA/公告，只输出摘要。

## Background & Context
- 现有实现：`/workspace/generate_changelog.py` 已具备仓库 clone/fetch、commit 过滤与分类、输出 markdown 的基本骨架。
- 三个仓库体量不同，ports 提交频率高，多为端口升级；src 多为内核/系统级改动；doc 为文档变更。过滤策略需差异化。
- 工具需可重复运行，且对带宽友好（shallow clone，深度可调）。
- 东八区时间为官方工作日/文档时区，日志文件命名也以东八区当日为准。

## Functional Requirements
- **FR-1**: 工具可自动从 GitHub 拉取/更新三个仓库 `freebsd-src`、`freebsd-doc`、`freebsd-ports`。
- **FR-2**: 解析过去 24 小时（以东八区计算 now - 24h 到 now）内的提交。
- **FR-3**: 基于 commit message 与 diff 范围进行主题分类（重要合并/稳定性/安全与依赖/待跟进）。
- **FR-4**: 过滤掉琐碎/常规/风格类变更。
- **FR-5**: 将相关变更归纳成主题条目，非逐条罗列。
- **FR-6**: 生成 `YYYY-MM-DD.md` 输出文件，命名以东八区当日日期；无重要变更时输出："过去 24 小时内无重大变更记录。"。
- **FR-7**: 输出文件包含时间范围、按主题的 4–8 条条目，以及「需要关注」1–3 条。
- **FR-8**: 每条陈述必须指向具体 commit（repo + 标题 + 作者，不做推测。

## Non-Functional Requirements
- **NFR-1**: 单次运行时间 <= 5 分钟（主要耗时在 git fetch，受网络影响）。
- **NFR-2**: 不依赖外部 API（仅使用本地 git 命令，避免 GitHub API 配额/限流）。
- **NFR-3**: 代码风格与现有脚本一致，文件不超过 500 行。
- **NFR-4**: 输出为 UTF-8 编码 markdown，易读、可被 GitHub/渲染。
- **NFR-5**: 工具对重复运行幂等：多次运行同日期会覆盖同名文件。

## Constraints
- **Technical**: Python 3，依赖标准库 + 系统 git 客户端；无第三方包。
- **Dependencies**: 仅依赖系统命令 `git`；三个 GitHub 仓库可访问。
- **Business**: 输出需中文；时区东八区。

## Assumptions
- 运行环境有稳定的网络访问 GitHub，且已安装 Python 3.8+ 和 git。
- 三个 FreeBSD 仓库默认分支为 `main` 或（历史上）`master`；脚本可容错。
- 24 小时窗口内的提交数量可被 `--depth 200` 浅克隆覆盖（若不够，可加大）。
- 每日运行一次；文件命名基于运行时刻的东八区日期。

## Acceptance Criteria

### AC-1: 工具可成功拉取/更新三个仓库
- **Given**: 工作目录 `/workspace` 存在且可写，`git` 已安装
- **When**: 运行 `python3 generate_changelog.py`
- **Then**: `/workspace/repos/freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个目录存在，并包含最近 200+ 提交
- **Verification**: `programmatic`

### AC-2: 输出文件以东八区日期命名并存在
- **Given**: 脚本成功完成
- **When**: 检查输出目录
- **Then**: 生成文件 `/workspace/output/YYYY-MM-DD.md`（以东八区当日日期为准，如 2026-06-16.md）
- **Verification**: `programmatic`

### AC-3: 输出包含日期范围（东八区）
- **Given**: 生成的 md 文件存在
- **When**: 检查文件开头
- **Then**: 可见形如 `覆盖时间范围：YYYY-MM-DD HH:MM 至 YYYY-MM-DD HH:MM (东八区)` 的行
- **Verification**: `programmatic`

### AC-4: 按四大主题输出 4–8 条变更，且忽略琐碎项
- **Given**: 存在有效提交
- **Then**: 输出按「重要合并 / 稳定性与可靠性 / 安全与依赖」等主题组织；单一主题下不罗列 5 条以上；未出现拼写/缩进/风格类琐碎项
- **Verification**: `human-judgment`
- **Notes**: 评审者通读文件，判断结构与相关性。

### AC-5: 包含「需要关注」段落
- **Given**: 文件存在
- **Then**: 文件中含「需要关注」章节，条目数 1–3，或明确标注无。
- **Verification**: `programmatic` + `human-judgment`

### AC-6: 每条变更指向具体 commit/repo/作者证据
- **Given**: 输出条目
- **Then**: 每条均标注 `[repo]` 前缀与作者，commit 标题不做推测
- **Verification**: `human-judgment`

### AC-7: 无重大变更时输出固定语句
- **Given**: 24 小时内未检出有意义变更
- **Then**: 文件内容仅为："过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-8: 相关提交被归纳为主题
- **Given**: 输出存在
- **Then**: 主题下的条目将相似/相关提交归纳（而非逐条罗列）
- **Verification**: `human-judgment`

## Open Questions
- [ ] 是否需要对历史日期（非今天）的回溯能力？当前仅支持运行当日 24 小时。
- [ ] 对 ports 的 portrevision bump 是否应默认视为琐碎？当前脚本将 `bump port revision` 视为 trivial。
- [ ] 是否需要邮件/通知渠道？当前仅生成文件。
