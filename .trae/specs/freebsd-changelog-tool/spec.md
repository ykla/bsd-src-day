# FreeBSD 变更日志工具 - 产品需求文档

## Overview
- **Summary**: 开发一个自动化工具，用于从三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）分析过去 24 小时内的变更，生成精炼、高价值的变更日志摘要，便于工程团队快速浏览。
- **Purpose**: 自动化整理三个 FreeBSD 仓库变更，让工程团队快速获取重要更新，避免遗漏关键变更。
- **Target Users**: FreeBSD 工程团队、开发者和用户。

## Goals
- 自动克隆/更新三个 FreeBSD 仓库
- 分析过去 24 小时（东八区）内的所有提交
- 对提交进行分类和过滤，排除琐碎变更
- 按重要合并、稳定性与可靠性、安全与依赖、需要关注等主题组织变更
- 生成符合规范的 Markdown 格式日志文件
- 保持输出简洁、易于扫读

## Non-Goals (Out of Scope)
- 不会提供完整的提交历史记录
- 不会生成超过 24 小时范围的变更
- 不会支持非 FreeBSD 项目的仓库

## Background & Context
- 三个 FreeBSD 仓库规模庞大，每天有大量提交，需要工具通过自动化筛选重要变更
- 使用 git 作为版本控制系统，GitHub 作为托管平台
- 用户要求采用东八区时区，输出到年-月-日.md 格式文件

## Functional Requirements
- **FR-1**: 克隆或更新三个 FreeBSD 仓库
- **FR-2**: 获取过去 24 小时内的所有提交
- **FR-3**: 对提交进行分类（重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-4**: 过滤掉琐碎或常规变更
- **FR-5**: 合并相关变更为连贯主题
- **FR-6**: 生成 Markdown 格式的变更日志

## Non-Functional Requirements
- **NFR-1**: 输出文件以 年-月-日.md 格式命名
- **NFR-2**: 使用东八区时区
- **NFR-3**: 输出包含完整的日期范围标注
- **NFR-4**: 关键变更总计 4-8 条为宜
- **NFR-5**: 需要关注部分 1-3 条
- **NFR-6**: 如无重大变更，输出特定提示消息

## Constraints
- **Technical**: 使用 Python 实现，依赖 git 命令行工具
- **Business**: 24 小时内完成（自动任务触发
- **Dependencies**: GitHub 仓库可公开访问
- **存储**: 需要足够空间存储三个仓库

## Assumptions
- git 和 Python 3 在运行环境中可用
- GitHub 仓库始终可访问
- 三个仓库主要分支为 main 分支

## Acceptance Criteria

### AC-1: 成功克隆/更新仓库
- **Given**: 目标目录为空或已有旧仓库
- **When**: 工具启动运行
- **Then**: 三个 FreeBSD 仓库被克隆或更新到最新状态
- **Verification**: `programmatic`

### AC-2: 获取过去 24 小时提交
- **Given**: 仓库已准备好
- **When**: 工具分析提交
- **Then**: 仅获取东八区过去 24 小时内的所有提交
- **Verification**: `programmatic`

### AC-3: 分类和过滤提交
- **Given**: 已获取提交列表
- **When**: 处理提交
- **Then**: 提交被正确分类，琐碎变更被过滤
- **Verification**: `programmatic`

### AC-4: 生成规范输出
- **Given**: 已处理的提交
- **When**: 生成变更日志
- **Then**: 输出符合要求的 Markdown 格式，包含所有必要部分
- **Verification**: `programmatic`

### AC-5: 正确的文件命名
- **Given**: 工具运行完成
- **When**: 保存输出文件
- **Then**: 文件以年-月-日.md 格式命名
- **Verification**: `programmatic`

### AC-6: 无变更时的提示
- **Given**: 过去 24 小时无重大变更
- **When**: 工具运行
- **Then**: 输出「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要支持配置自定义分支而非默认 main 分支?
- [ ] 是否需要添加自动化定时运行?
