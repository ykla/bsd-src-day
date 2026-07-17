# FreeBSD 自动化变更日志整理工具 - Product Requirement Document

## Overview
- **Summary**: 一个自动化工具，用于从三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）中提取过去 24 小时内的有意义变更，生成精炼、高价值的摘要报告。
- **Purpose**: 帮助工程团队快速浏览和了解 FreeBSD 项目的重要变更，节省时间并提高工作效率。
- **Target Users**: FreeBSD 相关工程团队成员、系统管理员、开发者

## Goals
- 从三个指定仓库中自动获取并分析过去 24 小时的提交记录
- 生成结构清晰、易于扫读的变更日志摘要
- 准确识别和分类重要合并、稳定性修复、安全补丁和依赖变更
- 识别需要后续关注的风险事项
- 输出符合指定格式的 Markdown 文件

## Non-Goals (Out of Scope)
- 不分析 PR 的详细讨论内容
- 不生成完整的提交历史记录
- 不处理超过 24 小时的变更
- 不发送通知或邮件
- 不生成图表或可视化报告

## Background & Context
- 现有代码已实现基本的仓库克隆、提交获取和分类功能
- 需要优化分类逻辑和输出格式以更好地满足用户需求
- 使用东八区时区（UTC+8）
- 输出文件格式为：年-月-日.md

## Functional Requirements
- **FR-1**: 自动克隆或更新三个指定的 FreeBSD 仓库
- **FR-2**: 获取过去 24 小时内的所有提交记录
- **FR-3**: 过滤掉琐碎或常规变更（如排版、拼写修复等）
- **FR-4**: 将提交分类为：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-5**: 将相关变更归纳为连贯的主题
- **FR-6**: 生成符合指定格式的 Markdown 报告
- **FR-7**: 如无有意义变更，输出特定提示信息

## Non-Functional Requirements
- **NFR-1**: 工具运行时间不超过 5 分钟
- **NFR-2**: 输出内容准确、基于提交的具体证据
- **NFR-3**: 输出格式易于扫读，使用简洁语言和清晰结构
- **NFR-4**: 支持增量更新，避免重复克隆仓库

## Constraints
- **Technical**: Python 3.x，使用 git 命令行工具
- **Business**: 需要访问 GitHub 仓库
- **Dependencies**: 网络连接、git 客户端

## Assumptions
- 用户环境已安装 git 客户端
- 用户环境已安装 Python 3.x
- 网络连接正常，可以访问 GitHub
- 仓库使用 git 作为版本控制系统

## Acceptance Criteria

### AC-1: 仓库初始化与更新
- **Given**: 工具首次运行或仓库需要更新
- **When**: 执行工具
- **Then**: 工具自动克隆或更新三个指定仓库
- **Verification**: `programmatic`

### AC-2: 提交获取与过滤
- **Given**: 仓库已准备就绪
- **When**: 执行工具
- **Then**: 工具获取过去 24 小时内的提交，并过滤掉琐碎变更
- **Verification**: `programmatic`

### AC-3: 提交分类
- **Given**: 提交记录已获取
- **When**: 执行工具分类逻辑
- **Then**: 提交被准确分类到相应类别（重要合并、稳定性、安全、依赖、待跟进）
- **Verification**: `human-judgment`

### AC-4: 主题归纳
- **Given**: 提交已分类
- **When**: 执行工具归纳逻辑
- **Then**: 相关变更被归纳为连贯的主题，而非逐条罗列
- **Verification**: `human-judgment`

### AC-5: 报告生成
- **Given**: 提交已分类和归纳
- **When**: 执行工具生成报告
- **Then**: 生成符合指定格式的 Markdown 文件，包含日期范围、主题组织的变更和需要关注部分
- **Verification**: `programmatic`

### AC-6: 无变更处理
- **Given**: 过去 24 小时内无有意义变更
- **When**: 执行工具
- **Then**: 输出文件包含"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要考虑 PR 的合并状态，还是只分析提交？
- [ ] 是否需要处理不同分支（如 stable/14、stable/13 等）？