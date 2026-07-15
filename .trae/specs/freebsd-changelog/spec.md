# FreeBSD 自动化变更日志整理工具 - Product Requirement Document

## Overview
- **Summary**: 一个自动化工具，用于从三个 FreeBSD 官方仓库（freebsd-src、freebsd-doc、freebsd-ports）拉取过去 24 小时的提交记录，分析并生成精炼、高价值的变更摘要报告。
- **Purpose**: 帮助工程团队快速浏览和了解 FreeBSD 项目的重要变更，无需逐条查看原始提交记录。
- **Target Users**: FreeBSD 开发者、运维工程师、安全团队及相关工程人员。

## Goals
- 自动拉取并分析三个 FreeBSD 仓库的最新提交
- 按主题分类整理变更（重要合并、稳定性与可靠性、安全与依赖、待跟进事项）
- 生成格式规范、易于扫读的 Markdown 报告
- 过滤琐碎变更，只保留有意义的内容
- 将相关变更归纳为连贯主题而非逐条罗列

## Non-Goals (Out of Scope)
- 不提供历史变更的全文检索功能
- 不发送邮件或其他形式的通知
- 不进行代码质量审查或静态分析
- 不处理非 GitHub 仓库的变更
- 不生成超过 24 小时范围的历史报告

## Background & Context
- 当前已存在基础实现脚本 `generate_changelog.py`，具备仓库初始化、提交拉取、分类过滤和报告生成功能
- 三个目标仓库均为 GitHub 上的公开仓库
- 输出时区要求为东八区（UTC+8）

## Functional Requirements
- **FR-1**: 自动初始化或更新三个目标仓库的本地副本
- **FR-2**: 拉取过去 24 小时内的所有提交记录
- **FR-3**: 过滤掉琐碎变更（如拼写修正、空白符清理等）
- **FR-4**: 按类别分类提交（安全、稳定性、特性、依赖、待跟进）
- **FR-5**: 将相关变更归纳为主题组
- **FR-6**: 生成包含日期范围的 Markdown 报告
- **FR-7**: 在报告中包含「需要关注」部分，列出有风险或需后续行动的事项
- **FR-8**: 无重大变更时输出特定提示信息

## Non-Functional Requirements
- **NFR-1**: 报告生成时间不超过 2 分钟
- **NFR-2**: 输出文件编码为 UTF-8
- **NFR-3**: 每条变更陈述都基于提交的具体证据，不做推测
- **NFR-4**: 报告保持简洁，总计 4-8 条关键变更为宜

## Constraints
- **Technical**: Python 3.6+，依赖 git 命令行工具
- **Dependencies**: 需要网络连接以拉取 GitHub 仓库
- **Business**: 仅处理公开可用的提交记录

## Assumptions
- 目标仓库使用 git 版本控制
- 本地环境已安装 git 命令行工具
- 网络连接稳定，能够访问 GitHub
- 提交信息使用英文描述

## Acceptance Criteria

### AC-1: 仓库初始化与更新
- **Given**: 本地不存在仓库副本或仓库副本已过期
- **When**: 运行工具
- **Then**: 工具自动克隆或更新三个目标仓库
- **Verification**: `programmatic`

### AC-2: 提交拉取与时间范围
- **Given**: 工具已运行
- **When**: 指定东八区时间范围为过去 24 小时
- **Then**: 仅返回该时间范围内的提交记录
- **Verification**: `programmatic`

### AC-3: 琐碎变更过滤
- **Given**: 存在包含拼写修正、空白符清理等琐碎内容的提交
- **When**: 工具处理提交
- **Then**: 此类提交被过滤排除，不纳入报告
- **Verification**: `programmatic`

### AC-4: 提交分类
- **Given**: 提交包含安全相关关键词（如 security、CVE）
- **When**: 工具分析提交
- **Then**: 提交被正确分类到安全类别
- **Verification**: `programmatic`

### AC-5: 相关变更分组
- **Given**: 存在多个主题相关的提交
- **When**: 工具生成报告
- **Then**: 相关提交被归纳为同一主题组
- **Verification**: `human-judgment`

### AC-6: 报告格式与内容
- **Given**: 存在有意义的变更
- **When**: 工具生成报告
- **Then**: 报告按指定格式输出，包含日期范围、4-8 条关键变更和需要关注部分
- **Verification**: `human-judgment`

### AC-7: 无变更提示
- **Given**: 过去 24 小时内无重大变更
- **When**: 工具生成报告
- **Then**: 输出"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-8: 输出文件命名
- **Given**: 工具运行成功
- **When**: 生成报告文件
- **Then**: 文件名为 `年-月-日.md` 格式，保存在 output 目录
- **Verification**: `programmatic`

## Open Questions
- [ ] 如何处理仓库分支名称不一致的问题（main vs master）
- [ ] 是否需要支持增量更新已分析的提交