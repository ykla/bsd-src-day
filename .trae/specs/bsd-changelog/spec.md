# FreeBSD 自动化变更日志整理工具 - Product Requirement Document

## Overview
- **Summary**: 自动化工具，用于拉取并分析三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的提交，生成精炼、高价值的变更摘要
- **Purpose**: 便于工程团队快速浏览和了解过去 24 小时内 FreeBSD 项目的重要变更
- **Target Users**: FreeBSD 开发者、系统管理员、贡献者

## Goals
- 从三个 GitHub 仓库自动拉取最新代码
- 分析过去 24 小时（东八区）内的提交
- 按主题分类整理重要变更（重要合并、稳定性、安全与依赖、待跟进）
- 生成易于扫读的 Markdown 格式报告
- 过滤琐碎或常规变更，突出高价值内容

## Non-Goals (Out of Scope)
- 不提供历史回溯功能（仅关注过去 24 小时）
- 不提供实时监控或推送通知
- 不分析提交代码的详细实现逻辑
- 不生成完整的变更统计报表
- 不创建 PR 或发送邮件等后续动作

## Background & Context
- 三个核心仓库构成 FreeBSD 项目的主要部分
- 使用 Git 进行版本控制
- 工具需要处理大量提交，因此需要智能过滤机制
- 输出需要符合工程团队的阅读习惯

## Functional Requirements
- **FR-1**: 能够自动克隆或更新三个指定仓库
- **FR-2**: 能够获取指定时间范围内的提交列表
- **FR-3**: 能够分析提交信息（标题、正文、修改文件）
- **FR-4**: 能够智能分类提交（安全、稳定性、功能、依赖、待跟进）
- **FR-5**: 能够过滤掉琐碎或常规变更
- **FR-6**: 能够将相关提交分组
- **FR-7**: 能够按指定格式生成 Markdown 报告

## Non-Functional Requirements
- **NFR-1**: 报告生成应在合理时间内完成（< 10 分钟）
- **NFR-2**: 报告应包含 4-8 条关键变更，1-3 个需要关注的事项
- **NFR-3**: 输出格式清晰、易于扫读
- **NFR-4**: 所有时间处理基于东八区

## Constraints
- **Technical**: Python 3, Git, GitHub 仓库访问权限
- **Business**: 仅用于内部工程团队参考，不对外发布
- **Dependencies**: git 命令行工具, Python 3 标准库

## Assumptions
- 三个仓库的默认分支为 main 分支
- 网络连接稳定，能够访问 GitHub
- 本地有足够的磁盘空间存放三个仓库
- 提交信息使用英文（FreeBSD 项目惯例）

## Acceptance Criteria

### AC-1: 仓库初始化成功
- **Given**: 工具首次运行，本地没有仓库副本
- **When**: 执行 init_repos() 函数
- **Then**: 三个仓库被成功克隆到 repos/ 目录
- **Verification**: `programmatic`

### AC-2: 仓库更新成功
- **Given**: 本地已有仓库副本
- **When**: 再次运行 init_repos() 函数
- **Then**: 仓库被拉取并重置到 origin/main 的最新状态
- **Verification**: `programmatic`

### AC-3: 正确获取 24 小时内的提交
- **Given**: 仓库已初始化
- **When**: 调用 get_commits_since() 并传入 24 小时前的时间
- **Then**: 返回的提交列表只包含过去 24 小时内的提交
- **Verification**: `programmatic`

### AC-4: 提交分类正确
- **Given**: 一条包含安全相关关键词的提交
- **When**: 调用 classify_commit()
- **Then**: 提交被正确分类为 "security"
- **Verification**: `programmatic`

### AC-5: 琐碎提交被过滤
- **Given**: 一条仅修正拼写错误的提交
- **When**: 调用 is_trivial()
- **Then**: 返回 True，该提交被排除在最终报告之外
- **Verification**: `programmatic`

### AC-6: 报告按正确格式生成
- **Given**: 有足够数量的重要提交
- **When**: 运行完整工具流程
- **Then**: 生成的 Markdown 文件包含正确的日期范围、分类标题和内容结构
- **Verification**: `human-judgment`

### AC-7: 无重大变更时的输出
- **Given**: 过去 24 小时内没有重要提交
- **When**: 运行完整工具流程
- **Then**: 输出 "过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

## Open Questions
- 无
