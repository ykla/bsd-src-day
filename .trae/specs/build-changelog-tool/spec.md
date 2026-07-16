# FreeBSD 自动化变更日志整理工具 Spec

## Why
工程团队需要一个每日自动化的变更摘要，从 FreeBSD 三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports）中提取过去 24 小时有意义的变更，减少手动追踪成本，快速掌握风险与关键改动。

## What Changes
- 实现一个 Python CLI 工具，自动拉取三个 FreeBSD 仓库并分析最近 24 小时提交
- 基于正则与启发式规则对提交进行分类（安全、稳定性、功能、依赖）
- 过滤琐碎提交，仅保留有意义的变更
- 将相关提交归纳为主题分组，而非逐条罗列
- 生成结构化 Markdown 文件（`YYYY-MM-DD.md`），按主题组织，包含"需要关注"部分
- 使用东八区（UTC+8）时间

## Impact
- Affected code: `generate_changelog.py`（主要实现文件）
- 新增输出目录 `output/`，生成每日变更日志文件

## ADDED Requirements

### Requirement: 仓库拉取与增量更新
系统 SHALL 支持对三个 FreeBSD 仓库进行浅克隆或增量 fetch，避免全量下载。

#### Scenario: 首次运行
- **WHEN** 本地不存在仓库目录
- **THEN** 系统执行 `git clone --depth 200` 进行浅克隆

#### Scenario: 增量更新
- **WHEN** 本地已存在仓库目录
- **THEN** 系统执行 `git fetch` + `git reset --hard origin/main` 进行增量更新

### Requirement: 提交分类
系统 SHALL 将每条提交归类为以下类别之一：security、stability、feature、dependency、todo、other。

#### Scenario: 安全相关提交
- **WHEN** 提交消息或正文包含 CVE、FreeBSD-SA、vulnerability 等关键词
- **THEN** 该提交归类为 security

#### Scenario: 稳定性相关提交
- **WHEN** 提交消息包含 bug fix、crash、panic、deadlock、race condition 等关键词
- **THEN** 该提交归类为 stability

### Requirement: 琐碎提交过滤
系统 SHALL 过滤掉纯格式修正、拼写修正、空白变更等琐碎提交，确保输出重相关性而非完整性。

#### Scenario: 过滤 typo 修正
- **WHEN** 提交消息匹配 "fix typo" / "correct spelling" / "whitespace" 等模式
- **THEN** 该提交被标记为 trivial 并排除

### Requirement: 相关提交归纳
系统 SHALL 将同一仓库内具有语义关联的提交归纳为同一主题组，而非逐条罗列。

#### Scenario: 多个相关提交
- **WHEN** 两条提交来自同一仓库且消息中有 2 个以上相同的关键词（4+ 字符）
- **THEN** 两条提交被归入同一主题组

### Requirement: 输出格式
系统 SHALL 生成 Markdown 格式的变更日志文件，文件名为 `YYYY-MM-DD.md`。

#### Scenario: 有意义变更存在
- **WHEN** 过滤后存在有意义的提交
- **THEN** 输出包含：日期范围、按主题分组的变更摘要（4-8 条为宜）、"需要关注"部分（1-3 项）

#### Scenario: 无有意义变更
- **WHEN** 过滤后无有意义提交
- **THEN** 输出 "过去 24 小时内无重大变更记录。"

### Requirement: 时区处理
系统 SHALL 使用东八区（UTC+8）计算 24 小时时间窗口。

#### Scenario: 时间范围计算
- **WHEN** 工具在任意时间运行
- **THEN** 以 UTC+8 当前时间向前推 24 小时作为查询范围

### Requirement: 需要关注项识别
系统 SHALL 识别包含 TODO、FIXME、HACK 等标记的提交，并在"需要关注"部分列出。

#### Scenario: 发现 TODO 提交
- **WHEN** 已合并的提交中包含 TODO/FIXME/HACK 关键词
- **THEN** 在"需要关注"部分列出，标注需后续跟进

### Requirement: 证据驱动
系统 SHALL 确保每条摘要陈述都基于提交消息、正文或变更文件的具体证据，不做推测。

#### Scenario: 摘要生成
- **WHEN** 生成某条变更的摘要
- **THEN** 仅使用提交消息和变更文件路径中可验证的信息
