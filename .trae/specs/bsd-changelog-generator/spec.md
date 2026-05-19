# FreeBSD 变更日志整理工具 - Product Requirement Document

## Overview
- **Summary**: 这是一个自动化工具，用于分析 FreeBSD 三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的所有提交，并生成精炼、高价值的变更摘要报告，便于工程团队快速浏览。
- **Purpose**: 帮助团队快速识别重要变更、Bug 修复、安全更新、依赖升级以及需要后续关注的事项，避免遗漏关键信息。
- **Target Users**: FreeBSD 工程团队、贡献者、维护者以及关注 FreeBSD 项目进展的开发者。

## Goals
- 自动拉取三个 FreeBSD 核心仓库的最新代码
- 分析过去 24 小时内的所有提交
- 过滤掉琐碎和常规变更
- 将重要变更按主题分类（重要合并、稳定性与可靠性、安全与依赖）
- 识别需要后续关注的事项
- 生成结构化、易于阅读的 Markdown 格式报告
- 输出报告文件名为「年-月-日.md」格式

## Non-Goals (Out of Scope)
- 不会分析超过 24 小时的历史数据
- 不会生成详细的提交历史或完整 diff 记录
- 不会自动提交报告或发送通知
- 不会对变更进行代码审查或质量评估

## Background & Context
- 项目已存在一个基础实现 [generate_changelog.py](file:///workspace/generate_changelog.py)
- 需要遵循 FreeBSD 项目的现有代码库结构和规范
- 时区统一使用东八区

## Functional Requirements
- **FR-1**: 使用 git 拉取/更新三个 FreeBSD 核心仓库
- **FR-2**: 分析过去 24 小时内的所有提交（以东八区为基准）
- **FR-3**: 过滤琐碎变更（如拼写错误、空白字符修复等）
- **FR-4**: 将重要变更分类为安全、稳定性、功能、依赖等类别
- **FR-5**: 识别包含 TODO/FIXME 或有风险的变更
- **FR-6**: 将相关变更按主题归纳，而非逐条罗列
- **FR-7**: 生成 Markdown 格式的变更日志报告，包含日期范围、分类变更和需要关注部分
- **FR-8**: 输出文件命名为「年-月-日.md」格式

## Non-Functional Requirements
- **NFR-1**: 工具应该能够在常见的 Unix/Linux 环境中运行
- **NFR-2**: 首次克隆仓库时应采用浅克隆以节省时间和空间
- **NFR-3**: 报告生成时间应控制在合理范围内（不超过几分钟）
- **NFR-4**: 代码结构清晰，便于后续维护和扩展

## Constraints
- **Technical**: 使用 Python 3，依赖 git 命令行工具
- **Business**: 时区统一为东八区
- **Dependencies**: 依赖 git 和 Python 3 标准库（无需额外依赖包）

## Assumptions
- 用户环境已安装 Python 3 和 git
- 用户有足够的网络连接访问 GitHub
- 用户有足够的磁盘空间存储三个仓库
- 仓库的默认分支为 main（某些仓库可能需要调整）

## Acceptance Criteria

### AC-1: 仓库初始化
- **Given**: 工具首次运行
- **When**: 执行工具
- **Then**: 三个 FreeBSD 仓库被正确克隆到 repos/ 目录
- **Verification**: `programmatic`

### AC-2: 提交分析
- **Given**: 仓库已初始化
- **When**: 工具分析过去 24 小时的提交
- **Then**: 正确获取符合时间范围的提交
- **Verification**: `programmatic`

### AC-3: 变更分类
- **Given**: 已获取提交
- **When**: 工具对提交进行分类和过滤
- **Then**: 重要变更被正确识别，琐碎变更被过滤
- **Verification**: `programmatic`

### AC-4: 报告生成
- **Given**: 分析完成
- **When**: 工具生成报告
- **Then**: 生成符合格式要求的 Markdown 报告文件
- **Verification**: `programmatic` 和 `human-judgment`

### AC-5: 无变更场景
- **Given**: 过去 24 小时内无重大变更
- **When**: 工具运行
- **Then**: 输出「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

## Open Questions
- 暂无
